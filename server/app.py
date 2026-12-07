"""온기 서버 (Flask)

실행:  python3 run_server.py
폰:    http://<파이 IP>:5000/t/<토큰>   ← 스티커 QR
       http://<파이 IP>:5000/me         ← 내 보관함
       http://<파이 IP>:5000/wall       ← 응원 벽
"""
from datetime import timedelta

from flask import Flask, render_template

from server import db, live, security
from server.api import MAX_LEN, MOODS, admin, measurements, messages, prints, stats, sync, thanks


def create_app():
    app = Flask(__name__)
    app.json.ensure_ascii = False
    db.init()

    # 관리자 로그인 쿠키 설정 (server/security.py)
    app.secret_key = security.secret_key()
    app.config.update(
        SESSION_COOKIE_HTTPONLY=True,      # 자바스크립트로 쿠키 못 훔치게
        SESSION_COOKIE_SAMESITE="Strict",  # 다른 사이트에서 몰래 요청 못 하게
        PERMANENT_SESSION_LIFETIME=timedelta(hours=security.SESSION_HOURS),
    )
    security.ensure_password()

    @app.after_request
    def no_cache_admin(resp):
        from flask import request
        if request.path.startswith(("/admin", "/api/admin")):
            resp.headers["Cache-Control"] = "no-store"
            resp.headers["X-Frame-Options"] = "DENY"
        return resp

    for module in (measurements, messages, prints, thanks, stats, admin, sync, live):
        app.register_blueprint(module.bp)

    @app.get("/t/<token>")
    def thanks_page(token):
        return render_template("thanks.html", token=token, moods=MOODS, max_len=MAX_LEN)

    @app.get("/me")
    def my_page():
        return render_template("me.html")

    @app.get("/admin")
    def admin_page():
        return render_template("admin.html", moods=MOODS)

    @app.get("/wall")
    def wall_page():
        return render_template("wall.html", moods=MOODS)

    return app
