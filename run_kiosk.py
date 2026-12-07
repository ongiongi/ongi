"""키오스크 켜기 (서버 먼저 켜두기)

  python3 run_kiosk.py                    실제 버튼 + 님봇 출력
  python3 run_kiosk.py --keyboard         버튼 대신 키보드 (엔터 / 1~5)
  python3 run_kiosk.py --no-print         출력 안 하고 PNG만 저장
"""
import argparse

from kiosk.flow import main

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--keyboard", action="store_true", help="버튼 대신 키보드로")
    ap.add_argument("--no-print", action="store_true", help="프린터 없이 PNG만 저장")
    a = ap.parse_args()
    main(keyboard=a.keyboard, do_print=not a.no_print)
