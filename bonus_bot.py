import time
from datetime import datetime
import pytz
import telebot
from telebot import types

BONUS_TOKEN = "9025516672:AAGMTbh4htOWWK4vKHh6_dr-yFAAMD0-fvw"
ONAY_GRUP_ID = -5535314905
ONAY_YETKILILERI = {9105577236, 8026436344, 8955500643, 8399617180, 9192911203}

istanbul_tz = pytz.timezone("Europe/Istanbul")
bot = telebot.TeleBot(BONUS_TOKEN)

bekleyen_kullanicilar = set()
talepler = {}
talep_sayaci = 0

def get_admin_keyboard(talep_id):
    kb = types.InlineKeyboardMarkup()
    kb.add(
        types.InlineKeyboardButton("✅ Onayla", callback_data=f"bonus_onay:{talep_id}"),
        types.InlineKeyboardButton("❌ Reddet", callback_data=f"bonus_red:{talep_id}")
    )
    return kb

@bot.message_handler(commands=["start", "bonus"])
def send_bonus_prompt(message):
    if message.chat.type != "private":
        return
    bekleyen_kullanicilar.add(message.from_user.id)
    bot.send_message(
        message.chat.id,
        "🎁 <b>Deneme Bonusu Talebi</b>\n\nLütfen siteye kayıtlı <b>kullanıcı adını</b> yazıp gönder.",
        parse_mode="HTML"
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith(("bonus_onay:", "bonus_red:")))
def handle_callback(call):
    if call.from_user.id not in ONAY_YETKILILERI:
        bot.answer_callback_query(call.id, "Bu işlem için yetkin yok.", show_alert=True)
        return

    action, talep_id_str = call.data.split(":", 1)
    talep_id = int(talep_id_str)
    talep = talepler.get(talep_id)

    if not talep or talep["status"] != "pending":
        bot.answer_callback_query(call.id, "Bu talep zaten işlendi.", show_alert=True)
        return

    onaylayan = f"@{call.from_user.username}" if call.from_user.username else str(call.from_user.id)
    base_text = call.message.html_text if call.message.html_text else call.message.text

    if action == "bonus_onay":
        talep["status"] = "approved"
        try:
            bot.send_message(
                talep["user_id"],
                f"✅ <b>Deneme Bonusu Onaylandı!</b>\n\nKullanıcı adı: <code>{talep['username']}</code>",
                parse_mode="HTML"
            )
        except Exception as e:
            print(f"[{datetime.now(istanbul_tz)}] Kullanıcıya onay mesajı hatası: {e}")

        try:
            bot.edit_message_text(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                text=base_text + f"\n\n🟢 <b>ONAYLANDI</b> ({onaylayan})",
                parse_mode="HTML",
                reply_markup=None
            )
        except Exception as e:
            print(f"[{datetime.now(istanbul_tz)}] Mesaj düzenleme hatası: {e}")

        bot.answer_callback_query(call.id, "Onaylandı.")
    else:
        talep["status"] = "rejected"
        try:
            bot.send_message(
                talep["user_id"],
                f"❌ <b>Deneme Bonusu Reddedildi</b>\n\nKullanıcı adı: <code>{talep['username']}</code>",
                parse_mode="HTML"
            )
        except Exception as e:
            print(f"[{datetime.now(istanbul_tz)}] Kullanıcıya ret mesajı hatası: {e}")

        try:
            bot.edit_message_text(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                text=base_text + f"\n\n🔴 <b>REDDEDİLDİ</b> ({onaylayan})",
                parse_mode="HTML",
                reply_markup=None
            )
        except Exception as e:
            print(f"[{datetime.now(istanbul_tz)}] Mesaj düzenleme hatası: {e}")

        bot.answer_callback_query(call.id, "Reddedildi.")

@bot.message_handler(func=lambda message: message.chat.type == "private" and message.text and not message.text.startswith("/"))
def handle_username(message):
    global talep_sayaci
    user_id = message.from_user.id

    if user_id not in bekleyen_kullanicilar:
        bekleyen_kullanicilar.add(user_id)
        bot.send_message(user_id, "🎁 Deneme bonusu için site kullanıcı adını yazıp gönder.")
        return

    bekleyen_kullanicilar.discard(user_id)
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
        f"🎁 <b>Deneme Bonusu Talebi (#{talep_id})</b>\n"
        f"• Kullanıcı Adı: <code>{site_username}</code>\n"
        f"• Telegram: {tg_handle}\n"
        f"• Saat: {datetime.now(istanbul_tz).strftime('%H:%M')}"
    )

    try:
        bot.send_message(
            ONAY_GRUP_ID,
            grup_msg,
            parse_mode="HTML",
            reply_markup=get_admin_keyboard(talep_id)
        )
    except Exception as e:
        talepler[talep_id]["status"] = "failed"
        print(f"[{datetime.now(istanbul_tz)}] Grup gönderim hatası: {e}")
        bot.send_message(user_id, "⚠️ Talep şu an iletilemedi, lütfen birazdan tekrar dene.")
        return

    bot.send_message(user_id, "⏳ Talebin alındı, onaylanınca buradan haber verilecek.")

if __name__ == "__main__":
    print("Bonus botu başlatıldı...")
    while True:
        try:
            bot.infinity_polling(timeout=25, long_polling_timeout=25, skip_pending=True)
        except Exception as e:
            print(f"[{datetime.now(istanbul_tz)}] Polling hatası: {e}")
            time.sleep(5)
