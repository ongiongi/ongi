"""지침 지수 (0~100)

맥박이 빠르고(BPM↑) 심박 변이가 작을수록(RMSSD↓) 지친 상태로 봄.
  RMSSD 60ms 이상 → 여유 있음 / 20ms 이하 → 많이 지침
"""
import random
import time


def fatigue_index(bpm, rmssd):
    score = 100 - (rmssd - 15) * 1.6 + (bpm - 70) * 0.6
    return int(max(0, min(100, round(score))))


def measure(seconds=15):
    """손끝 측정 → {"fatigue", "bpm", "rmssd", "demo"}

    TODO: MAX30102 납땜 후 실제 측정으로 바꾸기
          (hardware/max30102.py 로 값 읽기 → kiosk/heart.py 로 BPM·RMSSD 계산 → fatigue_index)
    지금은 센서가 없어서 시연용 값을 만듦
    """
    for s in range(seconds, 0, -1):
        print(f"\r  손끝을 대고 있어요… {s:2d}초", end="", flush=True)
        time.sleep(1)
    print()
    bpm = random.uniform(68, 95)
    rmssd = random.uniform(18, 60)
    return {"fatigue": fatigue_index(bpm, rmssd), "bpm": round(bpm, 1), "rmssd": round(rmssd, 1), "demo": True}
