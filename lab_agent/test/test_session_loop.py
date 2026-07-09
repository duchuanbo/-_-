from __future__ import annotations
import sys, os, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from lab_agent.proposal_store import ProposalStore
from lab_agent.session_loop import (
    _classify_stop_mode, _fallback_task_from_text, _direct_tool_from_text, _location_from_text,
)


def test_proposal_create_and_approve():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name
    try:
        store = ProposalStore(db_path)
        proposal = store.create_task_proposal(
            session_id="test-session", operator_id="operator1",
            task={"task_type": "go_to", "location_id": "ws1"},
            state_snapshot={}, ttl_s=300,
        )
        assert proposal.proposal_id.startswith("prop_")
        assert proposal.status == "pending"
        assert len(proposal.plan_hash) > 10

        result = store.approve(proposal.proposal_id, proposal.plan_hash, proposal.approval_nonce)
        assert result["ok"] is True
        assert result["task"]["task_type"] == "go_to"

        assert store.mark_committed(proposal.proposal_id) is True
    finally:
        os.unlink(db_path)


def test_proposal_reject():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name
    try:
        store = ProposalStore(db_path)
        p = store.create_task_proposal("s1", "op1", {"task_type": "inspection"}, {}, 300)
        assert store.reject(p.proposal_id) is True
        assert store.reject(p.proposal_id) is False
    finally:
        os.unlink(db_path)


def test_proposal_wrong_hash_rejected():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name
    try:
        store = ProposalStore(db_path)
        p = store.create_task_proposal("s1", "op1", {"task_type": "go_to"}, {}, 300)
        result = store.approve(p.proposal_id, "sha256:wrong", p.approval_nonce)
        assert result["ok"] is False
    finally:
        os.unlink(db_path)


def test_classify_stop_mode():
    assert _classify_stop_mode("急停") == "emergency_stop"
    assert _classify_stop_mode("紧急停止") == "emergency_stop"
    assert _classify_stop_mode("emergency stop") == "emergency_stop"
    assert _classify_stop_mode("停止") == "soft_stop"
    assert _classify_stop_mode("停下") == "soft_stop"
    assert _classify_stop_mode("stop") == "soft_stop"
    assert _classify_stop_mode("你好") is None


def test_fallback_task_from_text():
    assert _fallback_task_from_text("去工位1") == {"task_type": "go_to", "location_id": "ws1"}
    assert _fallback_task_from_text("导航到工位2") == {"task_type": "go_to", "location_id": "ws2"}
    assert _fallback_task_from_text("巡检") == {"task_type": "inspection"}
    assert _fallback_task_from_text("巡视") == {"task_type": "inspection"}
    assert _fallback_task_from_text("跟我来") == {"task_type": "follow_me"}
    assert _fallback_task_from_text("follow me") == {"task_type": "follow_me"}
    assert _fallback_task_from_text("返回原点") == {"task_type": "return_home"}
    assert _fallback_task_from_text("回家") == {"task_type": "return_home"}
    assert _fallback_task_from_text("你好吗") is None


def test_direct_tool_from_text():
    assert _direct_tool_from_text("开舱门") == "open_door"
    assert _direct_tool_from_text("开门") == "open_door"
    assert _direct_tool_from_text("关舱门") == "close_door"
    assert _direct_tool_from_text("关门") == "close_door"
    assert _direct_tool_from_text("停止跟随") == "stop_follow"
    assert _direct_tool_from_text("去工位1") is None


def test_location_from_text():
    assert _location_from_text("工位1") == "ws1"
    assert _location_from_text("去工位一") == "ws1"
    assert _location_from_text("工作站2") == "ws2"
    assert _location_from_text("原点") == "home"
    assert _location_from_text("回家") == "home"
    assert _location_from_text("hello") is None
