"""관리자 (로그인해야만 쓸 수 있음, 보안은 server/security.py)
  POST  /api/admin/login            {password} → {csrf}
  POST  /api/admin/logout
  GET   /api/admin/session          로그인 상태 확인
  GET   /api/admin/overview         대시보드 데이터
  GET   /api/admin/messages         응원 전체
  PATCH /api/admin/messages/<id>    {hidden: true/false}  (헤더 X-CSRF-Token)
"""
from flask import Blueprint, jsonify, request, session

from server import db, security
from server.security import admin_required

bp = Blueprint("admin", __name__)


@bp.post("/api/admin/login")
def login():
    wait = security.locked_for()
    if wait:
        return jsonify({"ok": False, "error": f"너무 많이 틀렸어요. {wait // 60 + 1}분 뒤에 다시 해주세요"}), 429
    csrf = security.try_login((request.get_json(silent=True) or {}).get("password", ""))
    if not csrf:
        wait = security.locked_for()
        msg = f"너무 많이 틀렸어요. {wait // 60 + 1}분 뒤에 다시 해주세요" if wait else "비밀번호가 맞지 않아요"
        return jsonify({"ok": False, "error": msg}), 429 if wait else 401
    return jsonify({"ok": True, "csrf": csrf})


@bp.post("/api/admin/logout")
def logout():
    session.clear()
    return jsonify({"ok": True})


@bp.get("/api/admin/session")
def session_state():
    if security.is_admin():
        return jsonify({"ok": True, "csrf": session.get("csrf")})
    return jsonify({"ok": False}), 401


@bp.get("/api/admin/messages")
@admin_required
def list_all():
    with db.connect() as conn:
        rows = conn.execute("SELECT id, body, mood, hidden, created_at FROM messages ORDER BY id DESC").fetchall()
    return jsonify([dict(r) for r in rows])


@bp.patch("/api/admin/messages/<int:mid>")
@admin_required
def hide(mid):
    hidden = 1 if (request.get_json(silent=True) or {}).get("hidden", True) else 0
    with db.connect() as conn:
        conn.execute("UPDATE messages SET hidden = ? WHERE id = ?", (hidden, mid))
    return jsonify({"ok": True})


@bp.get("/api/admin/overview")
@admin_required
def overview():
    """관리자 대시보드용: 지침 지수 분포 · 최근 활동 · 응원 목록"""
    with db.connect() as conn:
        bands = conn.execute(
            """
            SELECT SUM(fatigue < 40) AS low, SUM(fatigue >= 40 AND fatigue < 70) AS mid, SUM(fatigue >= 70) AS high
            FROM measurements
            """
        ).fetchone()
        recent = conn.execute(
            """
            SELECT p.id, p.created_at, me.fatigue, me.mood, m.body,
                   EXISTS(SELECT 1 FROM thanks t WHERE t.print_id = p.id) AS thanked,
                   EXISTS(SELECT 1 FROM messages x WHERE x.from_print_id = p.id) AS relayed
            FROM prints p
            JOIN messages m ON m.id = p.message_id
            LEFT JOIN measurements me ON me.id = p.measurement_id
            ORDER BY p.id DESC LIMIT 8
            """
        ).fetchall()
        msgs = conn.execute(
            """
            SELECT m.id, m.body, m.mood, m.hidden, m.created_at, m.author_token IS NOT NULL AS by_friend,
                   (SELECT COUNT(*) FROM prints p WHERE p.message_id = m.id) AS printed,
                   (SELECT COUNT(*) FROM thanks t WHERE t.message_id = m.id) AS thanks
            FROM messages m ORDER BY m.id DESC LIMIT 100
            """
        ).fetchall()
    return jsonify({
        "ok": True,
        "bands": [["여유 (0–39)", bands["low"] or 0], ["보통 (40–69)", bands["mid"] or 0], ["지침 (70–100)", bands["high"] or 0]],
        "recent": [dict(r, time=r["created_at"][11:16]) for r in recent],
        "messages": [dict(r) for r in msgs],
    })
