from __future__ import annotations

import json
import os
import subprocess
import threading
import time
from typing import Any

from fastapi import FastAPI
from pydantic import BaseModel

from .stm32_driver import Stm32Driver


try:
    import cv2
    HAS_CV2 = True
except ImportError:
    HAS_CV2 = False


class ToolRequest(BaseModel):
    arguments: dict[str, Any] = {}


class StopRequest(BaseModel):
    reason: str
    mode: str


class Metrics:
    def __init__(self):
        self._lock = threading.RLock()
        self.fps_samples: list[float] = []
        self.fps = 0.0
        self.ttft_s = 0.0
        self.tokens_s = 0.0
        self.llm_total_s = 0.0
        self.fast_path_hits = 0
        self.llm_calls = 0
        self.total_api_calls = 0
        self.servo_actions = 0
        self.tts_count = 0
        self.start_time = time.monotonic()
        self.last_frame_time = time.monotonic()
        self.frame_count = 0

    def record_frame(self):
        self.frame_count += 1
        now = time.monotonic()
        dt = now - self.last_frame_time
        if dt >= 1.0:
            self.fps = round(self.frame_count / dt, 1)
            self.fps_samples.append(self.fps)
            if len(self.fps_samples) > 60:
                self.fps_samples = self.fps_samples[-60:]
            self.frame_count = 0
            self.last_frame_time = now

    def snapshot(self) -> dict:
        with self._lock:
            uptime = time.monotonic() - self.start_time
            return {
                "fps": self.fps,
                "fps_avg": round(sum(self.fps_samples) / len(self.fps_samples), 1) if self.fps_samples else 0,
                "ttft_s": self.ttft_s,
                "tokens_s": self.tokens_s,
                "llm_total_s": self.llm_total_s,
                "fast_path_hits": self.fast_path_hits,
                "llm_calls": self.llm_calls,
                "total_api_calls": self.total_api_calls,
                "servo_actions": self.servo_actions,
                "tts_count": self.tts_count,
                "uptime_s": round(uptime, 0),
            }


_metrics = Metrics()


class State:
    def __init__(self):
        self._lock = threading.RLock()
        self.scene: dict[str, Any] = {"objects": [], "faces": [], "anomalies": []}
        self.robot = {"pose": {"x": 0, "y": 0, "yaw": 0}, "battery": 0, "fault": 0}
        self.door_open = False
        self.following = False
        self.safety_state = "normal"
        self.estop_latched = False
        self.last_face = {}
        self.cap = None
        self.face_cascade = None
        self.inspection_state = {"active": False, "current_waypoint": "", "waypoints": [], "results": []}
        if HAS_CV2:
            self._init_camera()

    def _init_camera(self):
        try:
            self.cap = cv2.VideoCapture(20)
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            cascade_path = cv2.__file__.replace("__init__", "").replace(".py", "") + "data/haarcascade_frontalface_default.xml"
            self.face_cascade = cv2.CascadeClassifier(cascade_path)
            self.cap.read()
            print("Camera /dev/video20 OK")
        except Exception as e:
            print("Camera init fail:", e)
            self.cap = None

    def capture(self):
        if self.cap is None or not self.cap.isOpened():
            return
        try:
            _metrics.record_frame()
            ret, frame = self.cap.read()
            if not ret:
                return
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = []
            if self.face_cascade:
                detected = self.face_cascade.detectMultiScale(gray, 1.1, 5, minSize=(60, 60))
                for x, y, w, h in detected[:5]:
                    faces.append({"identity": "person", "name": u"检测到人员",
                                  "confidence": 0.85, "bbox": [int(x), int(y), int(w), int(h)]})
            with self._lock:
                self.scene = {"objects": [], "faces": faces, "anomalies": []}
                if faces:
                    self.last_face = faces

            if self.following and len(detected) > 0:
                x, y, w, h = detected[0]
                _follow_step(frame.shape[1], x, w, h)
        except Exception:
            pass


_follow_loss_count = 0
_follow_max_loss = 30


def _follow_step(img_w, bx, bw, bh):
    global _follow_loss_count
    _follow_loss_count = 0
    center_x = bx + bw // 2
    err = center_x - img_w // 2
    angular = max(-0.5, min(0.5, -err / 200.0))
    h_err = 220 - bh
    linear = max(-0.2, min(0.3, h_err / 300.0)) if abs(err) < 80 else 0.0
    _sdm32_follow(linear, angular)


