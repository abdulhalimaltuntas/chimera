from __future__ import annotations

import logging
from typing import Any

from aiohttp import web

from chimera.services.agent import AgentService
from chimera.services.task import TaskService

logger = logging.getLogger(__name__)


class APIHandler:
    def __init__(
        self,
        agent_service: AgentService,
        task_service: TaskService,
    ) -> None:
        self._agent_service = agent_service
        self._task_service = task_service

    def _get_identity(self, request: web.Request) -> str | None:
        # In a real mTLS setup, we'd extract the CN or SAN from the cert.
        # transport = request.transport
        # if transport:
        #     peercert = transport.get_extra_info("peercert")
        #     if peercert:
        #         # parse cert subject
        #         pass
        # For now, we rely on the fact that the connection is established via mTLS
        # with a trusted CA. The AgentID in the payload acts as the identity claim.
        # Future enhancement: bind AgentID to Cert CN.
        return None

    async def handle_beacon(self, request: web.Request) -> web.Response:
        try:
            payload = await request.json()
            agent_id = payload.get("id")
            if not agent_id:
                return web.Response(status=400, text="Missing agent id")

            hostname = payload.get("hostname", "unknown")
            ip = request.remote or "0.0.0.0"
            os_info = payload.get("os", "unknown")

            await self._agent_service.register(agent_id, hostname, ip, os_info)
            return web.Response(status=200, text="OK")

        except Exception as exc:
            logger.exception("Beacon error")
            return web.Response(status=400, text=str(exc))

    async def handle_task(self, request: web.Request) -> web.Response:
        agent_id = request.match_info["agent_id"]
        
        cmd = await self._task_service.lease_task(agent_id)
        if cmd is None:
            return web.Response(status=204)

        cmd_id, command = cmd
        return web.json_response({"cmd_id": cmd_id, "command": command})

    async def handle_ack(self, request: web.Request) -> web.Response:
        agent_id = request.match_info["agent_id"]
        try:
            payload = await request.json()
            cmd_id = payload.get("cmd_id")
            if cmd_id:
                await self._task_service.ack_task(agent_id, int(cmd_id))
            
            return web.Response(status=200, text="OK")
        except Exception as exc:
            logger.error(f"Ack failed: {exc}")
            return web.Response(status=400, text=str(exc))

    async def handle_start(self, request: web.Request) -> web.Response:
        agent_id = request.match_info["agent_id"]
        try:
            payload = await request.json()
            cmd_id = payload.get("cmd_id")
            if cmd_id:
                await self._task_service.start_task(agent_id, int(cmd_id))

            return web.Response(status=200, text="OK")
        except Exception as exc:
             logger.error(f"Start failed: {exc}")
             return web.Response(status=400, text=str(exc))

    async def handle_result(self, request: web.Request) -> web.Response:
        agent_id = request.match_info["agent_id"]
        try:
            payload = await request.json()
            cmd_id = payload.get("cmd_id")
            if not cmd_id:
                 return web.Response(status=400, text="Missing cmd_id")
                 
            output = payload.get("output", "")

            await self._task_service.submit_result(agent_id, int(cmd_id), output)
            return web.Response(status=200, text="OK")

        except Exception as exc:
            logger.exception("Result error")
            return web.Response(status=400, text=str(exc))

    async def handle_health(self, request: web.Request) -> web.Response:
        try:
            agents = await self._agent_service.get_all()
            depth = await self._task_service.queue_depth()
            return web.json_response({
                "status": "ok",
                "agents": len(agents),
                "queue_depth": depth,
            })
        except Exception:
            return web.json_response({"status": "error"}, status=503)


def register_routes(app: web.Application, handler: APIHandler) -> None:
    app.router.add_post("/beacon", handler.handle_beacon)
    app.router.add_get("/task/{agent_id}", handler.handle_task)
    app.router.add_post("/task/{agent_id}/ack", handler.handle_ack)
    app.router.add_post("/task/{agent_id}/start", handler.handle_start)
    app.router.add_post("/result/{agent_id}", handler.handle_result)
    app.router.add_get("/healthz", handler.handle_health)
