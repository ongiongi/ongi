"""응원 메시지
  GET  /api/messages/recommend   기분에 맞는 응원 하나 (키오스크)
  POST /api/messages             다음 사람을 위한 응원 쓰기 (릴레이)
  GET  /api/messages             응원 벽 (모든 응원)
  GET  /api/my/<code>            내 보관함 (받은 응원 + 보낸 응원)
"""
import random
import re
import secrets

from flask import Blueprint, jsonify, request

from server import db
from server.api import BANNED, MAX_LEN, MOODS, author_label, err, short_date, valid_code

bp = Blueprint("messages", __name__)


def _same(text):
    """비교용: 띄어쓰기 · 문장부호 · 이모티콘 빼고 글자만 (영어는 소문자)"""
    return re.sub(r"[^0-9a-z가-힣ㄱ-ㅎㅏ-ㅣ]", "", text.lower())


@bp.get("/api/messages/recommend")
def recommend():
    """덜 나간 응원 · 친구가 쓴 응원 · 기분이 딱 맞는 응원 우선"""
    mood = request.args.get("mood")
    with db.connect() as conn:
        rows = conn.execute(
            """
            SELECT m.id, m.body, m.mood, m.author_token IS NOT NULL AS by_friend,
                   (SELECT COUNT(*) FROM prints p WHERE p.message_id = m.id) AS used
            FROM messages m
            WHERE m.hidden = 0 AND (m.mood = ? OR m.mood IS NULL)
            """,
            (mood,),
        ).fetchall()
    if not rows:
        return err("응원이 없어요", 404)

    def score(r):
        return r["used"] - (2 if r["by_friend"] else 0) - (1 if r["mood"] == mood else 0) + random.random()

    best = min(rows, key=score)
    return jsonify({"ok": True, "id": best["id"], "body": best["body"], "author": author_label(best["by_friend"])})


@bp.post("/api/messages")
def write():
    """{token, body, mood?, author_token?}"""
    d = request.get_json(force=True)
    body = " ".join((d.get("body") or "").split())
    if not 4 <= len(body) <= MAX_LEN:
        return err(f"4~{MAX_LEN}자로 써주세요")
    if any(w in body.replace(" ", "") for w in BANNED):
        return err("따뜻한 말로 다시 써줄래요?")
    mood = d.get("mood") if d.get("mood") in MOODS else None
    author = d.get("author_token") if valid_code(d.get("author_token")) else secrets.token_urlsafe(8)
    with db.connect() as conn:
        p = conn.execute("SELECT id FROM prints WHERE token = ?", (d.get("token"),)).fetchone()
        if not p:
            return err("스티커를 찾을 수 없어요", 404)
        if conn.execute("SELECT 1 FROM messages WHERE from_print_id = ?", (p["id"],)).fetchone():
            return err("이 스티커로는 이미 응원을 남겼어요", 409)
        key = _same(body)
        if any(_same(r["body"]) == key for r in conn.execute("SELECT body FROM messages")):
            return err("똑같은 응원이 이미 있어요. 나만의 말로 바꿔줄래요?", 409)
        conn.execute(
            "INSERT INTO messages (body, mood, author_token, from_print_id) VALUES (?, ?, ?, ?)",
            (body, mood, author, p["id"]),
        )
    return jsonify({"ok": True, "author_token": author})


@bp.get("/api/messages")
def wall():
    """?mood=&sort=new|thanks"""
    mood = request.args.get("mood")
    order = "thanks DESC, m.id DESC" if request.args.get("sort") == "thanks" else "m.id DESC"
    where, args = "m.hidden = 0", []
    if mood in MOODS:
        where += " AND m.mood = ?"
        args.append(mood)
    with db.connect() as conn:
        rows = conn.execute(
            f"""
            SELECT m.id, m.body, m.mood, m.created_at, m.author_token IS NOT NULL AS by_friend,
                   (SELECT COUNT(*) FROM thanks t WHERE t.message_id = m.id) AS thanks,
                   (SELECT COUNT(*) FROM prints p WHERE p.message_id = m.id) AS printed
            FROM messages m WHERE {where} ORDER BY {order} LIMIT 200
            """,
            args,
        ).fetchall()
        total = conn.execute("SELECT COUNT(*) FROM messages WHERE hidden = 0").fetchone()[0]
    return jsonify({"ok": True, "total": total, "messages": [{
        "id": r["id"], "body": r["body"], "mood": r["mood"], "date": short_date(r["created_at"]),
        "author": author_label(r["by_friend"]), "thanks": r["thanks"], "printed": r["printed"],
    } for r in rows]})


@bp.get("/api/my/<code>")
def my(code):
    if not valid_code(code):
        return err("잘못된 링크예요", 404)
    with db.connect() as conn:
        received = conn.execute(
            """
            SELECT p.id AS no, p.token, p.created_at, m.body, m.author_token IS NOT NULL AS by_friend,
                   EXISTS(SELECT 1 FROM thanks t WHERE t.print_id = p.id) AS thanked
            FROM prints p JOIN messages m ON m.id = p.message_id
            WHERE p.owner_token = ? ORDER BY p.id DESC
            """,
            (code,),
        ).fetchall()
        sent = conn.execute(
            """
            SELECT m.body, m.created_at,
                   (SELECT COUNT(*) FROM prints p WHERE p.message_id = m.id) AS printed,
                   (SELECT COUNT(*) FROM thanks t WHERE t.message_id = m.id) AS thanks
            FROM messages m WHERE m.author_token = ? ORDER BY m.id DESC
            """,
            (code,),
        ).fetchall()
    return jsonify({
        "ok": True,
        "received": [{"no": r["no"], "token": r["token"], "body": r["body"], "date": short_date(r["created_at"]),
                      "author": author_label(r["by_friend"]), "thanked": bool(r["thanked"])} for r in received],
        "sent": [dict(r) for r in sent],
        "total_thanks": sum(r["thanks"] for r in sent),
    })
