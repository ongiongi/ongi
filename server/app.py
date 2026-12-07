"""온기 서버 (Flask)

실행:  python3 run_server.py
폰:    http://<파이 IP>:5000/t/<토큰>   ← 스티커 QR
       http://<파이 IP>:5000/me         ← 내 보관함
       http://<파이 IP>:5000/wall       ← 응원 벽
"""
from flask import Flask, render_template

from server import db, live
from server.api import MAX_LEN, MOODS, admin, measurements, messages, prints, stats, sync, thanks


def create_app():
    app = Flask(__name__)
    app.json.ensure_ascii = False
    db.init()

    for module in (measurements, messages, prints, thanks, stats, admin, sync, live):
        app.register_blueprint(module.bp)

    @app.get("/t/<token>")
    def thanks_page(token):
        return render_template("thanks.html", token=token, moods=MOODS, max_len=MAX_LEN)

    @app.get("/me")
    def my_page():
        return render_template("me.html")

    @app.get("/wall")
    def wall_page():
        return render_template("wall.html", moods=MOODS)

    return app
