"""MPU6050 테스트: 가만히 두면 움직임 값이 작고, 흔들면 커져야 해요"""
import time

import _path  # noqa: F401
from hardware.mpu6050 import MPU6050

m = MPU6050()
print(f"WHO_AM_I = {hex(m.who_am_i())} (0x68이면 정상)")
try:
    while True:
        r = m.read()
        print(f"가속도 x={r['ax']:+.2f} y={r['ay']:+.2f} z={r['az']:+.2f} g | "
              f"회전 x={r['gx']:+6.1f} y={r['gy']:+6.1f} z={r['gz']:+6.1f} °/s | "
              f"움직임 {m.motion_level():6.1f}")
        time.sleep(0.2)
except KeyboardInterrupt:
    pass
finally:
    m.close()
