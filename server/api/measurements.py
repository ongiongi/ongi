"""측정 결과 저장  POST /api/measurements"""
from flask import Blueprint, jsonify, request

from server import db
from server.api import MOODS, err

bp = Blueprint("measurements", __name__)


@bp.post("/api/measurements")
def create():
    """{fatigue, mood, bpm?, rmssd?} → {id}"""
    d = request.get_json(force=True)
    try:
        fatigue = max(0, min(100, int(d["fatigue"])))
    except (KeyError, TypeError, ValueError):
        return err("fatigue(0~100)가 필요해요")
    if d.get("mood") not in MOODS:
        return err(f"mood는 {MOODS} 중 하나")
    with db.connect() as conn:
        cur = conn.execute(
            "INSERT INTO measurements (fatigue, mood, bpm, rmssd) VALUES (?, ?, ?, ?)",
            (fatigue, d["mood"], d.get("bpm"), d.get("rmssd")),
        )
    return jsonify({"ok": True, "id": cur.lastrowid})
