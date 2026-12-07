"""관리자: 이상한 응원 숨기기
  GET   /api/admin/messages?key=...
  PATCH /api/admin/messages/<id>   헤더 X-Admin-Key, {hidden: true/false}
"""
import os

from flask import Blueprint, abort, jsonify, request

from server import db

bp = Blueprint("admin", __name__)
ADMIN_KEY = os.environ.get("ONGI_ADMIN_KEY", "ongi-admin")


@bp.get("/api/admin/messages")
def list_all():
    if request.args.get("key") != ADMIN_KEY:
        abort(403)
    with db.connect() as conn:
        rows = conn.execute("SELECT id, body, mood, hidden, created_at FROM messages ORDER BY id DESC").fetchall()
    return jsonify([dict(r) for r in rows])


@bp.patch("/api/admin/messages/<int:mid>")
def hide(mid):
    if request.headers.get("X-Admin-Key") != ADMIN_KEY:
        abort(403)
    hidden = 1 if request.get_json(force=True).get("hidden", True) else 0
    with db.connect() as conn:
        conn.execute("UPDATE messages SET hidden = ? WHERE id = ?", (hidden, mid))
    return jsonify({"ok": True})
