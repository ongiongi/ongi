"""심박 계산 테스트 (센서 없이 가짜 데이터로)
75 BPM짜리 가짜 신호를 만들어서 계산이 맞는지 확인해요
"""
import numpy as np

import _path  # noqa: F401
from kiosk.heart import analyze

fs = 100
rng = np.random.default_rng(0)
t, beats = 0.0, []
while t < 15:
    beats.append(t)
    t += 0.8 + rng.normal(0, 0.03)          # 평균 0.8초 간격 = 75 BPM

x = np.arange(0, 15, 1 / fs)
pulse = np.zeros_like(x)
for b in beats:
    pulse += np.exp(-((x - b - 0.15) ** 2) / (2 * 0.06 ** 2))
ir = 100000 - 800 * pulse + 300 * np.sin(2 * np.pi * 0.2 * x) + rng.normal(0, 40, len(x))

result = analyze(ir.astype(int).tolist(), fs)
print("결과:", result)
assert result is not None, "박동을 못 찾음"
assert 70 <= result["bpm"] <= 80, "심박수가 75 근처가 아님"
print("통과! (75 BPM 근처가 나오면 정상)")
