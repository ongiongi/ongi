"""MAX30102 테스트: 손가락을 올리고 15초 동안 가만히 있으세요"""
import time

import _path  # noqa: F401
import config
from hardware.max30102 import MAX30102, SAMPLE_RATE
from kiosk.heart import analyze

s = MAX30102()
print(f"PART_ID = {hex(s.part_id())} (0x15면 정상)")
try:
    print("손가락을 센서에 올려주세요...")
    while not s.finger_on():
        time.sleep(0.2)
    print(f"손가락 감지! {config.MEASURE_SECONDS}초 동안 가만히 있어주세요")

    reds, irs = s.collect(config.MEASURE_SECONDS)
    print(f"모은 값: {len(irs)}개 (약 {len(irs) / config.MEASURE_SECONDS:.0f}개/초, 100 근처면 정상)")
    print(f"IR 범위: {min(irs)} ~ {max(irs)}")

    result = analyze(irs, SAMPLE_RATE)
    if result:
        print(f"심박수 {result['bpm']} BPM | HRV(RMSSD) {result['rmssd']} ms | "
              f"박동 {result['beats']}개 | 품질 {result['quality']}")
    else:
        print("박동을 충분히 못 찾았어요. 손가락을 살짝 더 눌러서 다시 해보세요.")

    with open("data/max30102_raw.csv", "w") as f:
        f.write("red,ir\n")
        f.writelines(f"{r},{i}\n" for r, i in zip(reds, irs))
    print("원본 값을 data/max30102_raw.csv 에 저장했어요")
finally:
    s.close()
