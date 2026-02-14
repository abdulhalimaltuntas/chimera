from __future__ import annotations

import logging
import ssl
from pathlib import Path
from typing import Any, Callable, Coroutine, Optional

from aiohttp import web
from PIL import Image

from chimera.api.routes import APIHandler, register_routes
from chimera.audit import AuditLogger
from chimera.config import ServerConfig
from chimera.observability import setup_observability
from chimera.database import Database
from chimera.events import EventBus
from chimera.middleware import (
    NonceCache,
    RateLimiter,
    rate_limit_middleware,
    request_logging_middleware,
    payload_size_middleware,
)
from chimera.services.agent import AgentService
from chimera.services.task import TaskService

logger = logging.getLogger("chimera.http")

CARRIER_PATH = Path(__file__).resolve().parent.parent.parent / "assets" / "carrier.png"

EventCallback = Callable[[str, dict[str, Any]], Coroutine[Any, Any, None]]


class C2Server:
    def __init__(
        self,
        db: Database,
        host: str = "0.0.0.0",
        port: int = 8443,
        key: bytes = b"",
        config: ServerConfig | None = None,
        on_event: Optional[EventCallback] = None,
    ) -> None:
        if not key:
            raise ValueError("Encryption key is required — set CHIMERA_KEY environment variable")

        self.db = db
        self.host = host
        self.port = port
        self.key = key
        self._config = config
        self._on_event = on_event

        replay_window = config.replay_window_s if config else 30
        nonce_cache_size = config.nonce_cache_size if config else 10000
        rate_limit_rps = config.rate_limit_rps if config else 60.0

        self._nonce_cache = NonceCache(max_size=nonce_cache_size)
        self._rate_limiter = RateLimiter(rps=rate_limit_rps)
        self._audit_logger = AuditLogger(db)
        
        self._bus = EventBus()
        self._bus.subscribe("*", self._handle_event_audit)
        if on_event:
            self._bus.subscribe("*", self._handle_event_ui)

        self._agent_service = AgentService(db, self._bus)
        self._task_service = TaskService(db, self._bus)
        self._runner: Optional[web.AppRunner] = None

        self._ssl_context = self._create_ssl_context()

        max_payload = config.max_payload_bytes if config else 1048576

        middlewares = [
            payload_size_middleware(max_payload),
            rate_limit_middleware(self._rate_limiter),
        ]
        self._app = web.Application(middlewares=middlewares)
        setup_observability(self._app)
        
        if not CARRIER_PATH.exists():
             generate_carrier_image()
        self._cached_carrier = _load_carrier()
        
        self._api_handler = APIHandler(
            agent_service=self._agent_service,
            task_service=self._task_service,
            key=self.key,
            key_prev=config.key_prev if config else None,
            replay_window_s=replay_window,
            nonce_cache=self._nonce_cache,
            carrier_loader=lambda: self._cached_carrier,
        )
        register_routes(self._app, self._api_handler)

    async def _handle_event_audit(self, event: str, data: dict[str, Any]) -> None:
        agent_id = data.get("agent_id") or data.get("id") or "unknown"
        await self._audit_logger.log_event(event.upper(), agent_id, data)

    async def _handle_event_ui(self, event: str, data: dict[str, Any]) -> None:
        if self._on_event:
            
            mapped_event = event
            if event == "agent.created": mapped_event = "new_session"
            elif event == "task.sent": mapped_event = "task_sent"
            elif event == "task.result": mapped_event = "result_received"
            elif event == "agent.heartbeat": mapped_event = "heartbeat"

            await self._on_event(mapped_event, data)

    def _create_ssl_context(self) -> ssl.SSLContext | None:
        if not self._config or not self._config.require_mtls:
            return None
            
        if not (self._config.ca_cert and self._config.server_cert and self._config.server_key):
             logger.warning("mTLS required but certs missing. Starting without SSL (Insecure).")
             return None

        ctx = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
        ctx.load_cert_chain(certfile=self._config.server_cert, keyfile=self._config.server_key)
        ctx.load_verify_locations(cafile=self._config.ca_cert)
        ctx.verify_mode = ssl.CERT_REQUIRED
        return ctx


    async def start(self) -> None:
        if not CARRIER_PATH.exists():
             generate_carrier_image()
             
        self._runner = web.AppRunner(self._app)
        await self._runner.setup()
        site = web.TCPSite(self._runner, self.host, self.port, ssl_context=self._ssl_context)
        await site.start()
        logger.info("C2 server listening on %s:%d", self.host, self.port)

    async def stop(self) -> None:
        if self._runner:
            await self._runner.cleanup()


def _load_carrier() -> Image.Image:
    if CARRIER_PATH.exists():
        return Image.open(CARRIER_PATH).convert("RGB")
    img = Image.new("RGB", (512, 512))
    pixels = []
    for y in range(512):
        for x in range(512):
            pixels.append((
                (x + y) % 256,
                (x * 2 + y) % 256,
                (y * 2 + x) % 256,
            ))
    img.putdata(pixels)
    return img


def generate_carrier_image(path: Path = CARRIER_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    img = _load_carrier()
    img.save(path, "PNG")
