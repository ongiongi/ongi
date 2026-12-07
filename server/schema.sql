-- 온기 DB (SQLite)

CREATE TABLE IF NOT EXISTS measurements (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    fatigue    INTEGER NOT NULL,          -- 지침 지수 0~100
    mood       TEXT    NOT NULL,          -- 기분 버튼
    bpm        REAL,
    rmssd      REAL,
    created_at TEXT    DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS messages (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    body          TEXT    NOT NULL,
    mood          TEXT,                   -- 어울리는 기분 (NULL = 모두)
    author_token  TEXT,                   -- 작성자 익명 코드
    from_print_id INTEGER,                -- 어떤 스티커를 받고 쓴 응원인지 (릴레이)
    hidden        INTEGER DEFAULT 0,      -- 관리자 숨김
    created_at    TEXT    DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS prints (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    token          TEXT    UNIQUE NOT NULL,   -- QR 주소에 들어가는 값
    message_id     INTEGER NOT NULL REFERENCES messages(id),
    measurement_id INTEGER REFERENCES measurements(id),
    owner_token    TEXT,                      -- QR 찍은 사람 익명 코드 (받은 응원 보관함)
    created_at     TEXT    DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS thanks (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    print_id   INTEGER UNIQUE NOT NULL REFERENCES prints(id),  -- 스티커 한 장당 한 번
    message_id INTEGER NOT NULL REFERENCES messages(id),
    created_at TEXT    DEFAULT (datetime('now', 'localtime'))
);
