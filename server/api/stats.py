"""통계  GET /api/stats/summary"""
from flask import Blueprint, jsonify

from server import db

bp = Blueprint("stats", __name__)


def summary():
    with db.connect() as conn:
        one = lambda q: conn.execute(q).fetchone()[0]
        moods = conn.execute("SELECT mood, COUNT(*) c FROM measurements GROUP BY mood").fetchall()
        return {
            "measurements": one("SELECT COUNT(*) FROM measurements"),
            "avg_fatigue": round(one("SELECT IFNULL(AVG(fatigue), 0) FROM measurements"), 1),
            "prints": one("SELECT COUNT(*) FROM prints"),
            "thanks": one("SELECT COUNT(*) FROM thanks"),
            "relay_messages": one("SELECT COUNT(*) FROM messages WHERE author_token IS NOT NULL"),
            "moods": {r["mood"]: r["c"] for r in moods},
        }


@bp.get("/api/stats/summary")
def get():
    return jsonify({"ok": True, **summary()})
