"""MPU6050 (가속도 + 자이로) 읽기

측정 중 손가락이 흔들렸는지 판단하는 데 써요.
배선: VCC → 3.3V, GND → GND, SDA → 3번 핀, SCL → 5번 핀
"""
import math
import time

from smbus2 import SMBus

import config

PWR_MGMT_1 = 0x6B
ACCEL_CONFIG = 0x1C
GYRO_CONFIG = 0x1B
ACCEL_XOUT_H = 0x3B
WHO_AM_I = 0x75

ACCEL_SCALE = 16384.0   # ±2g 설정일 때 1g = 16384
GYRO_SCALE = 131.0      # ±250°/s 설정일 때 1°/s = 131


def _signed(high, low):
    v = (high << 8) | low
    return v - 65536 if v > 32767 else v


class MPU6050:
    def __init__(self, bus_num: int = 1, addr: int = config.MPU6050_ADDR):
        self.addr = addr
        self.bus = SMBus(bus_num)
        self.bus.write_byte_data(addr, PWR_MGMT_1, 0)   # 절전 모드 끄기
        time.sleep(0.1)
        self.bus.write_byte_data(addr, ACCEL_CONFIG, 0)  # ±2g
        self.bus.write_byte_data(addr, GYRO_CONFIG, 0)   # ±250°/s

    def who_am_i(self) -> int:
        """정상이면 0x68이 나와요"""
        return self.bus.read_byte_data(self.addr, WHO_AM_I)

    def read(self) -> dict:
        """가속도(g)와 회전 속도(°/s)를 한 번에 읽어요"""
        d = self.bus.read_i2c_block_data(self.addr, ACCEL_XOUT_H, 14)
        ax, ay, az = (_signed(d[i], d[i + 1]) / ACCEL_SCALE for i in (0, 2, 4))
        gx, gy, gz = (_signed(d[i], d[i + 1]) / GYRO_SCALE for i in (8, 10, 12))
        return {"ax": ax, "ay": ay, "az": az, "gx": gx, "gy": gy, "gz": gz}

    def motion_level(self) -> float:
        """지금 얼마나 움직이고 있는지 숫자 하나로 돌려줘요.
        가만히 있으면 0에 가깝고, 흔들수록 커져요.
        (회전 속도 크기 + 중력에서 벗어난 정도)
        """
        r = self.read()
        gyro = math.sqrt(r["gx"] ** 2 + r["gy"] ** 2 + r["gz"] ** 2)
        accel = math.sqrt(r["ax"] ** 2 + r["ay"] ** 2 + r["az"] ** 2)
        return gyro + abs(accel - 1.0) * 100

    def close(self):
        self.bus.close()
