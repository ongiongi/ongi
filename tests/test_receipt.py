"""영수증 테스트: 프린터 없이 PNG로 저장해서 확인해요"""
import _path  # noqa: F401
from hardware.printer import print_receipt
from kiosk.receipt import make_receipt

samples = [
    dict(fatigue=72, mood=2, message="오늘도 충분히 잘했어\n조금 쉬었다 가도 괜찮아", receipt_no=127),
    dict(fatigue=35, mood=4, message="밥은 꼭 챙겨 먹자!", receipt_no=128),
    dict(fatigue=91, mood=1, message="너무 애쓰지 않아도 돼. 오늘은 여기까지만 해도 정말 대단한 거야", receipt_no=129),
]
for s in samples:
    img = make_receipt(qr_url="http://10.150.2.77:5000/t/test" + str(s["receipt_no"]), **s)
    path = print_receipt(img)
    print("저장:", path, img.size)
