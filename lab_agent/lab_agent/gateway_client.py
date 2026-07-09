from __future__ import annotations

import json
import urllib.request


class GatewayClient:
    def __init__(self, base_url: str = "http://127.0.0.1:18081", timeout_s: float = 5.0):
        self.base_url = base_url.rstrip("/")
        self.timeout_s = timeout_s

    def _post(self, path: str, payload: dict) -> dict:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(
            f"{self.base_url}{path}",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_s) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception:
            return {"ok": False, "reason": "gateway_unavailable"}

    def _get(self, path: str) -> dict:
        try:
            with urllib.request.urlopen(f"{self.base_url}{path}", timeout=self.timeout_s) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception:
            return {"ok": False}

    def stop(self, reason: str, mode: str):
        return self._post("/local/safety/stop", {"reason": reason, "mode": mode})

    def rearm(self, operator_id: str, reason: str):
        return self._post("/local/safety/rearm", {"operator_id": operator_id, "reason": reason})

    def call_tool(self, name: str, arguments: dict):
        return self._post(f"/local/tools/{name}", {"arguments": arguments})

    def commit_task(self, task: dict):
        return self._post("/local/tasks/commit", {"task": task})

    def health(self):
        return self._get("/health")
