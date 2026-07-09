from __future__ import annotations

import struct
import time
import serial


FRAME_HEAD1 = 0x23
FRAME_HEAD2 = 0x40
CMD_SETSPEED = 0x01
CMD_SETSTATE = 0x02
CMD_CLEARODOM = 0x04
CMD_SETSERVO = 0x05

STATE_STOP = 0
STATE_RUNNING = 1
SERVO_CLOSE = 0
SERVO_OPEN = 1


class Stm32Driver:
    def __init__(self, port: str = "/dev/ttyS2", baudrate: int = 115200):
        self.port = port
        self.baudrate = baudrate
        self.ser = None
        self.servo_state = 0

    def open(self):
        try:
            import serial as _serial
            self.ser = _serial.Serial(self.port, self.baudrate, timeout=0.1, write_timeout=0.5)
            return True
        except Exception as e:
            print(f"Serial open failed: {e}")
            return False

    def close(self):
        if self.ser and self.ser.is_open:
            self.set_servo(SERVO_CLOSE)
            self.set_state(STATE_STOP)
            self.set_speed(0, 0)
            self.ser.close()

    def _send(self, data: bytes):
        if self.ser and self.ser.is_open:
            try:
                self.ser.write(data)
                return True
            except Exception:
                return False
        return False

    def set_servo(self, state: int):
        frame = bytes([FRAME_HEAD1, FRAME_HEAD2, CMD_SETSERVO, state])
        self.servo_state = state
        return self._send(frame)

    def set_state(self, state: int):
        frame = bytes([FRAME_HEAD1, FRAME_HEAD2, CMD_SETSTATE, state])
        return self._send(frame)

    def set_speed(self, left: float, right: float):
        data = struct.pack("<ff", left, right)
        frame = bytes([FRAME_HEAD1, FRAME_HEAD2, CMD_SETSPEED]) + data
        return self._send(frame)

    def clear_odom(self):
        frame = bytes([FRAME_HEAD1, FRAME_HEAD2, CMD_CLEARODOM, 0x01])
        return self._send(frame)

    def open_door(self):
        return self.set_servo(SERVO_OPEN)

    def close_door(self):
        return self.set_servo(SERVO_CLOSE)

    def stop(self):
        self.set_state(STATE_STOP)
        self.set_speed(0, 0)

    def run(self):
        self.set_state(STATE_RUNNING)

    def is_connected(self):
        return self.ser is not None and self.ser.is_open


def create_stm32():
    driver = Stm32Driver()
    if driver.open():
        driver.set_servo(SERVO_CLOSE)
        driver.set_state(STATE_STOP)
        time.sleep(0.1)
    return driver
