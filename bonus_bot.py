import html
import json
import os
import time
from datetime import datetime
import pytz
import telebot
from telebot import types

BONUS_TOKEN = "9025516672:AAGMTbh4htOWWK4vKHh6_dr-yFAAMD0-fvw"
ONAY_GRUP_ID = -5535314905
ONAY_YETKILILERI = {9105577236, 8026436344, 8955500643, 8919943504, 8399617180, 9192911203}
MAX_RED_HAKKI = 1  # Reddedildikten sonra 1 kere daha (toplamda en fazla 2 deneme)
STATE_FILE = "bonus_state.json"

istanbul_tz = pytz.timezone("Europe/Istanbul")
bot = telebot.TeleBot(BONUS_TOKEN)

bekleyen_kullanicilar = set()
talepler = {}
talep_sayaci = 0

# user_id -> {"status": "pending" | "approved" | "rejected", "red_sayisi": int, "son_talep_id": int}
kullanici_durumlari = {}

# yetkili_id -> {"talep_id": int, "chat_id": int, "message_id": int}
red_nedeni_bekleyenler = {}

def save_state():
    payload = {
        "talep_sayaci": talep_sayaci,
        "talepler": {str(k): v for k, v in talepler.items()},
        "kullanici_durumlari": {str(k): v for k, v in kullanici_durumlari.items()},
    }
    tmp_path = f"{STATE_FILE}.tmp"
    try:
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, STATE_FILE)
    except Exception as e:
        print(f"[{datetime.now(istanbul_tz)}] State kayıt hatası: {e}", flush=True)

def load_state():
    global talep_sayaci, talepler, kullanici_durumlari
    if not os.path.exists(STATE_FILE):
        return
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            payload = json.load(f)
        talep_sayaci = int(payload.get("talep_sayaci", 0))
        talepler = {int(k): v for k, v in payload.get("talepler", {}).items()}
        kullanici_durumlari = {int(k): v for k, v in payload.get("kullanici_durumlari", {}).items()}
    except Exception as e:
        print(f"[{datetime.now(istanbul_tz)}] State okuma hatası: {e}", flush=True)

load_state()

def get_admin_keyboard(talep_id):
    kb = types.InlineKeyboardMarkup()
    kb.add(
        types.InlineKeyboardButton("✅ Onayla", callback_data=f"bonus_onay:{talep_id}"),
        types.InlineKeyboardButton("❌ Reddet", callback_data=f"bonus_red:{talep_id}")
    )
    return kb

def get_user_status(user_id):
    return kullanici_durumlari.setdefault(
        user_id, {"status": None, "red_sayisi": 0, "son_talep_id": None}
    )

@bot.message_handler(commands=["start", "bonus"])
def send_bonus_prompt(message):
    if message.chat.type != "private":
        return

    user_id = message.from_user.id
    durum = get_user_status(user_id)

    if durum["status"] == "pending":
        bot.send_message(
            message.chat.id,
            "⏳ Zaten bekleyen bir deneme bonusu talebiniz var. Sonuçlanmadan yeni talep açamazsınız."
        )
        return

    if durum["status"] == "approved":
        bot.send_message(
            message.chat.id,
            "✅ Deneme bonusunuz zaten onaylandı. Tekrar talep oluşturamazsınız."
        )
        return

    if durum["status"] == "rejected" and durum["red_sayisi"] > MAX_RED_HAKKI:
        bot.send_message(
            message.chat.id,
            "❌ Son talep hakkını da kullandınız, yeni deneme bonusu talebi açamazsınız."
        )
        return

    bekleyen_kullanicilar.add(user_id)
    ek_not = "\n<i>Not: Daha önce reddedilen talebin için son hakkını kullanıyorsunuz.</i>" if durum["red_sayisi"] == MAX_RED_HAKKI else ""
    bot.send_message(
        message.chat.id,
        f"🎁 <b>Deneme Bonusu Talebi</b>\n\nLütfen siteye kayıtlı <b>kullanıcı adını</b> yazıp gönderin.{ek_not}",
        parse_mode="HTML"
    )

@bot.message_handler(commands=["iptal"])
def cancel_reject_reason(message):
    admin_id = message.from_user.id
    if admin_id in red_nedeni_bekleyenler:
        bekleyen = red_nedeni_bekleyenler.pop(admin_id)
        talep = talepler.get(bekleyen["talep_id"])
        if talep and talep["status"] == "red_nedeni_bekleniyor":
            talep["status"] = "pending"
            save_state()
        bot.reply_to(message, "↩️ Red nedeni girişi iptal edildi, talep tekrar beklemeye alındı.")

