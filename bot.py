import time
import requests
from datetime import datetime
import pytz
import telebot
from telebot import types

# Token, Kanal ve Yetki Bilgileri
TOKEN = "9140298847:AAFYAlXNATZqZfKKm3q_mhGu5LZcRFwaGq0"
BOT_USERNAME = "BotKullaniciAdin"  # '@' olmadan yaz
CHANNEL_NAME = "@dehabetresmikanal"
GUNCEL_LINK = "https://dehabetaffilate.com/redirect?referralCode=Telegram"

ONAY_GRUP_ID = -5535314905
ONAY_YETKILILERI = {9105577236, 8026436344}
ADMIN_IDS = {8955500643}

istanbul_tz = pytz.timezone("Europe/Istanbul")
bot = telebot.TeleBot(TOKEN)

# Bellekte tutulan talep durumları (restart'ta sıfırlanır)
bekleyen_kullanicilar = set()
talepler = {}
talep_sayaci = 0

def get_reply_markup():
    bonus_url = f"https://t.me/{BOT_USERNAME}?start=bonus"
    return {
        "inline_keyboard": [
            [
                {"text": "DEHABET GİRİŞ", "url": GUNCEL_LINK},
                {"text": "🎁 DENEME BONUSU", "url": bonus_url}
            ]
        ]
    }

def get_admin_keyboard(talep_id):
    kb = types.InlineKeyboardMarkup()
    kb.add(
        types.InlineKeyboardButton("✅ Onayla", callback_data=f"bonus_onay:{talep_id}"),
        types.InlineKeyboardButton("❌ Reddet", callback_data=f"bonus_red:{talep_id}")
    )
    return kb

@bot.message_handler(commands=["start"])
def send_welcome(message):
    if message.chat.type != "private":
        return

    parts = message.text.split(maxsplit=1)
    param = parts[1].strip() if len(parts) > 1 else ""

    if param == "bonus":
        bekleyen_kullanicilar.add(message.from_user.id)
        bot.reply_to(
            message,
            "🎁 <b>Deneme Bonusu Talebi</b>\n\nLütfen siteye kayıtlı <b>kullanıcı adını</b> yazıp gönder.",
            parse_mode="HTML"
        )
        return

    bot.reply_to(
        message,
        "🚀 <b>Manuel Paylaşım Botu Hazır!</b>\n\n"
        "• Bana metin veya görsel gönder; <b>DEHABET GİRİŞ</b> ve <b>DENEME BONUSU</b> butonlarıyla kanala paylaşayım.\n"
        "• Bonus talebi için: /bonus",
        parse_mode="HTML"
    )

@bot.message_handler(commands=["bonus"])
def bonus_command(message):
    if message.chat.type != "private":
        return
    bekleyen_kullanicilar.add(message.from_user.id)
    bot.reply_to(
        message,
        "🎁 Lütfen deneme bonusu için site <b>kullanıcı adını</b> yaz.",
        parse_mode="HTML"
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith(("bonus_onay:", "bonus_red:")))
def handle_bonus_callback(call):
    if call.from_user.id not in ONAY_YETKILILERI:
        bot.answer_callback_query(call.id, "Bu işlem için yetkin yok.", show_alert=True)
        return

    action, talep_id_str = call.data.split(":", 1)
    talep_id = int(talep_id_str)
    talep = talepler.get(talep_id)

    if not talep:
        bot.answer_callback_query(call.id, "Talep bulunamadı.", show_alert=True)
        return

    if talep["status"] != "pending":
        bot.answer_callback_query(call.id, "Bu talep zaten işlendi.", show_alert=True)
        return

    onaylayan = f"@{call.from_user.username}" if call.from_user.username else str(call.from_user.id)

    if action == "bonus_onay":
        talep["status"] = "approved"
        try:
            bot.send_message(
                talep["user_id"],
                f"✅ <b>Deneme Bonusu Onaylandı!</b>\n\nKullanıcı adı: <code>{talep['username']}</code>\nBonusun hesabına tanımlanmıştır.",
                parse_mode="HTML"
            )
        except Exception:
            pass
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text=call.message.text + f"\n\n🟢 <b>DURUM: ONAYLANDI</b> ({onaylayan})",
            parse_mode="HTML"
        )
        bot.answer_callback_query(call.id, "Onaylandı.")
    else:
        talep["status"] = "rejected"
        try:
            bot.send_message(
                talep["user_id"],
                f"❌ <b>Deneme Bonusu Reddedildi</b>\n\nKullanıcı adı: <code>{talep['username']}</code>\nŞartları kontrol edip tekrar deneyebilirsin.",
                parse_mode="HTML"
            )
        except Exception:
            pass
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text=call.message.text + f"\n\n🔴 <b>DURUM: REDDEDİLDİ</b> ({onaylayan})",
            parse_mode="HTML"
        )
        bot.answer_callback_query(call.id, "Reddedildi.")

@bot.message_handler(content_types=["photo"])
def handle_photo(message):
    if message.chat.type != "private":
        return
    if message.from_user.id not in ADMIN_IDS:
        bot.reply_to(message, "Bu alan sadece yönetici paylaşımı içindir.")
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

@bot.message_handler(func=lambda message: message.text and not message.text.startswith("/"))
def handle_text(message):
    if message.chat.type != "private":
        return

    global talep_sayaci
    user_id = message.from_user.id

    if user_id in bekleyen_kullanicilar:
        bekleyen_kullanicilar.remove(user_id)
        talep_sayaci += 1
        talep_id = talep_sayaci
        site_username = message.text.strip()
        tg_handle = f"@{message.from_user.username}" if message.from_user.username else f"ID:{user_id}"

        talepler[talep_id] = {
            "user_id": user_id,
            "username": site_username,
            "tg_user": tg_handle,
            "status": "pending"
        }

        grup_msg = (
            f"🎁 <b>Yeni Deneme Bonusu Talebi (#{talep_id})</b>\n"
            f"• Site Kullanıcı Adı: <code>{site_username}</code>\n"
            f"• Telegram: {tg_handle} (<code>{user_id}</code>)\n"
            f"• Saat: {datetime.now(istanbul_tz).strftime('%Y-%m-%d %H:%M')}"
        )
        bot.send_message(ONAY_GRUP_ID, grup_msg, parse_mode="HTML", reply_markup=get_admin_keyboard(talep_id))
        bot.reply_to(message, "⏳ Talebin alındı, onaylandıktan sonra buradan bilgi verilecek.")
        return

    if user_id not in ADMIN_IDS:
        bot.reply_to(message, "Bonus talebi için /bonus yazabilirsin.")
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
    print("Manuel paylaşım + grup onaylı bonus botu başlatıldı...")
    while True:
        try:
            bot.infinity_polling(timeout=10, long_polling_timeout=10, skip_pending=True)
        except Exception as e:
            print(f"[{datetime.now(istanbul_tz)}] Polling hatası: {e}")
            time.sleep(5)
