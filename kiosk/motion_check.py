"""측정 중 흔들림 감지 (MPU6050)

손이 흔들리면 맥박 값이 틀어지니까, 측정하는 동안 가속도를 계속 보고
많이 흔들렸으면 다시 측정하게 함.
센서가 없거나 오류가 나면 그냥 '안 흔들림'으로 처리 (키오스크는 멈추지 않게)
"""
import math
import threading
import time

ADDR = 0x68
SHAKE_LIMIT = 0.12  # g 단위. 이보다 크게 흔들리면 다시 측정 (테스트하면서 조절)


class MotionWatcher:
    def __init__(self, bus_no=1):
        self.ok = False
        try:
            from smbus2 import SMBus
            self.bus = SMBus(bus_no)
            self.bus.write_byte_data(ADDR, 0x6B, 0)  # 잠자기 해제
            self.ok = True
        except Exception as e:
            print("  (흔들림 센서 없음:", e, ")")
        self.max_shake = 0.0
        self._run = False

    def _accel(self):
        d = self.bus.read_i2c_block_data(ADDR, 0x3B, 6)
        vals = []
        for i in (0, 2, 4):
            v = (d[i] << 8) | d[i + 1]
            vals.append((v - 65536 if v > 32767 else v) / 16384.0)  # ±2g 기준
        return math.sqrt(sum(v * v for v in vals))

    def _loop(self):
        base = self._accel()
        while self._run:
            try:
                g = self._accel()
                self.max_shake = max(self.max_shake, abs(g - base))
                base = base * 0.9 + g * 0.1
            except Exception:
                pass
            time.sleep(0.05)

    def start(self):
        self.max_shake = 0.0
        if self.ok:
            self._run = True
            threading.Thread(target=self._loop, daemon=True).start()

    def stop(self):
        """측정 끝 → 흔들렸으면 True"""
        self._run = False
        time.sleep(0.06)
        return self.ok and self.max_shake > SHAKE_LIMIT
