import os
import re
import sys
from datetime import datetime, timedelta, timezone
import requests
from bs4 import BeautifulSoup

URL = "https://sport.gssi.or.kr/lecture/list/01"
TARGET_KEYWORD = "19_월자유_5부"

BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")
TEST_NOTIFY = os.environ.get("TEST_NOTIFY", "false").lower() == "true"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/130.0.0.0 Safari/537.36"
    )
}


def send_telegram(message: str) -> None:
    if not BOT_TOKEN or not CHAT_ID:
        print("오류: TELEGRAM_BOT_TOKEN 또는 TELEGRAM_CHAT_ID가 설정되지 않았습니다.")
        sys.exit(1)

    api_url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": CHAT_ID,
        "text": message,
        "disable_web_page_preview": True,
    }
    res = requests.post(api_url, json=payload, timeout=15)
    res.raise_for_status()
    print("텔레그램 알림 발송 완료")


def check_availability() -> None:
    kst = timezone(timedelta(hours=9))
    now_str = datetime.now(kst).strftime("%Y-%m-%d %H:%M:%S")

    res = requests.get(URL, headers=HEADERS, timeout=20)
    res.raise_for_status()

    soup = BeautifulSoup(res.content, "html.parser")
    target_row = None

    for tr in soup.find_all("tr"):
        if TARGET_KEYWORD in tr.get_text(" ", strip=True):
            target_row = tr
            break

    if not target_row:
        print(f"[{now_str}] '{TARGET_KEYWORD}' 항목을 페이지 HTML에서 찾지 못했습니다.")
        print("참고: 페이지가 JS 동적 로딩이거나 별도 검색 파라미터가 필요할 수 있습니다.")
        if TEST_NOTIFY:
            send_telegram(
                f"⚠️ [테스트 결과]\n'{TARGET_KEYWORD}' 항목을 HTML에서 못 찾았습니다.\n"
                f"GitHub Actions 로그를 확인해 주세요.\n확인시각: {now_str}"
            )
        return

    row_text = re.sub(r"\s+", " ", target_row.get_text(" ", strip=True))
    print(f"[{now_str}] 추출된 행 텍스트: {row_text}")

    count_match = re.search(r"(\d+)\s*명", row_text)
    remaining = int(count_match.group(1)) if count_match else 0

    if "접수마감" in row_text:
        status = "접수마감"
    elif "준비중" in row_text:
        status = "준비중"
    else:
        status = "접수 가능(확인 필요)"

    print(f"[{now_str}] 잔여인원: {remaining}명 / 상태: {status}")

    if remaining > 0:
        msg = (
            f"🏸 [마곡 배드민턴 월자유 5부 빈자리 발생!]\n\n"
            f"• 잔여인원: {remaining}명\n"
            f"• 현재상태: {status}\n"
            f"• 확인시각: {now_str}\n\n"
            f"바로가기: {URL}"
        )
        send_telegram(msg)
    elif TEST_NOTIFY:
        msg = (
            f"✅ [연동 테스트 성공]\n"
            f"현재 {TARGET_KEYWORD} 상태 정상 감시 중입니다.\n"
            f"• 잔여인원: {remaining}명\n"
            f"• 현재상태: {status}\n"
            f"• 확인시각: {now_str}"
        )
        send_telegram(msg)


if __name__ == "__main__":
    check_availability()