def _sdm32_follow(linear, angular):
    sd = _sdm32
    if not sd or not sd.is_connected():
        return
    wheel_dist = 0.395
    left = linear - angular * wheel_dist / 2.0
    right = linear + angular * wheel_dist / 2.0
    sd.set_speed(max(-0.5, min(0.5, left)), max(-0.5, min(0.5, right)))


_s = State()
_sdm32: Stm32Driver | None = None


def s(): return _s
def stm(): return _sdm32
def metrics(): return _metrics


def init_stm32():
    global _sdm32
    try:
        import serial
        _sdm32 = Stm32Driver("/dev/ttyS2", 115200)
        if _sdm32.open():
            _sdm32.close_door()
            _sdm32.set_state(0)
            print("STM32 OK on /dev/ttyS2")
        else:
            _sdm32 = None
            print("STM32 N/A on /dev/ttyS2")
    except Exception as e:
        _sdm32 = None
        print("STM32 fail:", e)


def speak(text: str):
    try:
        r1 = subprocess.run(["espeak-ng", "-v", "zh", text, "--stdout"],
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=5)
        with subprocess.Popen(["aplay", "-D", "hw:1,0", "-q"],
                              stdin=subprocess.PIPE, stderr=subprocess.DEVNULL) as p:
            if p.stdin:
                p.stdin.write(r1.stdout)
                p.stdin.close()
            p.wait(timeout=5)
        _metrics.tts_count += 1
    except Exception:
        pass


LOCS = {
    "home": {"x": 0, "y": 0, "yaw": 0, "label": u"原点"},
    "ws1": {"x": 2, "y": 0, "yaw": 0, "label": u"工位1"},
    "ws2": {"x": 2, "y": 2, "yaw": 1.57, "label": u"工位2"},
}


def q_scene(args=None):
    s().capture()
    with s()._lock:
        return {"ok": True, **s().scene}


def q_robot(args=None):
    return {"ok": True, **s().robot}


def q_sop(args=None):
    q = (args or {}).get("query", "")
    results = []
    d = os.environ.get("LAB_SOP_DIR", "/root/knowledge")
    if os.path.isdir(d):
        for fn in sorted(os.listdir(d)):
            if fn.endswith(".md") and (not q or any(k in fn.lower() for k in q.lower().split())):
                try:
                    with open(os.path.join(d, fn), encoding="utf-8") as f:
                        content = f.read()[:2000]
                    results.append({"file": fn, "content": content})
                except Exception:
                    pass
    return {"ok": True, "results": results}


def q_locations(args=None):
    return {"ok": True, "locations": [{"id": k, **v} for k, v in LOCS.items()]}


def open_door(args=None):
    sd = stm()
    if sd and sd.is_connected():
        sd.open_door()
    s().door_open = True
    _metrics.servo_actions += 1
    speak(u"舱门已打开")
    return {"ok": True, "door": "opened", "stm32": sd is not None}


def close_door(args=None):
    sd = stm()
    if sd and sd.is_connected():
        sd.close_door()
    s().door_open = False
    _metrics.servo_actions += 1
    speak(u"舱门已关闭")
    return {"ok": True, "door": "closed", "stm32": sd is not None}


def follow_me(args=None):
    global _follow_loss_count
    s().following = True
    _follow_loss_count = 0
    speak(u"跟随模式已启动，请在我前方行走")
    return {"ok": True, "following": True}


def stop_follow(args=None):
    global _follow_loss_count
    s().following = False
    _follow_loss_count = 0
    sd = stm()
    if sd and sd.is_connected():
        sd.set_speed(0, 0)
    speak(u"跟随模式已停止")
    return {"ok": True, "following": False}


def stop_robot(args=None):
    args = args or {}
    mode = args.get("mode", "soft_stop")
    if mode == "emergency_stop":
        s().estop_latched = True
        s().safety_state = "estopped"
    else:
        s().safety_state = "stopped"
    s().following = False
    sd = stm()
    if sd and sd.is_connected():
        sd.stop()
    speak(u"紧急停止" if mode == "emergency_stop" else u"停止")
    return {"ok": True, "safety_state": s().safety_state}


