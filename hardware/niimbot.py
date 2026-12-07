"""님봇 B1으로 스티커 출력하기 (USB 연결)

공개 코드 niimprint(https://github.com/AndBondStyle/niimprint)를 명령어로 불러서 출력함.
설치: install_niimbot.sh 참고 (~/niimprint 에 받아둠)
"""
import os
import subprocess
import sys
from datetime import datetime

NIIMPRINT_DIR = os.path.expanduser("~/niimprint")
SAVE_DIR = "data/stickers"


def save_png(img):
    os.makedirs(SAVE_DIR, exist_ok=True)
    path = os.path.join(SAVE_DIR, f"sticker_{datetime.now():%Y%m%d_%H%M%S_%f}.png")
    img.save(path)
    return path


def print_sticker(img, port=None, density=3, rotate=0, conn="usb", addr=None):
    """
    img     : make_sticker()로 만든 이미지 (384 x 720)
    port    : USB 장치 경로 (보통 /dev/ttyACM0, 비우면 자동으로 찾음)
    density : 진하기 1~5
    rotate  : 방향이 틀리게 나오면 90 / 180 / 270 으로 바꿔보기
    conn    : "usb" 또는 "bluetooth" (블루투스면 addr에 MAC 주소)
    """
    path = save_png(img)
    cmd = [sys.executable, "niimprint", "-m", "b1", "-c", conn,
           "-d", str(density), "-r", str(rotate), "-i", os.path.abspath(path)]
    target = addr if conn == "bluetooth" else port
    if target:
        cmd += ["-a", target]
    result = subprocess.run(cmd, cwd=NIIMPRINT_DIR, capture_output=True, text=True, timeout=60)
    if result.returncode != 0:
        raise RuntimeError(f"님봇 출력 실패:\n{result.stdout}\n{result.stderr}")
    return path
