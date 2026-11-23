"""위로 영수증 이미지 만들기

가로 384px (58mm 감열 프린터 폭) 흑백 이미지를 만들어요.
프린터가 없어도 PNG로 저장해서 확인할 수 있어요.

    from kiosk.receipt import make_receipt
    img = make_receipt(fatigue=72, mood=2, message="오늘도 충분히 잘했어",
                       qr_url="http://10.150.2.77:5000/t/a8F3k2", receipt_no=127)
    img.save("receipt.png")
"""
import os
from datetime import datetime
from typing import List, Optional

import qrcode
from PIL import Image, ImageDraw, ImageFont

try:
    import config
    WIDTH = config.RECEIPT_WIDTH
except Exception:
    WIDTH = 384

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGO_PATH = os.path.join(ROOT, "assets", "logo_receipt.png")
PAD = 20

MOOD_LABELS = {1: "많이 지침", 2: "조금 지침", 3: "그럭저럭", 4: "괜찮아요", 5: "좋아요"}

# 한글 글꼴 후보 (먼저 찾은 걸 써요)
#  - 라즈베리파이(Ubuntu): sudo apt install fonts-nanum
#  - 맥: Apple SD 산돌고딕 Neo가 기본으로 있어요
#  - 직접 넣고 싶으면 assets/fonts/ 에 Regular.ttf, Bold.ttf 로 넣으면 1순위
FONT_CANDIDATES = {
    "regular": [
        (os.path.join(ROOT, "assets", "fonts", "Regular.ttf"), 0),
        ("/usr/share/fonts/truetype/nanum/NanumGothic.ttf", 0),
        ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 1),
        ("/System/Library/Fonts/AppleSDGothicNeo.ttc", 0),
    ],
    "bold": [
        (os.path.join(ROOT, "assets", "fonts", "Bold.ttf"), 0),
        ("/usr/share/fonts/truetype/nanum/NanumGothicExtraBold.ttf", 0),
        ("/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf", 0),
        ("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", 1),
        ("/System/Library/Fonts/AppleSDGothicNeo.ttc", 6),
    ],
}
_font_cache = {}


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    key = (size, bold)
    if key in _font_cache:
        return _font_cache[key]
    for path, index in FONT_CANDIDATES["bold" if bold else "regular"]:
        if os.path.exists(path):
            try:
                f = ImageFont.truetype(path, size, index=index)
                _font_cache[key] = f
                return f
            except OSError:
                continue
    raise RuntimeError("한글 글꼴을 못 찾았어요. 라즈베리파이라면: sudo apt install fonts-nanum")


def wrap(text: str, f: ImageFont.FreeTypeFont, max_w: int) -> List[str]:
    """가로 폭에 맞게 줄바꿈 (띄어쓰기 기준, 너무 긴 단어는 글자 단위)"""
    lines = []
    for para in text.split("\n"):
        cur = ""
        for word in para.split(" "):
            test = (cur + " " + word).strip()
            if f.getlength(test) <= max_w:
                cur = test
                continue
            if cur:
                lines.append(cur)
            cur = ""
            for ch in word:
                if f.getlength(cur + ch) > max_w:
                    lines.append(cur)
                    cur = ch
                else:
                    cur += ch
        lines.append(cur)
    return lines


class _Canvas:
    """위에서 아래로 차곡차곡 그려 나가는 도우미"""

    def __init__(self):
        self.img = Image.new("L", (WIDTH, 2000), 255)
        self.d = ImageDraw.Draw(self.img)
        self.y = PAD

    def gap(self, h):
        self.y += h

    def text(self, s, size, bold=False, align="center", fill=0):
        f = font(size, bold)
        for line in wrap(s, f, WIDTH - PAD * 2):
            w = f.getlength(line)
            x = {"center": (WIDTH - w) / 2, "left": PAD, "right": WIDTH - PAD - w}[align]
            self.d.text((x, self.y), line, font=f, fill=fill)
            self.y += int(size * 1.35)

    def row(self, left, right, size=20, bold_right=True):
        fl, fr = font(size), font(size, bold_right)
        self.d.text((PAD, self.y), left, font=fl, fill=0)
        self.d.text((WIDTH - PAD - fr.getlength(right), self.y), right, font=fr, fill=0)
        self.y += int(size * 1.5)

    def dashed(self):
        self.y += 6
        for x in range(PAD, WIDTH - PAD, 10):
            self.d.line([(x, self.y), (x + 5, self.y)], fill=0, width=2)
        self.y += 14

    def bar(self, value, total=100, blocks=10):
        """지침 지수 막대: ■■■■■■■□□□"""
        size = 22
        bw = (WIDTH - PAD * 2 - (blocks - 1) * 4) / blocks
        filled = round(value / total * blocks)
        for i in range(blocks):
            x0 = PAD + i * (bw + 4)
            box = [x0, self.y, x0 + bw, self.y + size]
            if i < filled:
                self.d.rectangle(box, fill=0)
            else:
                self.d.rectangle(box, outline=0, width=2)
        self.y += size + 10

    def image(self, im: Image.Image):
        self.img.paste(im, ((WIDTH - im.width) // 2, self.y))
        self.y += im.height

    def done(self) -> Image.Image:
        return self.img.crop((0, 0, WIDTH, self.y + PAD + 40))


def _qr_image(url: str, size: int = 150) -> Image.Image:
    q = qrcode.QRCode(border=1, box_size=10, error_correction=qrcode.constants.ERROR_CORRECT_M)
    q.add_data(url)
    q.make(fit=True)
    im = q.make_image(fill_color="black", back_color="white").convert("L")
    return im.resize((size, size), Image.NEAREST)


def make_receipt(
    fatigue: int,
    mood: Optional[int],
    message: str,
    qr_url: str,
    receipt_no: int = 0,
    author: str = "익명의 친구가",
    when: Optional[datetime] = None,
) -> Image.Image:
    """위로 영수증 한 장을 만들어요 (흑백 1비트 이미지)"""
    when = when or datetime.now()
    c = _Canvas()

    if os.path.exists(LOGO_PATH):
        # 로고는 영수증용으로 미리 흑백으로 만들어둔 크기 그대로 써요 (크기를 바꾸면 무늬가 뭉개져요)
        c.image(Image.open(LOGO_PATH).convert("L"))
        c.gap(8)
    else:
        c.text("ONGI", 40, bold=True)
    c.text("오늘의 위로 영수증", 24, bold=True)
    c.text(when.strftime("%Y.%m.%d  %H:%M") + f"   No.{receipt_no:04d}", 16)
    c.dashed()

    c.row("지침 지수", f"{fatigue} / 100")
    c.bar(fatigue)
    if mood:
        c.row("오늘의 기분", MOOD_LABELS.get(mood, "-"))
    c.dashed()

    c.text("[ 오늘의 처방 ]", 18)
    c.gap(6)
    c.text(message, 30, bold=True)
    c.gap(4)
    c.text(f"- {author}", 18)
    c.dashed()

    c.gap(4)
    c.image(_qr_image(qr_url))
    c.gap(8)
    c.text("QR을 찍어 고마움을 전해요", 18, bold=True)
    c.text("다음 사람을 위한 응원도 남길 수 있어요", 15)
    c.dashed()
    c.text("위로는 환불되지 않습니다 :)", 15)

    img = c.done()
    # 감열 프린터는 흑백만 찍혀요. 회색이 생기지 않게 딱 잘라줘요
    return img.point(lambda v: 255 if v > 160 else 0).convert("1")
