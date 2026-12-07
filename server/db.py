"""DB 연결 · 처음 만들기 (테이블은 schema.sql)"""
import os
import sqlite3

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.environ.get("ONGI_DB", os.path.join(ROOT, "data", "ongi.db"))
SCHEMA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "schema.sql")

# 처음 시작할 때 들어가는 응원 (시범 운영 때 받은 걸로 바꿔도 됨)
SEED = [
    ("오늘도 충분히 잘했어. 쉬어가도 괜찮아.", None),
    ("밤새 고생한 너, 내일은 조금 더 가벼울 거야.", "지침"),
    ("잠깐 눈 감고 숨 세 번만 쉬어보자.", "지침"),
    ("다 못 해도 괜찮아. 여기까지 온 것도 대단해.", "지침"),
    ("걱정되는 마음, 그만큼 열심히 하고 있다는 뜻이야.", "불안"),
    ("생각보다 잘 될 거야. 지금까지도 그랬잖아.", "불안"),
    ("속상한 날엔 맛있는 거 먹고 일찍 자자.", "속상"),
    ("네 탓 아니야. 오늘은 그냥 그런 날이었어.", "속상"),
    ("같은 기숙사 어딘가에 너를 응원하는 사람이 있어.", "외로움"),
    ("혼자인 것 같아도, 이 스티커를 쓴 내가 있어.", "외로움"),
    ("좋은 하루였구나! 그 기분 오래 가길.", "괜찮음"),
    ("오늘의 너를 칭찬해. 내일도 화이팅.", "괜찮음"),
]


def connect():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init():
    with connect() as conn, open(SCHEMA_PATH, encoding="utf-8") as f:
        conn.executescript(f.read())
        if conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0] == 0:
            conn.executemany("INSERT INTO messages (body, mood) VALUES (?, ?)", SEED)


if __name__ == "__main__":
    init()
    print("DB 준비 완료:", DB_PATH)
