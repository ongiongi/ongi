# 온기 (ONGI) · 위로 자판기

> 재는 건 손끝으로, 받는 건 마음으로

손끝 센서로 지친 정도를 재고, 같은 학교 친구들의 익명 응원을 **위로 스티커**로 건네는 자판기입니다.
스티커의 QR을 찍으면 응원을 써 준 친구에게 "고마워요"를 보내고, 다음 사람을 위한 응원을 남길 수 있어요.
위로가 한 사람에게서 끝나지 않고 학교 안에서 계속 이어집니다.

부산소프트웨어마이스터고 네트워크 방과후 프로젝트 · 2026


## 왜 만들었나요

기숙사 생활을 하는 우리 학교 학생들은 밤늦게까지 이어지는 프로젝트와 수행평가 속에서 자주 지치지만, 마음을 털어놓을 곳이 마땅치 않습니다.
설문에서 학생의 50.3%가 스트레스를 느낀다고 답했지만, 스스로 해결한다는 응답은 17.0%에 그쳤습니다.
그래서 **말하지 않아도** 지친 걸 알아채고 먼저 위로를 건네는 자판기를 만들었습니다.


## 이렇게 동작해요

| 단계 | 하는 일 |
|---|---|
| 1. 측정 | 시작 버튼을 누르고 손끝을 15초 대면 맥박으로 지침 지수(0–100)를 계산 |
| 2. 기분 | 버튼 5개 중 지금 기분을 하나 선택 |
| 3. 출력 | 상태에 맞는 친구의 익명 응원이 **위로 스티커**(50 × 90mm)로 출력 |
| 4. 고마워요 | 스티커 QR을 찍어 응원 작성자에게 고마움 전달 |
| 5. 릴레이 | 다음 사람을 위한 응원을 남기면, 그 응원이 다음 스티커가 됨 |


## 하드웨어

| 부품 | 역할 | 연결 |
|---|---|---|
| Raspberry Pi 4 (Ubuntu) | 전체 제어 · 서버 | — |
| MAX30102 | 손끝 맥박(PPG) 측정 | I2C `0x57` |
| MPU6050 | 측정 중 흔들림 감지 → 다시 측정 | I2C `0x68` |
| 버튼 6개 | 시작 1 · 기분 5 | GPIO |
| NIIMBOT B1 | 위로 스티커 출력 | USB |
| 3D 프린팅 케이스 | 자판기 외관 (본체 · 앞판 · 뚜껑) | — |

### 배선

| 핀 | 연결 |
|---|---|
| 1번 3.3V | MAX30102 · MPU6050 VIN |
| 3번 SDA (GPIO2) | MAX30102 · MPU6050 SDA |
| 5번 SCL (GPIO3) | MAX30102 · MPU6050 SCL |
| 6번 GND | 센서 GND · 버튼 한쪽 |
| GPIO 17 | 시작 버튼 |
| GPIO 5 · 6 · 13 · 19 · 26 | 기분 버튼 1–5 |


## 시스템 구조

```
[센서 · 버튼] → [라즈베리파이 키오스크] → [NIIMBOT B1 · 위로 스티커]
                       │                          │ QR
                       ▼                          ▼
                 [Flask 서버] ◀────────── [고마워요 웹페이지]
                       │
                       ▼
                   [SQLite]  → 새 응원이 다음 사람의 스티커로
```


## 기술 스택

`Python` `gpiozero` `smbus2` `numpy` `Pillow` `qrcode` `niimprint` `Flask` `SQLite`


## 폴더 구조

```
ongi/
├── config.py            # 핀 번호, 측정 시간 등 설정
├── requirements.txt
├── hardware/
│   ├── buttons.py       # 시작 · 기분 버튼
│   ├── max30102.py      # 맥박 센서 읽기
│   ├── mpu6050.py       # 흔들림 센서
│   ├── niimbot.py       # 스티커 출력 (NIIMBOT B1)
│   └── printer.py       # 출력 공통 · PNG 저장
├── kiosk/
│   ├── heart.py         # 맥박 분석 → BPM · RMSSD · SDNN
│   ├── sticker.py       # 위로 스티커 이미지 (384 × 720)
│   └── receipt.py       # 영수증 이미지 (58mm, 이전 버전)
├── server/              # Flask API · DB (작업 중)
├── tests/               # 부품별 테스트
└── data/                # 측정 기록 · 출력 이미지 · DB
```


## 실행 방법

### 1. 설치

```bash
git clone https://github.com/ongiongi/ongi.git
cd ongi
python3 -m venv .venv --system-site-packages
source .venv/bin/activate
pip install -r requirements.txt
sudo apt install -y fonts-nanum i2c-tools
```

### 2. 권한 설정 (처음 한 번)

```bash
sudo usermod -aG i2c,gpio,dialout $USER
# GPIO 권한 (Ubuntu)
echo 'SUBSYSTEM=="gpio", KERNEL=="gpiochip*", GROUP="gpio", MODE="0660"' | sudo tee /etc/udev/rules.d/99-gpio.rules
sudo udevadm control --reload-rules && sudo udevadm trigger
```

설정 후 **로그아웃했다가 다시 로그인**하세요.

### 3. 스티커 프린터 (NIIMBOT B1)

```bash
bash install_niimbot.sh
```

### 4. 부품 테스트

```bash
i2cdetect -y 1                  # 57(MAX30102), 68(MPU6050)이 보이면 OK
python3 tests/test_buttons.py
python3 tests/test_mpu6050.py
python3 tests/test_max30102.py
python3 tests/test_heart.py
python3 tests/test_sticker.py   # data/sticker_preview.png 생성
python3 tests/test_niimbot.py   # 스티커 한 장 출력
```


## API

| 기능 | Method | Endpoint | 상태 |
|---|---|---|---|
| 측정 결과 저장 | POST | `/api/measurements` | 진행 중 |
| 응원 추천 | GET | `/api/messages/recommend` | 예정 |
| 출력 기록 | POST | `/api/prints` | 예정 |
| QR 고마워요 페이지 | GET | `/t/{token}` | 예정 |
| 고마워요 전송 | POST | `/api/thanks` | 예정 |
| 응원 작성 (릴레이) | POST | `/api/messages` | 예정 |
| 응원 숨기기 (관리자) | PATCH | `/api/admin/messages/{id}` | 예정 |
| 통계 | GET | `/api/stats/summary` | 예정 |
| 실시간 대시보드 | WS | `/ws/live` | 예정 |
| 오프라인 동기화 | POST | `/api/sync` | 예정 |


## 팀

| 이름 | 역할 | 맡은 일 |
|---|---|---|
| 손지희 | Hardware | 센서 · 버튼 연결, 지침 지수 측정, 프린터 연결, 자판기 조립 |
| 정수진 | Software | 서버 · DB · API, 위로 스티커 · QR, 고마워요 웹, 3D 케이스 설계 |
