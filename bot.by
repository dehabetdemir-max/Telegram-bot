import os
import time
import requests
from datetime import datetime
import pytz
import telebot

# Token ve Kanal Bilgileri
TOKEN = "9140298847:AAFYAlXNATZqZfKKm3q_mhGu5LZcRFwaGq0"
CHANNEL_NAME = "@dehabetresmikanal"
GUNCEL_LINK = "https://www.dehabet400.com/"

istanbul_tz = pytz.timezone('Europe/Istanbul')
bot = telebot.TeleBot(TOKEN)

# Buton Yapısı
def get_reply_markup():
    return {
        "inline_keyboard": [
            [
                {
                    "text": "DEHABET GİRİŞ",
                    "url": GUNCEL_LINK
                }
            ]
        ]
    }

# Bota özelden gönderilen FOTOĞRAFI (ve varsa açıklamasını) butonlu şekilde kanala atar
@bot.message_handler(content_types=['photo'])
def handle_photo(message):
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

        res = requests.post(url, json=payload)
        if res.status_code == 200:
            bot.reply_to(message, "✅ Fotoğraf butonlu şekilde kanala gönderildi!")
        else:
            bot.reply_to(message, f"⚠️ Gönderilemedi: {res.text}")
    except Exception as e:
        bot.reply_to(message, f"❌ Hata: {e}")

# Bota özelden gönderilen METNİ butonlu şekilde kanala atar (/start hariç)
@bot.message_handler(func=lambda message: message.text and not message.text.startswith('/'))
def handle_text(message):
    try:
        url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
        payload = {
            "chat_id": CHANNEL_NAME,
            "text": message.text,
            "parse_mode": "HTML",
            "reply_markup": get_reply_markup(),
            "disable_web_page_preview": True
        }

        res = requests.post(url, json=payload)
        if res.status_code == 200:
            bot.reply_to(message, "✅ Metin butonlu şekilde kanala gönderildi!")
        else:
            bot.reply_to(message, f"⚠️ Gönderilemedi: {res.text}")
    except Exception as e:
        bot.reply_to(message, f"❌ Hata: {e}")

@bot.message_handler(commands=['start'])
def send_welcome(message):
    bot.reply_to(
        message,
        "🚀 <b>Manuel Paylaşım Botu Hazır!</b>\n\nBana metin ya da görsel (açıklamalı veya açıklamasız) gönder, altına <b>DEHABET GİRİŞ</b> butonunu ekleyip anında kanala paylaşayım.",
        parse_mode="HTML"
    )

if __name__ == '__main__':
    print("Manuel paylaşım botu başlatıldı...")
    while True:
        try:
            bot.infinity_polling(timeout=10, long_polling_timeout=10, skip_pending=True)
        except Exception as e:
            print(f"[{datetime.now(istanbul_tz)}] Polling hatası: {e}")
            time.sleep(5)
