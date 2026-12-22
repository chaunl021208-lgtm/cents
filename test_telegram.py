
import os
import requests

token = os.environ["TELEGRAM_TOKEN"]
chat_id = os.environ["CHAT_ID"]

url = f"https://api.telegram.org/bot{token}/sendMessage"

response = requests.post(url, json={
    "chat_id": chat_id,
    "text": "🎉 Telegram CEnT-S Bot is working!"
})

print(response.status_code)
print(response.text)
response.raise_for_status()
