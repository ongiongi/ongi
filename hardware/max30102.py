"""MAX30102 심박 센서 읽기

손가락에 빨간빛(Red)과 적외선(IR)을 비춰서 혈류 변화를 읽어요.
심박수와 HRV 계산에는 IR 값을 써요.
배선: VIN → 3.3V, GND → GND, SDA → 3번 핀, SCL → 5번 핀

설정: 400Hz로 재고 4개씩 평균 → 실제로는 1초에 100개 값
"""
import time
from typing import List, Tuple

from smbus2 import SMBus

import config

REG_INTR_STATUS_1 = 0x00
REG_FIFO_WR_PTR = 0x04
REG_OVF_COUNTER = 0x05
REG_FIFO_RD_PTR = 0x06
REG_FIFO_DATA = 0x07
REG_FIFO_CONFIG = 0x08
REG_MODE_CONFIG = 0x09
REG_SPO2_CONFIG = 0x0A
REG_LED1_PA = 0x0C   # Red
REG_LED2_PA = 0x0D   # IR
REG_PART_ID = 0xFF

SAMPLE_RATE = 100           # 1초에 들어오는 값 개수
FINGER_THRESHOLD = 50000    # IR 값이 이보다 크면 손가락이 올라간 것


class MAX30102:
    def __init__(self, bus_num: int = 1, addr: int = config.MAX30102_ADDR, led_power: int = 0x24):
        self.addr = addr
        self.bus = SMBus(bus_num)
        self._setup(led_power)

    def _w(self, reg, val):
        self.bus.write_byte_data(self.addr, reg, val)

    def _r(self, reg):
        return self.bus.read_byte_data(self.addr, reg)

    def _setup(self, led_power):
        self._w(REG_MODE_CONFIG, 0x40)       # 초기화
        time.sleep(0.1)
        self._r(REG_INTR_STATUS_1)           # 인터럽트 비우기
        self._w(REG_FIFO_CONFIG, 0x5F)       # 4개 평균, FIFO 넘치면 덮어쓰기
        self._w(REG_MODE_CONFIG, 0x03)       # Red + IR 모드
        self._w(REG_SPO2_CONFIG, 0x2F)       # 범위 4096nA, 400Hz, 펄스 411us
        self._w(REG_LED1_PA, led_power)      # Red 밝기 (약 7mA)
        self._w(REG_LED2_PA, led_power)      # IR 밝기
        self.clear_fifo()

    def part_id(self) -> int:
        """정상이면 0x15가 나와요"""
        return self._r(REG_PART_ID)

    def clear_fifo(self):
        self._w(REG_FIFO_WR_PTR, 0)
        self._w(REG_OVF_COUNTER, 0)
        self._w(REG_FIFO_RD_PTR, 0)

    def read_fifo(self) -> List[Tuple[int, int]]:
        """센서에 쌓인 값을 전부 꺼내요. [(red, ir), ...]"""
        wr = self._r(REG_FIFO_WR_PTR)
        rd = self._r(REG_FIFO_RD_PTR)
        n = (wr - rd) & 0x1F
        if n == 0 and self._r(REG_OVF_COUNTER) > 0:
            n = 32
        samples = []
        for _ in range(n):
            d = self.bus.read_i2c_block_data(self.addr, REG_FIFO_DATA, 6)
            red = ((d[0] << 16) | (d[1] << 8) | d[2]) & 0x3FFFF
            ir = ((d[3] << 16) | (d[4] << 8) | d[5]) & 0x3FFFF
            samples.append((red, ir))
        return samples

    def finger_on(self) -> bool:
        """손가락이 올라가 있는지 확인해요"""
        time.sleep(0.1)
        s = self.read_fifo()
        return bool(s) and s[-1][1] > FINGER_THRESHOLD

    def collect(self, seconds: float, on_sample=None) -> Tuple[List[int], List[int]]:
        """seconds초 동안 값을 모아요. (red 목록, ir 목록)
        on_sample(red, ir)을 넘기면 값이 들어올 때마다 불러줘요 (실시간 파형용)
        """
        self.clear_fifo()
        reds, irs = [], []
        end = time.time() + seconds
        while time.time() < end:
            for red, ir in self.read_fifo():
                reds.append(red)
                irs.append(ir)
                if on_sample:
                    on_sample(red, ir)
            time.sleep(0.05)   # 0.32초 안에 읽어야 FIFO가 안 넘쳐요
        return reds, irs

    def shutdown(self):
        """LED 끄기"""
        self._w(REG_MODE_CONFIG, 0x80)

    def close(self):
        self.shutdown()
        self.bus.close()
