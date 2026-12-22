
import os
import json
import urllib.request
from pathlib import Path

import requests
from bs4 import BeautifulSoup

URL = "https://testcisia.it/calendario.php?tolc=cents&l=gb&lingua=inglese"
STATE_FILE = Path("bot_state.json")

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")


def load_state():
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text())
    return {"notified": []}


def save_state(state):
    STATE_FILE.write_text(
        json.dumps(state, indent=2, ensure_ascii=False)
    )


def get_available_dates():
    response = requests.get(
        URL,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    results = []

    for table in soup.find_all("table"):
        headers = [
            th.get_text(" ", strip=True).upper()
            for th in table.find_all("th")
        ]

        if not headers or "FORMAT" not in headers:
            continue

        for tr in table.find_all("tr"):
            cells = [
                td.get_text(" ", strip=True)
                for td in tr.find_all("td")
            ]

            if len(cells) != len(headers):
                continue

            row = dict(zip(headers, cells))

            if "CENT@HOME" not in row.get("FORMAT", "").upper():
                continue

            status = row.get("STATE", "").upper()
            seats = row.get("SEATS", "").strip()

            available = (
                "AVAILABLE" in status
                and "NOT LONGER" not in status
            )

            if seats.isdigit() and int(seats) > 0:
                available = True

            if available:
                results.append({
                    "university": row.get("UNIVERSITY", ""),
                    "city": row.get("CITY", ""),
                    "date": row.get("DATE", ""),
                    "deadline": row.get("BOOKINGS DEADLINE", ""),
                    "seats": seats
                })

    return results


def send_telegram(message):
    if not TELEGRAM_TOKEN or not CHAT_ID:
        print("Telegram credentials are missing.")
        return

    api = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"

    payload = json.dumps({
        "chat_id": CHAT_ID,
        "text": message
    }).encode()

    request = urllib.request.Request(
        api,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=20) as response:
        print(response.read().decode())


def main():
    state = load_state()
    old_notified = set(state.get("notified", []))

    dates = get_available_dates()

    current = {
        json.dumps(item, sort_keys=True): item
        for item in dates
    }

    new_dates = [
        item for key, item in current.items()
        if key not in old_notified
    ]

    if new_dates:
        for item in new_dates:
            message = (
                "🚨 CEnT-S CENT@HOME AVAILABLE!\n\n"
                f"University: {item['university']}\n"
                f"City: {item['city']}\n"
                f"Test date: {item['date']}\n"
                f"Booking deadline: {item['deadline']}\n"
                f"Seats: {item['seats']}\n\n"
                f"Register here:\n{URL}"
            )

            send_telegram(message)

    state["notified"] = list(current.keys())
    save_state(state)

    print(f"Checked successfully. Available dates: {len(dates)}")
    print(f"New notifications: {len(new_dates)}")


if __name__ == "__main__":
    main()
