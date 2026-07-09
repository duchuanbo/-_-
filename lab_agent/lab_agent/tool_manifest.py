from __future__ import annotations

from types import MappingProxyType

from .models import ApprovalPolicy, ToolKind, ToolSpec


def _empty_schema():
    return {"type": "object", "properties": {}, "required": []}


def _location_schema():
    return {
        "type": "object",
        "properties": {
            "location_id": {"type": "string"},
        },
        "required": ["location_id"],
    }


def _inspection_schema():
    return {
        "type": "object",
        "properties": {
            "route_name": {"type": "string"},
        },
        "required": [],
    }


TOOL_MANIFEST = MappingProxyType({
    "query_scene": ToolSpec(
        name="query_scene",
        description="Get current camera detection results and scene state (objects, faces, anomalies).",
        parameters=_empty_schema(),
        kind=ToolKind.READ_ONLY,
        approval_policy=ApprovalPolicy(requires_approval=False),
        timeout_ms=1000,
        allowed_callers=("agent",),
    ),
    "query_robot_state": ToolSpec(
        name="query_robot_state",
        description="Query current robot pose, battery, and fault status.",
        parameters=_empty_schema(),
        kind=ToolKind.READ_ONLY,
        approval_policy=ApprovalPolicy(requires_approval=False),
        timeout_ms=1000,
        allowed_callers=("agent",),
    ),
    "search_sop": ToolSpec(
        name="search_sop",
        description="Search local knowledge base for SOP, equipment manuals, and safety rules.",
        parameters={"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]},
        kind=ToolKind.READ_ONLY,
        approval_policy=ApprovalPolicy(requires_approval=False),
        timeout_ms=2000,
        allowed_callers=("agent",),
    ),
    "list_locations": ToolSpec(
        name="list_locations",
        description="List known workstation locations on the current map.",
        parameters=_empty_schema(),
        kind=ToolKind.READ_ONLY,
        approval_policy=ApprovalPolicy(requires_approval=False),
        timeout_ms=1000,
        allowed_callers=("agent",),
    ),
    "create_task_proposal": ToolSpec(
        name="create_task_proposal",
        description="Create an immutable task proposal for physical motion. Does NOT execute motion until approved.",
        parameters={
            "type": "object",
            "properties": {
                "task_type": {"type": "string", "enum": ["go_to", "inspection", "return_home", "follow_me"]},
                "location_id": {"type": "string"},
                "route_name": {"type": "string"},
                "priority": {"type": "integer", "enum": [0, 1, 2]},
            },
            "required": ["task_type"],
        },
        kind=ToolKind.PHYSICAL_PROPOSAL,
        approval_policy=ApprovalPolicy(requires_approval=True, reason="physical motion requires operator approval"),
        timeout_ms=2000,
        idempotency_key_fields=("task_type", "location_id"),
        allowed_callers=("agent",),
    ),
    "open_door": ToolSpec(
        name="open_door",
        description="Open the storage compartment door via servo.",
        parameters=_empty_schema(),
        kind=ToolKind.EMBODIED_OUTPUT,
        approval_policy=ApprovalPolicy(requires_approval=False),
        timeout_ms=1000,
        allowed_callers=("agent", "ui"),
    ),
    "close_door": ToolSpec(
        name="close_door",
        description="Close the storage compartment door via servo.",
        parameters=_empty_schema(),
        kind=ToolKind.EMBODIED_OUTPUT,
        approval_policy=ApprovalPolicy(requires_approval=False),
        timeout_ms=1000,
        allowed_callers=("agent", "ui"),
    ),
    "follow_me": ToolSpec(
        name="follow_me",
        description="Enter person-following mode. The robot will follow the person detected by camera.",
        parameters=_empty_schema(),
        kind=ToolKind.EMBODIED_OUTPUT,
        approval_policy=ApprovalPolicy(requires_approval=False),
        timeout_ms=1000,
        allowed_callers=("agent", "ui"),
    ),
    "stop_follow": ToolSpec(
        name="stop_follow",
        description="Exit person-following mode.",
        parameters=_empty_schema(),
        kind=ToolKind.EMBODIED_OUTPUT,
        approval_policy=ApprovalPolicy(requires_approval=False),
        timeout_ms=500,
        allowed_callers=("agent", "ui"),
    ),
    "stop_robot": ToolSpec(
        name="stop_robot",
        description="Stop or emergency-stop the robot.",
        parameters={"type": "object", "properties": {"mode": {"type": "string", "enum": ["soft_stop", "emergency_stop"]}}, "required": []},
        kind=ToolKind.CRITICAL_STOP,
        approval_policy=ApprovalPolicy(requires_approval=False),
        timeout_ms=500,
        allowed_callers=("agent", "ui"),
    ),
    "rearm_after_estop": ToolSpec(
        name="rearm_after_estop",
        description="Rearm after emergency stop latch.",
        parameters=_empty_schema(),
        kind=ToolKind.CRITICAL_REARM,
        approval_policy=ApprovalPolicy(requires_approval=False),
        timeout_ms=1000,
        allowed_callers=("ui",),
    ),
})


def model_visible_tools():
    return [tool for tool in TOOL_MANIFEST.values() if "agent" in tool.allowed_callers]
