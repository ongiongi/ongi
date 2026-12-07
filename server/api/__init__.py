"""API 공통 (기분 목록, 에러 응답, 익명 코드 검사)"""
import re

from flask import jsonify

MOODS = ["지침", "불안", "속상", "외로움", "괜찮음"]
MAX_LEN = 60
BANNED = ["시발", "씨발", "병신", "좆", "꺼져", "죽어", "닥쳐", "개새"]  # 필요하면 추가
_CODE = re.compile(r"^[A-Za-z0-9_-]{8,32}$")


def err(msg, code=400):
    return jsonify({"ok": False, "error": msg}), code


def valid_code(c):
    return bool(c) and bool(_CODE.match(c))


def author_label(by_friend):
    return "익명의 친구" if by_friend else "온기"


def short_date(created_at):
    return created_at[:10].replace("-", ".")
