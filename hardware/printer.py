"""영수증 출력

프린터가 아직 없어서, 지금은 data/receipts/ 폴더에 PNG로 저장해요.
프린터가 오면 USE_PRINTER = True 로 바꾸고 _print_escpos()를 채우면 돼요.
"""
import os
from datetime import datetime

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAVE_DIR = os.path.join(ROOT, "data", "receipts")

USE_PRINTER = False


def print_receipt(img: Image.Image) -> str:
    """영수증을 출력해요. (지금은 파일로 저장하고 경로를 돌려줘요)"""
    if USE_PRINTER:
        _print_escpos(img)
        return "printer"
    os.makedirs(SAVE_DIR, exist_ok=True)
    path = os.path.join(SAVE_DIR, datetime.now().strftime("%Y%m%d_%H%M%S_%f") + ".png")
    img.save(path)
    return path


def _print_escpos(img: Image.Image):
    """프린터가 오면 여기를 채워요.
    1) 프린터를 USB로 꽂고 `lsusb` 로 ID 확인 (예: 0416:5011)
    2) 아래 주석을 풀고 ID를 바꿔 넣기

    from escpos.printer import Usb
    p = Usb(0x0416, 0x5011)
    p.image(img)
    p.text("\\n\\n\\n")
    """
    raise NotImplementedError("프린터 연결 전이에요")