@bot.callback_query_handler(func=lambda call: call.data.startswith(("bonus_onay:", "bonus_red:")))
def handle_callback(call):
    admin_id = call.from_user.id
    action, talep_id_str = call.data.split(":", 1)
    talep_id = int(talep_id_str)
    talep = talepler.get(talep_id)

    print(
        f"[{datetime.now(istanbul_tz)}] [CB] from={admin_id} auth={admin_id in ONAY_YETKILILERI} "
        f"data={call.data} in_store={talep_id in talepler} status={talep.get('status') if talep else None}",
        flush=True
    )

    if admin_id not in ONAY_YETKILILERI:
        bot.answer_callback_query(call.id, "Bu işlem için yetkin yok.", show_alert=True)
        return

    if not talep or talep["status"] != "pending":
        bot.answer_callback_query(
            call.id,
            f"Bu talep aktif değil (ID:{admin_id} | Kayıt:{talep_id in talepler}).",
            show_alert=True
        )
        return

    onaylayan = f"@{call.from_user.username}" if call.from_user.username else str(admin_id)
    base_text = call.message.html_text if call.message.html_text else html.escape(call.message.text or "")

    if action == "bonus_onay":
        talep["status"] = "approved"
        durum = get_user_status(talep["user_id"])
        durum["status"] = "approved"
        save_state()

        try:
            bot.send_message(
                talep["user_id"],
                f"✅ <b>Deneme Bonusu Onaylandı!</b>\n\nKullanıcı adı: <code>{html.escape(talep['username'])}</code>",
                parse_mode="HTML"
            )
        except Exception as e:
            print(f"[{datetime.now(istanbul_tz)}] Kullanıcıya onay mesajı hatası: {e}", flush=True)

        try:
            bot.edit_message_text(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                text=base_text + f"\n\n🟢 <b>ONAYLANDI</b> ({html.escape(onaylayan)})",
                parse_mode="HTML",
                reply_markup=None
            )
        except Exception as e:
            print(f"[{datetime.now(istanbul_tz)}] Mesaj düzenleme hatası: {e}", flush=True)

        bot.answer_callback_query(call.id, "Onaylandı.")
    else:
        talep["status"] = "red_nedeni_bekleniyor"
        talep["red_eden_id"] = admin_id
        save_state()

        red_nedeni_bekleyenler[admin_id] = {
            "talep_id": talep_id,
            "chat_id": call.message.chat.id,
            "message_id": call.message.message_id,
            "base_text": base_text,
            "onaylayan": onaylayan
        }

        try:
            bot.edit_message_reply_markup(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                reply_markup=None
            )
        except Exception as e:
            print(f"[{datetime.now(istanbul_tz)}] Buton kaldırma hatası: {e}", flush=True)

        bot.send_message(
            call.message.chat.id,
            f"✍️ {html.escape(onaylayan)}, <b>#{talep_id}</b> nolu talep için <b>red nedenini</b> yaz (iptal için /iptal).",
            parse_mode="HTML"
        )
        bot.answer_callback_query(call.id, "Red nedenini yaz.")