def rearm(args=None):
    s().estop_latched = False
    s().safety_state = "normal"
    return {"ok": True, "safety_state": s().safety_state}


def commit_task(task: dict[str, Any]) -> dict[str, Any]:
    tt = task.get("task_type", "")
    lid = task.get("location_id", "")
    if tt == "go_to":
        loc = LOCS.get(lid, LOCS["home"])
        sd = stm()
        if sd and sd.is_connected():
            sd.run()
        speak(u"正在前往" + loc.get("label", lid))
        s().inspection_state["current_waypoint"] = lid
        return {"ok": True, "action": "navigate", "location": loc, "task_id": f"task_{lid}"}
    if tt == "return_home":
        speak(u"正在返回原点")
        s().inspection_state["current_waypoint"] = "home"
        return {"ok": True, "action": "navigate", "location": LOCS["home"], "task_id": "task_home"}
    if tt == "inspection":
        route = task.get("route_name", "default")
        waypoints = ["ws1", "ws2"]
        s().inspection_state = {"active": True, "current_waypoint": waypoints[0], "waypoints": waypoints, "results": []}
        speak(u"开始巡检，途经" + str(len(waypoints)) + u"个工位")
        return {"ok": True, "action": "inspection", "route": route,
                "waypoints": waypoints, "task_id": f"task_inspect_{route}"}
    if tt == "follow_me":
        return follow_me({})
    return {"ok": False, "reason": "unknown_task_type"}


def _inspection_next():
    ist = s().inspection_state
    if not ist["active"]:
        return None
    idx = ist["waypoints"].index(ist["current_waypoint"]) + 1 if ist["current_waypoint"] in ist["waypoints"] else 0
    if idx >= len(ist["waypoints"]):
        ist["active"] = False
        speak(u"巡检结束，共检查" + str(len(ist["waypoints"])) + u"个工位，无异常")
        return None
    ist["current_waypoint"] = ist["waypoints"][idx]
    speak(u"正在前往" + ist["current_waypoint"])
    return ist["current_waypoint"]


def create_local_app():
    init_stm32()
    app = FastAPI(title="K1 Lab Gateway", version="0.4.0")

    @app.get("/health")
    def health():
        return {
            "ok": True,
            "safety_state": s().safety_state,
            "stm32": stm() is not None and stm().is_connected() if stm() else False,
            "camera": s().cap is not None and s().cap.isOpened() if s().cap else False,
            "following": s().following,
            "door_open": s().door_open,
        }

    @app.get("/metrics")
    def get_metrics():
        m = _metrics.snapshot()
        sd = stm()
        m["stm32"] = sd is not None and sd.is_connected() if sd else False
        m["camera"] = s().cap is not None and s().cap.isOpened() if s().cap else False
        return m

    @app.post("/local/tools/query_scene")
    def _q_scene(req: ToolRequest): return q_scene(req.arguments)

    @app.post("/local/tools/query_robot_state")
    def _q_robot(req: ToolRequest): return q_robot(req.arguments)

    @app.post("/local/tools/search_sop")
    def _q_sop(req: ToolRequest): return q_sop(req.arguments)

    @app.post("/local/tools/list_locations")
    def _q_locations(req: ToolRequest): return q_locations(req.arguments)

    @app.post("/local/tools/open_door")
    def _open_door(req: ToolRequest): return open_door(req.arguments)

    @app.post("/local/tools/close_door")
    def _close_door(req: ToolRequest): return close_door(req.arguments)

    @app.post("/local/tools/follow_me")
    def _follow_me(req: ToolRequest): return follow_me(req.arguments)

    @app.post("/local/tools/stop_follow")
    def _stop_follow(req: ToolRequest): return stop_follow(req.arguments)

    @app.post("/local/safety/stop")
    def _stop(req: StopRequest): return stop_robot({"mode": req.mode})

    @app.post("/local/safety/rearm")
    def _rearm(): return rearm({})

    @app.post("/local/tasks/commit")
    def _commit(payload: dict[str, Any]):
        return commit_task(payload.get("task", payload))

    @app.post("/local/inspection/next")
    def _inspection_next():
        wp = _inspection_next()
        return {"ok": wp is not None, "next_waypoint": wp}

    return app


def main():
    import uvicorn
    init_stm32()
    app = create_local_app()
    uvicorn.run(app, host="127.0.0.1", port=18081)
