from __future__ import annotations

import json
import time
from typing import Any
from urllib.request import Request, urlopen
from urllib.error import HTTPError


class LlmProviderUnavailable(RuntimeError):
    pass


def _jsonable(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: _jsonable(v) for k, v in value.items()}
    if hasattr(value, "items"):
        return {k: _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    if isinstance(value, frozenset):
        return list(value)
    if isinstance(value, (int, float, str, bool, type(None))):
        return value
    return str(value)


class LLMClient:
    def __init__(self, base_url: str = "http://127.0.0.1:11434/v1", model: str = "qwen2.5-0.5b:latest",
                 api_key: str = "ollama", timeout_s: float = 60.0):
        self.endpoint = base_url.rstrip("/") + "/chat/completions"
        self.model = model
        self.api_key = api_key
        self.timeout_s = timeout_s
        self.provider_state = "available"
        self.metrics: dict[str, Any] = {"ttft_s": 0.0, "tokens_s": 0.0, "total_s": 0.0, "tokens": 0}

    def chat(self, messages: list, tools: list | None = None, timeout_s: float | None = None):
        timeout = timeout_s or self.timeout_s
        t0 = time.monotonic()

        tool_defs = None
        if tools:
            tool_defs = []
            for t in tools:
                params = _jsonable(t.parameters)
                if isinstance(params, dict) and not params.get("properties"):
                    params = {"type": "object", "properties": {}, "required": []}
                tool_defs.append({
                    "type": "function",
                    "function": {"name": t.name, "description": t.description, "parameters": params},
                })

        body: dict[str, Any] = {"model": self.model, "messages": messages, "stream": False}
        if tool_defs:
            body["tools"] = tool_defs

        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        req = Request(self.endpoint, data=data, method="POST",
                      headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"})

        try:
            with urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8")
                payload = json.loads(raw)
        except HTTPError as e:
            self.provider_state = "unavailable"
            body_snippet = ""
            try:
                body_snippet = e.read().decode("utf-8")[:300]
            except Exception:
                pass
            raise LlmProviderUnavailable(f"HTTP {e.code}: {body_snippet}") from e
        except TimeoutError:
            self.provider_state = "unavailable"
            raise LlmProviderUnavailable("timeout") from None
        except Exception as e:
            self.provider_state = "unavailable"
            raise LlmProviderUnavailable(str(e)) from e

        self.provider_state = "available"
        t1 = time.monotonic()

        choices = payload.get("choices", [])
        msg = choices[0].get("message", {}) if choices else {}
        text = msg.get("content", "") or ""

        tool_calls = []
        for tc in msg.get("tool_calls", []) or []:
            fn = tc.get("function", {})
            name = fn.get("name")
            if not name:
                continue
            args = fn.get("arguments", "{}")
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except json.JSONDecodeError:
                    args = {}
            tool_calls.append({"name": name, "arguments": args if isinstance(args, dict) else {}})

        usage = payload.get("usage", {})
        completion_tokens = usage.get("completion_tokens", 0)
        eval_duration = t1 - t0

        self.metrics["ttft_s"] = round(eval_duration, 3)
        self.metrics["tokens"] = completion_tokens
        self.metrics["tokens_s"] = round(completion_tokens / eval_duration, 1) if eval_duration > 0 else 0
        self.metrics["total_s"] = round(t1 - t0, 3)

        return {"text": text, "tool_calls": tool_calls}
