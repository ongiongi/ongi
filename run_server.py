"""서버 켜기:  python3 run_server.py"""
from server.app import create_app

if __name__ == "__main__":
    create_app().run(host="0.0.0.0", port=5000, threaded=True)
