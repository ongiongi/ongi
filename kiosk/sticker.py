"""위로 스티커 만들기 (님봇 B1 · 50 x 90mm 라벨용)

라벨 50 x 90mm = 384 x 720px (8px/mm, 203dpi)
결과: 흑백(1비트) PIL 이미지
"""
from datetime import datetime
import os

import qrcode
from PIL import Image, ImageDraw, ImageFont

W, H = 384, 720
PAD = 22

# 라즈베리파이: sudo apt install fonts-nanum  (없으면 다른 한글 폰트를 찾아 씀)
FONT_CANDIDATES = {
    "bold": [
        "/usr/share/fonts/truetype/nanum/NanumGothicExtraBold.ttf",
        "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    ],
    "regular": [
        "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    ],
}


def _font(kind, size):
    for path in FONT_CANDIDATES[kind]:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _wrap(draw, text, font, max_w):
    """한글은 띄어쓰기 단위로, 너무 긴 단어는 글자 단위로 줄바꿈"""
    lines, line = [], ""
    for word in text.split(" "):
        test = (line + " " + word).strip()
        if draw.textlength(test, font=font) <= max_w:
            line = test
            continue
        if line:
            lines.append(line)
        line = ""
        for ch in word:
            if draw.textlength(line + ch, font=font) <= max_w:
                line += ch
            else:
                lines.append(line)
                line = ch
    if line:
        lines.append(line)
    return lines


def _center(draw, y, text, font):
    w = draw.textlength(text, font=font)
    draw.text(((W - w) / 2, y), text, font=font, fill=0)


def _dashed(draw, y):
    for x in range(PAD, W - PAD, 12):
        draw.line([(x, y), (x + 6, y)], fill=0, width=2)


def make_sticker(fatigue, mood, message, qr_url, receipt_no=1, author="익명의 친구", when=None):
    """
    fatigue : 지침 지수 0~100
    mood    : 고른 기분 (예: "지침")
    message : 응원 한 줄
    qr_url  : QR에 넣을 주소 (고마워요 페이지)
    """
    when = when or datetime.now()
    img = Image.new("L", (W, H), 255)
    d = ImageDraw.Draw(img)

    f_logo = _font("bold", 40)
    f_title = _font("bold", 26)
    f_body = _font("regular", 20)
    f_body_b = _font("bold", 22)
    f_msg = _font("bold", 26)
    f_small = _font("regular", 16)

    y = 18
    _center(d, y, "ONGI", f_logo)
    y += 52
    _center(d, y, "오늘의 위로", f_title)
    y += 40
    _center(d, y, f"No.{receipt_no:04d} · {when:%Y.%m.%d %H:%M}", f_small)
    y += 30
    _dashed(d, y)
    y += 18

    # 지침 지수 + 막대
    fatigue = max(0, min(100, int(fatigue)))
    d.text((PAD, y), "지침 지수", font=f_body, fill=0)
    num = f"{fatigue}"
    d.text((W - PAD - d.textlength(num, font=f_body_b), y - 2), num, font=f_body_b, fill=0)
    y += 32
    bar_w = W - PAD * 2
    d.rounded_rectangle([PAD, y, PAD + bar_w, y + 14], radius=7, outline=0, width=2)
    if fatigue:
        d.rounded_rectangle([PAD, y, PAD + int(bar_w * fatigue / 100), y + 14], radius=7, fill=0)
    y += 28
    d.text((PAD, y), "오늘의 기분", font=f_body, fill=0)
    d.text((W - PAD - d.textlength(mood, font=f_body_b), y - 2), mood, font=f_body_b, fill=0)
    y += 38
    _dashed(d, y)
    y += 20

    # 응원 메시지 (최대 4줄)
    lines = _wrap(d, f"“{message}”", f_msg, W - PAD * 2)[:4]
    for ln in lines:
        _center(d, y, ln, f_msg)
        y += 36
    y += 4
    _center(d, y, f"from. {author}", f_small)
    y += 30

    # QR
    qr = qrcode.QRCode(border=1, box_size=4, error_correction=qrcode.constants.ERROR_CORRECT_M)
    qr.add_data(qr_url)
    qr.make(fit=True)
    q = qr.make_image(fill_color="black", back_color="white").convert("L")
    size = 150
    q = q.resize((size, size), Image.NEAREST)
    qy = max(y, H - 40 - size - 30)
    img.paste(q, ((W - size) // 2, qy))
    _center(d, qy + size + 6, "QR을 찍고 고마움을 전해요", f_small)
    _center(d, H - 30, "위로는 환불되지 않습니다 :)", f_small)

    return img.point(lambda p: 0 if p < 160 else 255, "1")
