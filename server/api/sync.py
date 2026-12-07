"""오프라인 동기화  POST /api/sync

와이파이가 끊긴 동안 키오스크가 뽑은 스티커 기록을 나중에 한꺼번에 올림.
{items: [{fatigue, mood, bpm, rmssd, message_id, token}, ...]}
token은 키오스크가 직접 만든 것 (QR에 이미 찍혀 나감)
"""
from flask import Blueprint, jsonify, request

from server import db
from server.api import MOODS

bp = Blueprint("sync", __name__)


@bp.post("/api/sync")
def sync():
    items = request.get_json(force=True).get("items", [])
    saved = 0
    with db.connect() as conn:
        for it in items:
            if it.get("mood") not in MOODS or not it.get("token"):
                continue
            if conn.execute("SELECT 1 FROM prints WHERE token = ?", (it["token"],)).fetchone():
                saved += 1  # 이미 올라간 건 건너뜀
                continue
            cur = conn.execute(
                "INSERT INTO measurements (fatigue, mood, bpm, rmssd) VALUES (?, ?, ?, ?)",
                (int(it.get("fatigue", 0)), it["mood"], it.get("bpm"), it.get("rmssd")),
            )
            conn.execute(
                "INSERT INTO prints (token, message_id, measurement_id) VALUES (?, ?, ?)",
                (it["token"], it["message_id"], cur.lastrowid),
            )
            saved += 1
    return jsonify({"ok": True, "saved": saved})
