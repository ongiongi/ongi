"""고마워요 보내기  POST /api/thanks  {token}  (스티커 한 장당 한 번)"""
from flask import Blueprint, jsonify, request

from server import db
from server.api import err

bp = Blueprint("thanks", __name__)


@bp.post("/api/thanks")
def send():
    token = request.get_json(force=True).get("token")
    with db.connect() as conn:
        p = conn.execute("SELECT id, message_id FROM prints WHERE token = ?", (token,)).fetchone()
        if not p:
            return err("스티커를 찾을 수 없어요", 404)
        conn.execute("INSERT OR IGNORE INTO thanks (print_id, message_id) VALUES (?, ?)", (p["id"], p["message_id"]))
    return jsonify({"ok": True})
