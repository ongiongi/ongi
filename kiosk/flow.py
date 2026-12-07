"""온기 키오스크 전체 흐름

  시작 버튼 → 손끝 측정(흔들리면 다시) → 기분 버튼 → 응원 고르기 → 스티커 출력 → 처음으로
"""
import os
import secrets
import time

import requests

from kiosk import fatigue, offline_queue
from kiosk.motion_check import MotionWatcher
from kiosk.sticker import make_sticker

SERVER = os.environ.get("ONGI_SERVER", "http://127.0.0.1:5000")
PUBLIC_URL = os.environ.get("ONGI_PUBLIC", "http://10.150.2.77:5000")  # QR에 들어갈 주소 (폰이 접속할 파이 IP)

START_PIN = 17
MOOD_PINS = [5, 6, 13, 19, 26]
MOODS = ["지침", "불안", "속상", "외로움", "괜찮음"]
MEASURE_SEC = 15
MAX_RETRY = 2  # 흔들렸을 때 다시 재는 횟수


# ───────────── 입력 ─────────────

class ButtonInput:
    def __init__(self):
        from gpiozero import Button
        self.start = Button(START_PIN, bounce_time=0.05)
        self.moods = [Button(p, bounce_time=0.05) for p in MOOD_PINS]

    def wait_start(self):
        self.start.wait_for_press()
        self.start.wait_for_release()

    def wait_mood(self, timeout=30):
        end = time.time() + timeout
        while time.time() < end:
            for i, b in enumerate(self.moods):
                if b.is_pressed:
                    b.wait_for_release()
                    return MOODS[i]
            time.sleep(0.02)
        return None


class KeyboardInput:
    def wait_start(self):
        input("\n[엔터] 시작 ")

    def wait_mood(self, timeout=None):
        while True:
            s = input("기분 번호 " + " ".join(f"{i+1}.{m}" for i, m in enumerate(MOODS)) + " : ").strip()
            if s in {"1", "2", "3", "4", "5"}:
                return MOODS[int(s) - 1]


# ───────────── 서버 ─────────────

def post(path, data):
    r = requests.post(SERVER + path, json=data, timeout=3)
    r.raise_for_status()
    return r.json()


def get(path, **params):
    r = requests.get(SERVER + path, params=params, timeout=3)
    r.raise_for_status()
    return r.json()


def server_ok():
    try:
        get("/api/stats/summary")
        return True
    except requests.RequestException:
        return False


# ───────────── 한 번 돌기 ─────────────

def measure_steady(motion):
    for attempt in range(MAX_RETRY + 1):
        motion.start()
        m = fatigue.measure(MEASURE_SEC)
        if not motion.stop():
            return m
        if attempt < MAX_RETRY:
            print("  손이 흔들렸어요. 다시 측정할게요!")
    return m  # 계속 흔들리면 마지막 값 사용


def make_print(m, mood):
    """서버에 기록 + 응원 받기. 서버가 안 되면 오프라인으로"""
    try:
        meas = post("/api/measurements", {"fatigue": m["fatigue"], "mood": mood,
                                          "bpm": m.get("bpm"), "rmssd": m.get("rmssd")})
        msg = get("/api/messages/recommend", mood=mood)
        offline_queue.save_cache(msg)
        pr = post("/api/prints", {"message_id": msg["id"], "measurement_id": meas["id"]})
        return msg, pr["token"], pr["id"]
    except requests.RequestException:
        print("  (서버 연결 안 됨 → 오프라인으로 출력, 나중에 올림)")
        msg = offline_queue.pick_cached()
        token = secrets.token_urlsafe(6)
        offline_queue.add({"fatigue": m["fatigue"], "mood": mood, "bpm": m.get("bpm"), "rmssd": m.get("rmssd"),
                           "message_id": msg["id"], "token": token})
        return msg, token, 0


def run_once(inp, motion, do_print=True):
    print("\n── 온기 ── 시작 버튼을 눌러주세요")
    inp.wait_start()

    if server_ok():
        n = offline_queue.flush(post)
        if n:
            print(f"  (오프라인 기록 {n}개 올림)")

    print("① 측정 시작")
    m = measure_steady(motion)
    print(f"  지침 지수 {m['fatigue']}" + ("  (시연용 값)" if m.get("demo") else ""))

    print("② 지금 기분을 골라주세요")
    mood = inp.wait_mood()
    if mood is None:
        print("  시간 초과 → 처음으로")
        return
    print("  기분:", mood)

    msg, token, no = make_print(m, mood)
    qr_url = f"{PUBLIC_URL}/t/{token}"
    print("③ 응원:", msg["body"])
    print("  QR:", qr_url)

    img = make_sticker(m["fatigue"], mood, msg["body"], qr_url, receipt_no=no or 0, author=msg.get("author", "온기"))
    if do_print:
        from hardware.niimbot import print_sticker
        print("④ 출력 완료:", print_sticker(img))
    else:
        os.makedirs("data/stickers", exist_ok=True)
        path = f"data/stickers/sticker_{token}.png"
        img.save(path)
        print("④ 저장만 함:", path)


def main(keyboard=False, do_print=True):
    inp = KeyboardInput() if keyboard else ButtonInput()
    motion = MotionWatcher()
    while True:
        try:
            run_once(inp, motion, do_print=do_print)
        except KeyboardInterrupt:
            print("\n종료")
            break
        except Exception as e:  # 한 번 실패해도 키오스크는 계속
            print("  오류:", e)
            time.sleep(2)
