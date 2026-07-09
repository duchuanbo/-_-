from __future__ import annotations
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from lab_agent.ros_gateway import (
    q_scene, q_robot, q_sop, q_locations,
    open_door, close_door, follow_me, stop_follow,
    stop_robot, rearm, commit_task, speak,
    LOCS, s,
)


def test_query_scene():
    result = q_scene({})
    assert result["ok"] is True
    assert "faces" in result
    assert "objects" in result


def test_query_robot_state():
    result = q_robot({})
    assert result["ok"] is True
    assert "pose" in result
    assert "battery" in result


def test_list_locations():
    result = q_locations({})
    assert result["ok"] is True
    loc_ids = [loc["id"] for loc in result["locations"]]
    assert "home" in loc_ids
    assert "ws1" in loc_ids
    assert "ws2" in loc_ids


def test_open_close_door():
    result = open_door({})
    assert result["ok"] is True
    assert result["door"] == "opened"
    assert s().door_open is True

    result = close_door({})
    assert result["ok"] is True
    assert result["door"] == "closed"
    assert s().door_open is False


def test_follow_me():
    result = follow_me({})
    assert result["ok"] is True
    assert result["following"] is True
    assert s().following is True

    result = stop_follow({})
    assert result["ok"] is True
    assert result["following"] is False
    assert s().following is False


def test_stop_robot():
    result = stop_robot({"mode": "soft_stop"})
    assert result["ok"] is True
    assert result["safety_state"] == "stopped"

    result = rearm({})
    assert result["ok"] is True
    assert result["safety_state"] == "normal"

    result = stop_robot({"mode": "emergency_stop"})
    assert result["ok"] is True
    assert result["safety_state"] == "estopped"
    assert s().estop_latched is True

    rearm({})
    assert s().estop_latched is False


def test_commit_task_go_to():
    result = commit_task({"task_type": "go_to", "location_id": "ws1"})
    assert result["ok"] is True
    assert result["action"] == "navigate"
    assert result["location"]["label"] == u"工位1"


def test_commit_task_inspection():
    result = commit_task({"task_type": "inspection"})
    assert result["ok"] is True
    assert result["action"] == "inspection"
    assert "ws1" in result["waypoints"]


def test_commit_task_return_home():
    result = commit_task({"task_type": "return_home"})
    assert result["ok"] is True


def test_commit_task_unknown():
    result = commit_task({"task_type": "fly_to_moon"})
    assert result["ok"] is False
