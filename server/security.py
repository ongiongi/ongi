"""관리자 보안

- 비밀번호는 코드에 없음. 해시로만 data/admin.json 에 저장 (원래 비밀번호는 어디에도 안 남음)
- 처음 서버를 켤 때 랜덤 비밀번호를 만들어서 파이 터미널에만 한 번 보여줌
- 로그인하면 서명된 세션 쿠키 (HttpOnly, SameSite=Strict, 8시간 후 만료)
- 5번 틀리면 그 기기(IP)는 5분 잠금
- 숨기기 같은 '바꾸는' 요청은 CSRF 토큰이 맞아야만 실행

비밀번호 바꾸기 (파이에서):  python3 -m server.security
"""
import functools
import getpass
import json
import os
import secrets
import time

from flask import abort, request, session
from werkzeug.security import check_password_hash, generate_password_hash

from server.db import ROOT

DATA = os.path.join(ROOT, "data")
SECRET_FILE = os.path.join(DATA, "secret_key")
ADMIN_FILE = os.path.join(DATA, "admin.json")

SESSION_HOURS = 8
MAX_FAILS = 5
LOCK_SEC = 5 * 60
_fails = {}  # ip -> [실패 횟수, 잠금 끝나는 시간]


def _private_write(path, text):
    os.makedirs(DATA, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)  # 나만 읽을 수 있게
    with os.fdopen(fd, "w") as f:
        f.write(text)


def secret_key():
    """세션 서명용 키 (처음 한 번 만들어서 저장)"""
    if not os.path.exists(SECRET_FILE):
        _private_write(SECRET_FILE, secrets.token_hex(32))
    with open(SECRET_FILE) as f:
        return f.read().strip()


def set_password(pw):
    _private_write(ADMIN_FILE, json.dumps({"hash": generate_password_hash(pw)}))


def ensure_password():
    """비밀번호가 아직 없으면 랜덤으로 만들어서 터미널에만 보여줌"""
    if os.path.exists(ADMIN_FILE):
        return
    pw = secrets.token_urlsafe(9)
    set_password(pw)
    line = "─" * 44
    print(f"\n┌{line}┐\n│  관리자 비밀번호 (처음 한 번만 보여줘요)     │\n│  {pw:<42}│\n│  바꾸기: python3 -m server.security        │\n└{line}┘\n", flush=True)


def _hash():
    with open(ADMIN_FILE) as f:
        return json.load(f)["hash"]


def _ip():
    return request.remote_addr or "?"


def locked_for():
    """잠겨 있으면 남은 초, 아니면 0"""
    n, until = _fails.get(_ip(), (0, 0))
    return max(0, int(until - time.time()))


def try_login(pw):
    """맞으면 세션 시작 + CSRF 토큰 돌려줌, 틀리면 None"""
    ip = _ip()
    if locked_for():
        return None
    if pw and check_password_hash(_hash(), pw):
        _fails.pop(ip, None)
        session.clear()
        session.permanent = True
        session["admin"] = True
        session["since"] = time.time()
        session["csrf"] = secrets.token_urlsafe(24)
        return session["csrf"]
    n = _fails.get(ip, (0, 0))[0] + 1
    _fails[ip] = (0, time.time() + LOCK_SEC) if n >= MAX_FAILS else (n, 0)
    return None


def is_admin():
    return bool(session.get("admin")) and time.time() - session.get("since", 0) < SESSION_HOURS * 3600


def admin_required(fn):
    """관리자만. GET 말고는 CSRF 토큰도 확인"""
    @functools.wraps(fn)
    def wrap(*a, **kw):
        if not is_admin():
            abort(401)
        if request.method != "GET":
            token = request.headers.get("X-CSRF-Token", "")
            if not secrets.compare_digest(token, session.get("csrf", "")):
                abort(403)
        return fn(*a, **kw)
    return wrap


if __name__ == "__main__":
    pw = getpass.getpass("새 관리자 비밀번호 (8자 이상): ")
    if len(pw) < 8:
        raise SystemExit("8자 이상으로 해주세요")
    if pw != getpass.getpass("한 번 더: "):
        raise SystemExit("두 번 입력한 게 달라요")
    set_password(pw)
    print("바꿨어요. 서버를 다시 켜면 기존 로그인은 그대로고, 새로 로그인할 때부터 적용돼요.")