@bot.message_handler(func=lambda message: message.from_user.id in red_nedeni_bekleyenler and message.text and not message.text.startswith("/"))
def handle_reject_reason(message):
    admin_id = message.from_user.id
    bekleyen = red_nedeni_bekleyenler.get(admin_id)
    if not bekleyen:
        return

    # Yetkili onay grubundan ya da özelden yazabilir; grup dışındaysa ve başka gruba yazıyorsa atla
    if message.chat.type != "private" and message.chat.id != bekleyen["chat_id"]:
        return

    red_nedeni = message.text.strip()
    if not red_nedeni:
        bot.reply_to(message, "⚠️ Lütfen geçerli bir red nedeni yaz.")
        return

    red_nedeni_bekleyenler.pop(admin_id, None)
    talep = talepler.get(bekleyen["talep_id"])
    if not talep:
        return

    talep["status"] = "rejected"
    talep["red_nedeni"] = red_nedeni

    durum = get_user_status(talep["user_id"])
    durum["status"] = "rejected"
    durum["red_sayisi"] += 1
    save_state()

    kalan_hak = max(0, (MAX_RED_HAKKI + 1) - durum["red_sayisi"])
    hak_metni = (
        "\n\n🔁 <b>1 kez daha talep oluşturma hakkınız var.</b> /bonus yazarak tekrar deneyebilirsiniz."
        if kalan_hak > 0
        else "\n\n⛔ Tekrar talep hakkın kalmadı."
    )

    try:
        bot.send_message(
            talep["user_id"],
            f"❌ <b>Deneme Bonusu Reddedildi</b>\n\n"
            f"Kullanıcı adı: <code>{html.escape(talep['username'])}</code>\n"
            f"Red Nedeni: <b>{html.escape(red_nedeni)}</b>{hak_metni}",
            parse_mode="HTML"
        )
    except Exception as e:
        print(f"[{datetime.now(istanbul_tz)}] Kullanıcıya ret mesajı hatası: {e}", flush=True)

    try:
        bot.edit_message_text(
            chat_id=bekleyen["chat_id"],
            message_id=bekleyen["message_id"],
            text=(
                bekleyen["base_text"]
                + f"\n\n🔴 <b>REDDEDİLDİ</b> ({html.escape(bekleyen['onaylayan'])})\n"
                + f"• Sebep: <i>{html.escape(red_nedeni)}</i>"
            ),
            parse_mode="HTML",
            reply_markup=None
        )
    except Exception as e:
        print(f"[{datetime.now(istanbul_tz)}] Grup mesajı güncelleme hatası: {e}", flush=True)

    bot.reply_to(message, f"✅ #{bekleyen['talep_id']} nolu talep reddedildi ve sebep üyeye iletildi.")

@bot.message_handler(func=lambda message: message.chat.type == "private" and message.text and not message.text.startswith("/"))
def handle_username(message):
    global talep_sayaci
    user_id = message.from_user.id
    durum = get_user_status(user_id)

    if durum["status"] == "pending":
        bot.send_message(user_id, "⏳ Zaten bekleyen bir talebiniz var, sonuçlanmasını bekleyin.")
        return

    if durum["status"] == "approved":
        bot.send_message(user_id, "✅ Deneme bonusunuz zaten onaylandı, tekrar talep açamazsınız.")
        return

    if durum["status"] == "rejected" and durum["red_sayisi"] > MAX_RED_HAKKI:
        bot.send_message(user_id, "❌ Tekrar talep hakkınız kalmadı, yeni talep açamazsınız.")
        return

    if user_id not in bekleyen_kullanicilar:
        bekleyen_kullanicilar.add(user_id)
        bot.send_message(user_id, "🎁 Deneme bonusunuz için site kullanıcı adınızı yazıp gönderin.")
        return

    bekleyen_kullanicilar.discard(user_id)
    talep_sayaci += 1
    talep_id = talep_sayaci
    site_username = message.text.strip()
    tg_handle = f"@{message.from_user.username}" if message.from_user.username else f"ID:{user_id}"
    deneme_no = durum["red_sayisi"] + 1

    talepler[talep_id] = {
        "user_id": user_id,
        "username": site_username,
        "tg_user": tg_handle,
        "deneme_no": deneme_no,
        "status": "pending"
    }
    durum["status"] = "pending"
    durum["son_talep_id"] = talep_id
    save_state()

    grup_msg = (
        f"🎁 <b>Deneme Bonusu Talebi (#{talep_id})</b>\n"
        f"• Kullanıcı Adı: <code>{html.escape(site_username)}</code>\n"
        f"• Telegram: {html.escape(tg_handle)}\n"
        f"• Deneme: {deneme_no}. hak\n"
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
        durum["status"] = "rejected" if durum["red_sayisi"] > 0 else None
        save_state()
        print(f"[{datetime.now(istanbul_tz)}] Grup gönderim hatası: {e}", flush=True)
        bot.send_message(user_id, "⚠️ Talep şu an iletilemedi, lütfen birazdan tekrar deneyin.")
        return

    bot.send_message(user_id, "⏳ Talebiniz alındı, onaylanınca buradan mesaj alacaksınız.")

if __name__ == "__main__":
    print("Bonus botu başlatıldı...", flush=True)
    while True:
        try:
            bot.infinity_polling(timeout=25, long_polling_timeout=25, skip_pending=True)
        except Exception as e:
            print(f"[{datetime.now(istanbul_tz)}] Polling hatası: {e}", flush=True)
            time.sleep(5)
