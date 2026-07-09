from __future__ import annotations

import json
import re
import time
from dataclasses import asdict
from typing import Any

from .models import ToolKind
from .proposal_store import ProposalStore
from .tool_manifest import TOOL_MANIFEST, model_visible_tools


LAB_SYSTEM_PROMPT = u"""你是实验室智能助手"小K"，控制一台差速轮式巡检机器人。
机器人有储物仓（可开合舱门）、摄像头、扬声器。

已知工位: 工位1(ws1), 工位2(ws2), 原点(home)

规则:
1. 用户指令不完整时主动追问缺失信息。
2. 涉及移动的操作(去工位/巡检/返回)必须调用create_task_proposal生成审批提案。
3. 多步任务(如"去工位1拿材料到工位2")拆解为: go_to(ws1) -> open_door -> close_door -> go_to(ws2) -> open_door。
4. "跟我来"用follow_me，"开舱门"用open_door，"关舱门"用close_door。
5. 回复简洁友好，用中文。"""


def _json_safe_result(result):
    if isinstance(result, dict):
        json.dumps(result, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        return result
    if hasattr(result, "json"):
        r = result.json()
        if isinstance(r, dict):
            return r
    raise TypeError("Gateway results must be JSON-safe dictionaries")


class SessionLoop:
    def __init__(self, *, proposal_store: ProposalStore, llm, gateway, operator_id: str = "local_ui",
                 proposal_ttl_s: float = 300.0, llm_timeout_s: float = 60.0):
        self._proposal_store = proposal_store
        self._llm = llm
        self._gateway = gateway
        self._operator_id = operator_id
        self._proposal_ttl_s = proposal_ttl_s
        self._llm_timeout_s = llm_timeout_s
        self.metrics: dict[str, Any] = {"total_calls": 0, "llm_calls": 0, "fast_path_calls": 0, "avg_latency_ms": 0}
        self._latencies: list[float] = []

    def run_once(self, session_id: str, user_text: str):
        t0 = time.monotonic()
        self.metrics["total_calls"] += 1

        stop_mode = _classify_stop_mode(user_text)
        if stop_mode is not None:
            result = _json_safe_result(self._gateway.stop(reason=user_text, mode=stop_mode))
            yield {"type": "stop", "result": result}
            self._record_latency(t0)
            return

        # Fast path
        fallback = _fallback_task_from_text(user_text)
        if fallback is not None:
            self.metrics["fast_path_calls"] += 1
            if fallback["task_type"] == "follow_me":
                result = _json_safe_result(self._gateway.call_tool("follow_me", {}))
                yield {"type": "tool_result", "name": "follow_me", "result": result}
            else:
                ev = self._handle_tool_call(session_id, {"name": "create_task_proposal", "arguments": fallback})
                yield ev
            self._record_latency(t0)
            return

        # Direct tool path
        tool_name = _direct_tool_from_text(user_text)
        if tool_name is not None:
            self.metrics["fast_path_calls"] += 1
            result = _json_safe_result(self._gateway.call_tool(tool_name, {}))
            yield {"type": "tool_result", "name": tool_name, "result": result}
            self._record_latency(t0)
            return

        # LLM path
        self.metrics["llm_calls"] += 1
        yield self._llm_path(session_id, user_text)
        self._record_latency(t0)

    def _llm_path(self, session_id: str, user_text: str) -> dict[str, Any]:
        messages = [{"role": "system", "content": LAB_SYSTEM_PROMPT}, {"role": "user", "content": user_text}]
        visible_tools = model_visible_tools()
        try:
            response = self._llm.chat(messages=messages, tools=visible_tools, timeout_s=self._llm_timeout_s)
        except Exception as e:
            return {"type": "message", "text": u"请尝试说: 去工位1、去工位2、巡检、跟我来、开舱门、关舱门、返回原点、急停"}

        text = response.get("text", "")
        tool_calls = response.get("tool_calls", [])
        if tool_calls:
            events = []
            for tc in tool_calls:
                events.append(self._handle_tool_call(session_id, tc, user_text))
            if events:
                return events[0] if len(events) == 1 else {"type": "composite", "events": events}
        if text:
            return {"type": "message", "text": text}
        return {"type": "message", "text": u"请尝试说: 去工位1、巡检、跟我来、开舱门"}

    def _handle_tool_call(self, session_id: str, tool_call: dict[str, Any], user_text: str = "") -> dict[str, Any]:
        name = tool_call.get("name", "")
        raw_arguments = tool_call.get("arguments", {})
        arguments = dict(raw_arguments) if isinstance(raw_arguments, dict) else {}
        tool = TOOL_MANIFEST.get(name)
        if tool is None:
            return {"type": "blocked", "name": name, "reason": "unknown_tool"}

        error = _validate_arguments(tool, arguments)
        if error:
            return {"type": "blocked", "name": name, "reason": error}

        if name == "create_task_proposal":
            arguments = _complete_task_args(arguments, user_text)
            return self._create_proposal(session_id, arguments)

        if name in {"follow_me", "open_door", "close_door", "stop_follow"}:
            result = _json_safe_result(self._gateway.call_tool(name, arguments))
            return {"type": "tool_result", "name": name, "result": result}

        if tool.kind == ToolKind.READ_ONLY:
            result = _json_safe_result(self._gateway.call_tool(name, arguments))
            return {"type": "tool_result", "name": name, "result": result}

        return {"type": "blocked", "name": name, "reason": "unsupported_tool_kind"}

    def _create_proposal(self, session_id: str, task: dict[str, Any]) -> dict[str, Any]:
        proposal = self._proposal_store.create_task_proposal(
            session_id=session_id, operator_id=self._operator_id, task=task,
            state_snapshot={}, ttl_s=self._proposal_ttl_s,
        )
        return {"type": "proposal", "proposal": asdict(proposal)}

    def _record_latency(self, t0: float):
        lat = (time.monotonic() - t0) * 1000
        self._latencies.append(lat)
        if len(self._latencies) > 100:
            self._latencies = self._latencies[-100:]
        self.metrics["avg_latency_ms"] = round(sum(self._latencies) / len(self._latencies), 1)


def _validate_arguments(tool, arguments: dict[str, Any]) -> str | None:
    if tool.parameters.get("type") != "object":
        return None
    for field in tool.parameters.get("required", ()):
        val = arguments.get(field)
        if val is None or (isinstance(val, str) and not val.strip()):
            return f"missing_required_field:{field}"
    return None


def _complete_task_args(arguments: dict[str, Any], text: str) -> dict[str, Any]:
    completed = dict(arguments)
    if completed.get("task_type") == "go_to" and not str(completed.get("location_id", "")).strip():
        loc = _location_from_text(text)
        if loc:
            completed["location_id"] = loc
    return completed


def _classify_stop_mode(text: str) -> str | None:
    n = text.lower()
    if any(t in n for t in ("急停", "紧急停止", "紧急", "emergency stop", "estop")):
        return "emergency_stop"
    if any(t in n for t in ("停止", "停下", "停车", "stop", "halt")):
        return "soft_stop"
    return None


def _location_from_text(text: str) -> str | None:
    aliases = {
        "ws1": ("工位1", "工位一", "工作站1", "lab1"),
        "ws2": ("工位2", "工位二", "工作站2", "lab2"),
        "home": ("原点", "起点", "回家", "home", "origin"),
    }
    for location_id, names in aliases.items():
        if any(name in text for name in names):
            return location_id
    return None


def _fallback_task_from_text(text: str) -> dict[str, Any] | None:
    n = text.strip()
    if not n:
        return None
    if any(k in n for k in ("跟我来", "follow me", "跟随")):
        return {"task_type": "follow_me"}
    if any(k in n for k in ("巡检", "巡视", "inspection")):
        return {"task_type": "inspection"}
    if any(k in n for k in ("回家", "回去", "原点", "起点", "return")):
        return {"task_type": "return_home"}
    loc = _location_from_text(n)
    if loc:
        return {"task_type": "go_to", "location_id": loc}
    return None


def _direct_tool_from_text(text: str) -> str | None:
    n = text.strip().lower()
    if any(k in n for k in ("开门", "开舱门", "开仓", "open door")):
        return "open_door"
    if any(k in n for k in ("关门", "关舱门", "关仓", "close door")):
        return "close_door"
    if any(k in n for k in ("停止跟随", "stop follow")):
        return "stop_follow"
    return None
