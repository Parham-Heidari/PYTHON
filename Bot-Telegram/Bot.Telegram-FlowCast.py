import telebot

from datetime import datetime, timedelta
from apscheduler.schedulers.background import BackgroundScheduler
from telebot import types


# ======================
# CONFIG
# ======================

BOT_TOKEN = "8945899103:AAEmyx_10gIS2HKbzdNa-BnVUn14BzH9yuI"

ADMINS = {6850909124, 5134654048}

TELEGRAM_CHANNELS = [
    "@botttttt1390",
    "@asis_man"
]

bot = telebot.TeleBot(BOT_TOKEN)


def is_admin(user_id):
    return user_id in ADMINS


delay_files = {}


# ======================
# MENU
# ======================

def main_menu():
    markup = types.InlineKeyboardMarkup()

    markup.add(
        types.InlineKeyboardButton(
            "📋 لیست کانال‌ها",
            callback_data="list"
        ),
        types.InlineKeyboardButton(
            "⏱ تاخیر ارسال",
            callback_data="delay"
        )
    )

    return markup


@bot.message_handler(commands=["start"])
def start(message):
    bot.send_message(
        message.chat.id,
        "سلام 👋",
        reply_markup=main_menu()
    )


# ======================
# TELEGRAM SEND
# ======================

def send_telegram(channel, msg, file_id, caption):

    try:

        if msg.content_type == "photo":
            bot.send_photo(channel, file_id, caption=caption)

        elif msg.content_type == "video":
            bot.send_video(channel, file_id, caption=caption)

        elif msg.content_type == "document":
            bot.send_document(channel, file_id, caption=caption)

        elif msg.content_type == "voice":
            bot.send_voice(channel, file_id)

        elif msg.content_type == "audio":
            bot.send_audio(channel, file_id, caption=caption)

        elif msg.content_type == "video_note":
            bot.send_video_note(channel, file_id)

        elif msg.content_type == "text":
            bot.send_message(channel, msg.text)

        return True

    except Exception as e:
        print(f"ERROR -> {channel}: {e}")
        return False


# ======================
# SEND ALL CHANNELS
# ======================

def send_all(file_id, caption, msg):

    success = True

    for channel in TELEGRAM_CHANNELS:

        result = send_telegram(
            channel,
            msg,
            file_id,
            caption
        )

        if not result:
            success = False

    return success


# ======================
# MESSAGE HANDLER
# ======================

@bot.message_handler(content_types=[
    "text",
    "photo",
    "video",
    "document",
    "voice",
    "audio",
    "video_note"
])
def handle_message(msg):

    if not msg.from_user or not is_admin(msg.from_user.id):
        return

    file_id = None
    caption = msg.caption or ""

    if msg.content_type == "photo":
        file_id = msg.photo[-1].file_id

    elif msg.content_type == "video":
        file_id = msg.video.file_id

    elif msg.content_type == "document":
        file_id = msg.document.file_id

    elif msg.content_type == "voice":
        file_id = msg.voice.file_id

    elif msg.content_type == "audio":
        file_id = msg.audio.file_id

    elif msg.content_type == "video_note":
        file_id = msg.video_note.file_id

    delay_files[msg.chat.id] = (
        file_id,
        caption,
        msg
    )

    ok = send_all(
        file_id,
        caption,
        msg
    )

    bot.reply_to(
        msg,
        "✅ ارسال شد" if ok else "❌ خطا در ارسال"
    )


# ======================
# CALLBACKS
# ======================

@bot.callback_query_handler(func=lambda c: True)
def callback_handler(call):

    if call.data == "list":

        text = "📋 لیست کانال‌ها\n\n"

        for channel in TELEGRAM_CHANNELS:
            text += f"{channel}\n"

        bot.send_message(
            call.message.chat.id,
            text
        )

    elif call.data == "delay":

        bot.send_message(
            call.message.chat.id,
            "مثال:\n/delay 60"
        )

    bot.answer_callback_query(call.id)


# ======================
# COMMANDS
# ======================

@bot.message_handler(
    func=lambda m: m.text and m.text.startswith("/")
)
def commands(msg):

    if not msg.from_user or not is_admin(msg.from_user.id):
        return

    parts = msg.text.split()

    if parts[0] == "/delay":

        try:

            seconds = int(parts[1])

            if msg.chat.id not in delay_files:
                bot.reply_to(
                    msg,
                    "اول یک فایل یا پیام ارسال کن"
                )
                return

            file_id, caption, original_msg = delay_files[msg.chat.id]

            scheduler.add_job(
                send_all,
                trigger="date",
                run_date=datetime.now() + timedelta(seconds=seconds),
                args=[
                    file_id,
                    caption,
                    original_msg
                ]
            )

            bot.reply_to(
                msg,
                f"⏱ ارسال با {seconds} ثانیه تأخیر ثبت شد"
            )

        except:
            bot.reply_to(
                msg,
                "مثال صحیح:\n/delay 60"
            )


# ======================
# START
# ======================

scheduler = BackgroundScheduler()
scheduler.start()

print("BOT RUNNING...")

bot.remove_webhook()
bot.infinity_polling(skip_pending=True)