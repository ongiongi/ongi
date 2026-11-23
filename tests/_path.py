# tests 폴더에서 실행해도 config, hardware, kiosk를 찾을 수 있게 해줘요
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
