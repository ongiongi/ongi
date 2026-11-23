"""시작 버튼 1개 + 기분 버튼 5개 읽기

배선: 버튼 한쪽 다리 → GPIO 핀, 다른 쪽 다리 → GND
(라즈베리파이 내부 풀업을 쓰므로 저항이 필요 없어요)
"""
from threading import Event
from typing import Optional

from gpiozero import Button

import config


class Buttons:
    def __init__(self):
        self.start = Button(config.START_BUTTON, pull_up=True, bounce_time=0.05)
        self.moods = [Button(pin, pull_up=True, bounce_time=0.05) for pin in config.MOOD_BUTTONS]

    def wait_start(self, timeout: Optional[float] = None) -> bool:
        """시작 버튼이 눌릴 때까지 기다려요. 눌리면 True, 시간 초과면 False"""
        return self.start.wait_for_press(timeout)

    def wait_mood(self, timeout: Optional[float] = None) -> Optional[int]:
        """기분 버튼(1~5단계) 중 하나가 눌릴 때까지 기다려요. 눌린 단계를 돌려줘요."""
        pressed = Event()
        result = {"mood": None}

        def make_handler(level):
            def handler():
                if not pressed.is_set():
                    result["mood"] = level
                    pressed.set()
            return handler

        for i, b in enumerate(self.moods, start=1):
            b.when_pressed = make_handler(i)

        pressed.wait(timeout)

        for b in self.moods:
            b.when_pressed = None
        return result["mood"]

    def close(self):
        self.start.close()
        for b in self.moods:
            b.close()
