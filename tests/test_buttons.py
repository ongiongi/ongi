"""버튼 테스트: 시작 버튼 → 기분 버튼 순서로 눌러보세요"""
import _path  # noqa: F401
from hardware.buttons import Buttons

b = Buttons()
try:
    while True:
        print("시작 버튼을 누르세요...")
        b.wait_start()
        print("  시작 눌림! 이제 기분 버튼(1~5)을 누르세요 (10초)")
        mood = b.wait_mood(timeout=10)
        print(f"  기분: {mood}단계" if mood else "  시간 초과")
except KeyboardInterrupt:
    pass
finally:
    b.close()
