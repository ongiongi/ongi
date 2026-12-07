"""와이파이가 끊겨도 자판기는 계속 돌아가게

- 서버에서 응원을 받을 때마다 data/messages_cache.json 에 저장해 둠
- 서버가 안 되면 저장해 둔 응원으로 스티커를 뽑고, 기록은 data/offline_queue.jsonl 에 쌓아 둠
- 서버가 다시 되면 POST /api/sync 로 한꺼번에 올림
"""
import json
import os
import random

DATA = "data"
CACHE = os.path.join(DATA, "messages_cache.json")
QUEUE = os.path.join(DATA, "offline_queue.jsonl")


def save_cache(msg):
    os.makedirs(DATA, exist_ok=True)
    cache = load_cache()
    cache[str(msg["id"])] = {"id": msg["id"], "body": msg["body"], "author": msg.get("author", "온기")}
    with open(CACHE, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False)


def load_cache():
    try:
        with open(CACHE, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def pick_cached():
    cache = load_cache()
    if cache:
        return random.choice(list(cache.values()))
    return {"id": 1, "body": "오늘도 충분히 잘했어. 쉬어가도 괜찮아.", "author": "온기"}  # 첫 기본 응원


def add(item):
    os.makedirs(DATA, exist_ok=True)
    with open(QUEUE, "a", encoding="utf-8") as f:
        f.write(json.dumps(item, ensure_ascii=False) + "\n")


def pending():
    try:
        with open(QUEUE, encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]
    except FileNotFoundError:
        return []


def flush(post):
    """post: (path, data) → 응답 dict. 다 올라가면 큐 비움"""
    items = pending()
    if not items:
        return 0
    post("/api/sync", {"items": items})
    os.remove(QUEUE)
    return len(items)
