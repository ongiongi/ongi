"""IR 값 목록 → 심박수(BPM)와 HRV(RMSSD) 계산

센서 없이 가짜 데이터로도 테스트할 수 있어요 (tests/test_heart.py)
"""
from typing import List, Optional

import numpy as np


def _moving_average(x: np.ndarray, n: int) -> np.ndarray:
    if n <= 1:
        return x
    kernel = np.ones(n) / n
    return np.convolve(x, kernel, mode="same")


def find_beats(ir: List[int], fs: int = 100) -> np.ndarray:
    """박동 위치(값의 순번)를 찾아요"""
    x = np.asarray(ir, dtype=float)
    if len(x) < fs * 3:
        return np.array([], dtype=int)

    # 1) 천천히 변하는 바탕값 빼기 (1초 평균)
    x = x - _moving_average(x, fs)
    # 2) 자잘한 잡음 줄이기 (0.05초 평균)
    x = _moving_average(x, max(1, fs // 20))
    # 3) 피가 몰릴 때 IR이 줄어들어서, 뒤집어야 박동이 위로 솟아요
    x = -x
    # 앞뒤 1초는 평균이 부정확해서 빼요
    x[:fs] = 0
    x[-fs:] = 0

    min_gap = int(fs * 60 / 180)      # 최대 180 BPM
    threshold = 0.3 * np.std(x[fs:-fs])

    peaks = []
    i = 1
    while i < len(x) - 1:
        if x[i] > threshold and x[i] >= x[i - 1] and x[i] >= x[i + 1]:
            # 근처에서 가장 높은 점으로 맞추기
            j = i + int(np.argmax(x[i:i + min_gap]))
            if not peaks or j - peaks[-1] >= min_gap:
                peaks.append(j)
            i = j + min_gap
        else:
            i += 1
    return np.array(peaks, dtype=int)


def analyze(ir: List[int], fs: int = 100) -> Optional[dict]:
    """심박수, HRV, 측정 품질을 돌려줘요. 박동이 너무 적으면 None"""
    peaks = find_beats(ir, fs)
    if len(peaks) < 6:
        return None

    rr = np.diff(peaks) / fs * 1000.0                 # 박동 간격(ms)
    rr = rr[(rr > 333) & (rr < 1500)]                 # 40~180 BPM 범위만
    if len(rr) < 5:
        return None
    med = np.median(rr)
    good = rr[np.abs(rr - med) < 0.2 * med]           # 중앙값에서 20% 넘게 벗어나면 잡음
    if len(good) < 5:
        return None

    bpm = 60000.0 / np.mean(good)
    rmssd = float(np.sqrt(np.mean(np.diff(good) ** 2)))
    sdnn = float(np.std(good))
    quality = len(good) / len(rr)                     # 1에 가까울수록 깨끗한 측정

    return {
        "bpm": round(float(bpm), 1),
        "rmssd": round(rmssd, 1),
        "sdnn": round(sdnn, 1),
        "beats": int(len(good)),
        "quality": round(float(quality), 2),
    }
