import time
import requests
from datetime import datetime
import pytz
import telebot

TOKEN = "9140298847:AAEDPqc_OOMb7EUxoi_gt6UTkiL847Uhk0w"
BONUS_BOT_USERNAME = "dehabetbonusbot"
CHANNEL_NAME = "@dehabetresmikanal"
GUNCEL_LINK = "https://dehabetaffilate.com/redirect?referralCode=Telegram"

ADMIN_IDS = {8955500643}

istanbul_tz = pytz.timezone("Europe/Istanbul")
bot = telebot.TeleBot(TOKEN)

def get_reply_markup():
    bonus_url = f"https://t.me/{BONUS_BOT_USERNAME}?start=bonus"
    return {
        "inline_keyboard": [
            [
                {"text": "DEHABET GİRİŞ", "url": GUNCEL_LINK},
                {"text": "🎁 DENEME BONUSU", "url": bonus_url}
            ]
        ]
    }

@bot.message_handler(commands=["start"])
def send_welcome(message):
    if message.chat.type != "private":
        return
    if message.from_user.id not in ADMIN_IDS:
        return
    bot.reply_to(
        message,
        "🚀 <b>Paylaşım Botu Hazır!</b>\n\nMetin veya görsel gönder; <b>DEHABET GİRİŞ</b> ve <b>🎁 DENEME BONUSU</b> butonlarıyla kanala paylaşayım.",
        parse_mode="HTML"
    )

@bot.message_handler(content_types=["photo"])
def handle_photo(message):
    if message.chat.type != "private" or message.from_user.id not in ADMIN_IDS:
        return
    try:
        file_id = message.photo[-1].file_id
        caption = message.caption if message.caption else ""
        url = f"https://api.telegram.org/bot{TOKEN}/sendPhoto"
        payload = {
            "chat_id": CHANNEL_NAME,
            "photo": file_id,
            "caption": caption,
            "parse_mode": "HTML",
            "reply_markup": get_reply_markup()
        }
        res = requests.post(url, json=payload, timeout=15)
        if res.status_code == 200:
            bot.reply_to(message, "✅ Fotoğraf butonlu şekilde kanala gönderildi!")
        else:
            bot.reply_to(message, f"⚠️ Gönderilemedi: {res.text}")
    except Exception as e:
        bot.reply_to(message, f"❌ Hata: {e}")

@bot.message_handler(func=lambda message: message.chat.type == "private" and message.text and not message.text.startswith("/"))
def handle_text(message):
    if message.from_user.id not in ADMIN_IDS:
        return
    try:
        url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
        payload = {
            "chat_id": CHANNEL_NAME,
            "text": message.text,
            "parse_mode": "HTML",
            "reply_markup": get_reply_markup(),
            "disable_web_page_preview": True
        }
        res = requests.post(url, json=payload, timeout=15)
        if res.status_code == 200:
            bot.reply_to(message, "✅ Metin butonlu şekilde kanala gönderildi!")
        else:
            bot.reply_to(message, f"⚠️ Gönderilemedi: {res.text}")
    except Exception as e:
        bot.reply_to(message, f"❌ Hata: {e}")

if __name__ == "__main__":
    print("Paylaşım botu başlatıldı...")
    while True:
        try:
            bot.infinity_polling(timeout=10, long_polling_timeout=10, skip_pending=True)
        except Exception as e:
            print(f"[{datetime.now(istanbul_tz)}] Polling hatası: {e}")
            time.sleep(5)
