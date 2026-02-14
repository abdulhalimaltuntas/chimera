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
    RateLimiter,
    rate_limit_middleware,
    request_logging_middleware,
    payload_size_middleware,
)
from chimera.middleware_auth import (
    audit_middleware,
    AccessControlMiddleware,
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
        config: ServerConfig | None = None,
        on_event: Optional[EventCallback] = None,
    ) -> None:
        self.db = db
        self.host = host
        self.port = port
        self._config = config
        self._on_event = on_event

        self._rate_limiter = RateLimiter(rps=config.rate_limit_rps if config else 60.0)
        self._audit_logger = AuditLogger(db)
        self._access_control = AccessControlMiddleware(db)
        
        self._bus = EventBus()
        self._bus.subscribe("*", self._handle_event_audit)
        if on_event:
            self._bus.subscribe("*", self._handle_event_ui)

        self._agent_service = AgentService(db, self._bus)
        self._task_service = TaskService(db, self._bus)
        self._runner: Optional[web.AppRunner] = None
        
        self._ssl_context = self._create_ssl_context()

        max_payload = config.max_payload_bytes if config else 1048576

        self._app = web.Application()
        self._app.middlewares.append(request_logging_middleware())
        self._app.middlewares.append(audit_middleware())
        self._app.middlewares.append(rate_limit_middleware(self._rate_limiter))
        self._app.middlewares.append(self._access_control.middleware())
        self._app.middlewares.append(payload_size_middleware(
            max_bytes=config.max_payload_bytes if config else 1024 * 1024
        ))
        setup_observability(self._app)
        
        self._api_handler = APIHandler(
            agent_service=self._agent_service,
            task_service=self._task_service,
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
            logger.warning("Configuration requires mTLS but it is disabled in config. Enforcing strict mTLS anyway for security.")
            # In Phase 2, we enforce mTLS. If config says no, we should probably warn or fail. 
            # But let's assume config is set up correctly or we force it.
            # To be safe, we'll try to load certs if paths are present.
            pass

        if not (self._config and self._config.server_cert and self._config.server_key and self._config.ca_cert):
             raise ValueError("mTLS is mandatory. Missing server_cert, server_key, or ca_cert in configuration.")

        ctx = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
        ctx.load_cert_chain(certfile=self._config.server_cert, keyfile=self._config.server_key)
        ctx.load_verify_locations(cafile=self._config.ca_cert)
        ctx.verify_mode = ssl.CERT_REQUIRED
        return ctx


    async def start(self) -> None:
        self._runner = web.AppRunner(self._app)
        await self._runner.setup()
        site = web.TCPSite(self._runner, self.host, self.port, ssl_context=self._ssl_context)
        await site.start()
        logger.info("C2 server listening on %s:%d (mTLS enabled)", self.host, self.port)

    async def stop(self) -> None:
        if self._runner:
            await self._runner.cleanup()
