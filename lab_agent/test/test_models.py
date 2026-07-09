from __future__ import annotations
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from lab_agent.models import ToolKind, ToolSpec, ApprovalPolicy


def test_tool_kind_enum():
    assert ToolKind.READ_ONLY.value == "read_only"
    assert ToolKind.PHYSICAL_PROPOSAL.value == "physical_proposal"
    assert ToolKind.EMBODIED_OUTPUT.value == "embodied_output"
    assert ToolKind.CRITICAL_STOP.value == "critical_stop"


def test_tool_spec_creation():
    spec = ToolSpec(
        name="test_tool",
        description="A test tool",
        parameters={"type": "object", "properties": {}, "required": []},
        kind=ToolKind.READ_ONLY,
        approval_policy=ApprovalPolicy(requires_approval=False),
        timeout_ms=1000,
    )
    assert spec.name == "test_tool"
    assert spec.kind == ToolKind.READ_ONLY
    assert spec.approval_policy.requires_approval is False


def test_tool_spec_immutable_parameters():
    spec = ToolSpec(
        name="test_tool",
        description="Test",
        parameters={"type": "object", "properties": {"x": {"type": "string"}}, "required": ["x"]},
        kind=ToolKind.READ_ONLY,
        approval_policy=ApprovalPolicy(requires_approval=False),
        timeout_ms=1000,
    )
    params = spec.parameters
    assert params["required"] == ("x",)
    try:
        params["required"] = []
        assert False, "Should not be mutable"
    except TypeError:
        pass


def test_tool_manifest_has_all_tools():
    from lab_agent.tool_manifest import TOOL_MANIFEST
    required = ["query_scene", "query_robot_state", "search_sop", "list_locations",
                "create_task_proposal", "open_door", "close_door",
                "follow_me", "stop_follow", "stop_robot", "rearm_after_estop"]
    for name in required:
        assert name in TOOL_MANIFEST, f"Missing tool: {name}"


def test_physical_proposals_require_approval():
    from lab_agent.tool_manifest import TOOL_MANIFEST
    proposal = TOOL_MANIFEST["create_task_proposal"]
    assert proposal.approval_policy.requires_approval is True
    assert proposal.kind == ToolKind.PHYSICAL_PROPOSAL


def test_critical_stop_no_approval():
    from lab_agent.tool_manifest import TOOL_MANIFEST
    stop = TOOL_MANIFEST["stop_robot"]
    assert stop.approval_policy.requires_approval is False


def test_model_visible_tools():
    from lab_agent.tool_manifest import model_visible_tools
    tools = model_visible_tools()
    names = {t.name for t in tools}
    assert "query_scene" in names
    assert "create_task_proposal" in names
    assert "stop_robot" in names
    assert "rearm_after_estop" not in names
