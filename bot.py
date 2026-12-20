import os
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
import requests

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
CHANNEL_ID = os.environ.get("CHANNEL_ID", "@barhol356hte").strip()
FOOTBALL_API_KEY = os.environ.get("FOOTBALL_API_KEY", "").strip()
POLL_INTERVAL = int(os.environ.get("POLL_INTERVAL", "900"))
PORT = int(os.environ.get("PORT", "10000"))

API_BASE = "https://v3.football.api-sports.io"


class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"PRIME GOAL BOT is running")

    def log_message(self, format, *args):
        return


def start_health_server() -> None:
    server = HTTPServer(("0.0.0.0", PORT), HealthHandler)
    server.serve_forever()


def send_telegram(text: str) -> None:
    if not BOT_TOKEN:
        print("BOT_TOKEN is missing.")
        return
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": CHANNEL_ID,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": False,
    }
    try:
        r = requests.post(url, json=payload, timeout=20)
        print("Telegram status:", r.status_code, r.text[:200])
    except Exception as e:
        print("Telegram error:", e)


def fetch_today_fixtures() -> list:
    if not FOOTBALL_API_KEY:
        return []
    today = time.strftime("%Y-%m-%d", time.gmtime())
    headers = {"x-apisports-key": FOOTBALL_API_KEY}
    try:
        r = requests.get(
            f"{API_BASE}/fixtures",
            headers=headers,
            params={"date": today},
            timeout=20,
        )
        data = r.json()
        return data.get("response", [])
    except Exception as e:
        print("API error:", e)
        return []


def format_fixture_post(item: dict) -> str:
    league = item.get("league", {}).get("name", "بطولة")
    teams = item.get("teams", {})
    home = teams.get("home", {}).get("name", "الفريق 1")
    away = teams.get("away", {}).get("name", "الفريق 2")
    goals = item.get("goals", {})
    status = item.get("fixture", {}).get("status", {}).get("short", "NS")
    kickoff = item.get("fixture", {}).get("date", "")[11:16]

    if status in ("FT", "AET", "PEN"):
        header = "⚽ <b>نتيجة المباراة | PRIME GOAL</b>"
        score_line = f"<b>{home}</b> {goals.get('home', 0)} - {goals.get('away', 0)} <b>{away}</b>"
        state_line = "انتهت المباراة"
    elif status in ("1H", "2H", "HT", "LIVE"):
        header = "🔴 <b>مباشر الآن | PRIME GOAL</b>"
        score_line = f"<b>{home}</b> {goals.get('home', 0)} - {goals.get('away', 0)} <b>{away}</b>"
        state_line = f"الحالة: {status}"
    else:
        header = "📅 <b>موعد مباراة | PRIME GOAL</b>"
        score_line = f"<b>{home}</b> × <b>{away}</b>"
        state_line = f"الساعة (UTC): {kickoff}"

    return (
        f"{header}\n"
        f"🏆 {league}\n"
        f"{score_line}\n"
        f"🕒 {state_line}\n"
        f"📺 الملخصات الرسمية: تُنشر عبر القنوات الرسمية للحقوق فقط."
    )


def run_once(seen_states: dict) -> None:
    fixtures = fetch_today_fixtures()
    if not fixtures:
        print("No fixtures fetched or FOOTBALL_API_KEY not set yet.")
        return

    posted = 0
    for item in fixtures:
        fix_id = str(item.get("fixture", {}).get("id", ""))
        status = item.get("fixture", {}).get("status", {}).get("short", "")
        goals = item.get("goals", {})
        sig = f"{status}:{goals.get('home')}-{goals.get('away')}"

        if fix_id and seen_states.get(fix_id) != sig:
            seen_states[fix_id] = sig
            send_telegram(format_fixture_post(item))
            posted += 1
            time.sleep(2)
            if posted >= 5:
                break


def bot_loop() -> None:
    print("PRIME GOAL BOT started...")
    send_telegram(
        "🔥 <b>PRIME GOAL BOT</b> متصل الآن وجاهز لنشر المواعيد والنتائج الرسمية."
    )
    seen_states = {}
    while True:
        run_once(seen_states)
        time.sleep(POLL_INTERVAL)


def main() -> None:
    threading.Thread(target=start_health_server, daemon=True).start()
    bot_loop()


if __name__ == "__main__":
    main()
