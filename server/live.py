"""실시간 숫자  GET /api/live

브라우저가 연결해두면 2초마다 통계를 보내줌 (Server-Sent Events, 추가 설치 없음)
대시보드에서:  new EventSource("/api/live").onmessage = e => JSON.parse(e.data)
"""
import json
import time

from flask import Blueprint, Response

from server.api.stats import summary

bp = Blueprint("live", __name__)


@bp.get("/api/live")
def live():
    def stream():
        last = None
        while True:
            now = json.dumps(summary(), ensure_ascii=False)
            if now != last:
                yield f"data: {now}\n\n"
                last = now
            else:
                yield ": ping\n\n"
            time.sleep(2)
    return Response(stream(), mimetype="text/event-stream", headers={"Cache-Control": "no-cache"})
