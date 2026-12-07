"""스티커 출력 기록
  POST /api/prints            출력할 때 QR 토큰 발급 (키오스크)
  GET  /api/prints/<token>    QR 페이지가 불러오는 정보 (?me=코드 → 내 보관함에 저장)
"""
import secrets

from flask import Blueprint, jsonify, request

from server import db
from server.api import author_label, err, short_date, valid_code

bp = Blueprint("prints", __name__)


@bp.post("/api/prints")
def create():
    """{message_id, measurement_id?} → {id, token, url}"""
    d = request.get_json(force=True)
    token = secrets.token_urlsafe(6)
    with db.connect() as conn:
        if not conn.execute("SELECT 1 FROM messages WHERE id = ?", (d.get("message_id"),)).fetchone():
            return err("없는 응원이에요", 404)
        cur = conn.execute(
            "INSERT INTO prints (token, message_id, measurement_id) VALUES (?, ?, ?)",
            (token, d["message_id"], d.get("measurement_id")),
        )
    return jsonify({"ok": True, "id": cur.lastrowid, "token": token,
                    "url": request.host_url.rstrip("/") + "/t/" + token})


@bp.get("/api/prints/<token>")
def get(token):
    me = request.args.get("me")
    with db.connect() as conn:
        if valid_code(me):
            conn.execute("UPDATE prints SET owner_token = ? WHERE token = ? AND owner_token IS NULL", (me, token))
        p = conn.execute(
            """
            SELECT p.id, p.created_at, m.body, m.author_token IS NOT NULL AS by_friend,
                   EXISTS(SELECT 1 FROM thanks t WHERE t.print_id = p.id) AS thanked,
                   EXISTS(SELECT 1 FROM messages x WHERE x.from_print_id = p.id) AS relayed
            FROM prints p JOIN messages m ON m.id = p.message_id
            WHERE p.token = ?
            """,
            (token,),
        ).fetchone()
        total = conn.execute("SELECT COUNT(*) FROM thanks").fetchone()[0]
    if not p:
        return err("스티커를 찾을 수 없어요", 404)
    return jsonify({
        "ok": True, "no": p["id"], "body": p["body"], "date": short_date(p["created_at"]),
        "author": author_label(p["by_friend"]), "thanked": bool(p["thanked"]),
        "relayed": bool(p["relayed"]), "total_thanks": total,
    })
