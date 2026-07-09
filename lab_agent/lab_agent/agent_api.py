from __future__ import annotations

import json
import os
import threading
import time
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .llm_client import LLMClient
from .proposal_store import ProposalStore
from .session_loop import SessionLoop
from .gateway_client import GatewayClient


class ChatRequest(BaseModel):
    session_id: str = "ui-main"
    text: str = ""


class ApprovalRequest(BaseModel):
    session_id: str
    proposal_id: str
    plan_hash: str
    approval_nonce: str
    approved: bool = True
    operator_id: str = "local_ui"


class StopRequest(BaseModel):
    reason: str = "operator"
    mode: str = "soft_stop"


class RejectRequest(BaseModel):
    session_id: str
    operator_id: str
    proposal_id: str
    reason: str = "operator_rejected"


class ToolCallRequest(BaseModel):
    name: str
    arguments: dict[str, Any] = {}


class _DefaultGateway:
    def stop(self, reason, mode):
        return {"ok": True, "safety_state": "estopped" if mode == "emergency_stop" else "stopped"}

    def call_tool(self, name, arguments):
        return {"ok": True, "name": name}

    def commit_task(self, task):
        return {"ok": True, "task_id": "task_1"}


def create_app(db_path: str | Path | None = None, gateway=None, llm=None):
    db_path = Path(db_path or os.environ.get("LAB_AGENT_DB", "lab_agent.db"))
    proposal_store = ProposalStore(db_path)
    gateway = gateway or _DefaultGateway()
    llm = llm or LLMClient()
    approve_lock = threading.Lock()
    app = FastAPI(title="K1 Lab Agent API", version="0.1.0")
    app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

    @app.get("/v1/metrics")
    def get_metrics():
        from .session_loop import SessionLoop
        from .llm_client import LLMClient
        sl_metrics = {}
        llm_metrics = {}
        try:
            gw_metrics = gateway.call_tool("__metrics__", {})
        except Exception:
            gw_metrics = {}
        return {
            "gateway": gw_metrics,
            "session": sl_metrics,
            "llm": llm_metrics,
        }

    @app.get("/health")
    def health():
        return {"ok": True, "service": "lab_agent", "llm": getattr(llm, "provider_state", "unknown")}

    @app.post("/v1/chat")
    def chat(payload: ChatRequest):
        loop = SessionLoop(proposal_store=proposal_store, llm=llm, gateway=gateway, llm_timeout_s=60.0)
        events = list(loop.run_once(payload.session_id, payload.text))
        return {"events": events}

    @app.post("/v1/approve")
    def approve(payload: ApprovalRequest):
        with approve_lock:
            if not payload.approved:
                proposal_store.reject(payload.proposal_id)
                return {"ok": True, "status": "rejected"}
            verification = proposal_store.approve(payload.proposal_id, payload.plan_hash, payload.approval_nonce)
            if not verification.get("ok"):
                raise HTTPException(status_code=400, detail=verification.get("reason", "approval_failed"))
            result = gateway.commit_task(verification["task"])
            proposal_store.mark_committed(payload.proposal_id)
            return {"ok": True, "status": "committed", "result": result}

    @app.post("/v1/stop")
    def stop(payload: StopRequest):
        return gateway.stop(payload.reason, payload.mode)

    @app.post("/v1/tool")
    def call_tool(payload: ToolCallRequest):
        return gateway.call_tool(payload.name, payload.arguments)

    @app.post("/v1/reject")
    def reject(payload: RejectRequest):
        proposal_store.reject(payload.proposal_id)
        return {"ok": True, "status": "rejected"}

    @app.get("/v1/tasks/current")
    def current_task():
        return {"state": "IDLE", "task_id": None}

    @app.get("/v1/state")
    def get_state():
        return gateway.call_tool("query_scene", {})

    return app


def main():
    import uvicorn
    gateway = GatewayClient()
    llm = LLMClient()
    app = create_app(gateway=gateway, llm=llm)
    uvicorn.run(app, host="0.0.0.0", port=18080)
