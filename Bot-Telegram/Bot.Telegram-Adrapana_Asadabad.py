import telebot
from telebot import types
import sqlite3
import re
import time
from datetime import datetime
import random
import string


# ========================================
# تنظیمات اولیه
# ========================================

TOKEN = "8961922939:AAEVS17CVUl8_AUa37FAMJMFOTObLMBrmvE"

ADMIN_IDS = [
    5134654048,
]

ADMIN_ID = ADMIN_IDS[0]  

bot = telebot.TeleBot(TOKEN, parse_mode="HTML")


# ========================================
# دیتابیس
# ========================================

conn = sqlite3.connect("bot.db", check_same_thread=False)
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS links (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    url TEXT
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS posts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    text TEXT,
    likes INTEGER DEFAULT 0,
    dislikes INTEGER DEFAULT 0
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS user_reactions (
    user_id INTEGER,
    post_id INTEGER,
    reaction TEXT,
    PRIMARY KEY (user_id, post_id)
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    first_name TEXT,
    username TEXT
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS stats (
    key TEXT PRIMARY KEY,
    value INTEGER
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS ad_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    first_name TEXT,
    username TEXT,
    phone TEXT,
    platforms TEXT,
    banner_file_id TEXT,
    banner_text TEXT,
    status TEXT DEFAULT 'pending',
    payment_status TEXT DEFAULT 'pending',
    admin_approved INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

cur.execute("INSERT OR IGNORE INTO stats (key, value) VALUES ('start_count', 0)")
conn.commit()


# ========================================
# لینک‌های پیش‌فرض
# ========================================

PRELOAD_LINKS = [
    ("📸 آدراپانا (84K)", "https://instagram.com/adrapana.asadabad"),
    ("📸 اخبار اسدآباد (37K)", "https://instagram.com/asadabad28_ir"),
    ("🔵 تلگرام (10K)", "https://t.me/Adrapana_asadabad"),
    ("🟣 ایتا (8K)", "https://eitaa.com/Adrapana_Asadabad"),
    ("🟠 روبیکا (38K)", "https://rubika.ir/Adrapana_asadabad"),
    ("🟢 بله (1700)", "https://ble.ir/Adrapana_Asadabad"),
    ("💼 کاریابی", "https://rubika.ir/Sanoghche"),
    ("📱 روبینو", "https://rubika.ir/page/adrapana_asadabad1"),
    ("🏙️ همدان18", "https://www.instagram.com/hamedan18.ir"),
    ("🏙️ پالیز اسدآباد", "https://www.instagram.com/paliz.asadabad"),
    ("🏙️ آجین اسدآباد", "https://www.instagram.com/ajin.asadabad"),
]

try:
    cur.execute("SELECT COUNT(*) FROM links")
    if cur.fetchone()[0] == 0:
        cur.executemany("INSERT INTO links (name, url) VALUES (?, ?)", PRELOAD_LINKS)
        conn.commit()
except Exception as e:
    print(f"❌ خطا در لود لینک‌ها: {e}")


# ========================================
# پاکسازی لینک‌های خراب
# ========================================

cur.execute("""
DELETE FROM links
WHERE url IS NULL
   OR url = ''
   OR url NOT LIKE 'http%'
   OR length(url) < 10
   OR url GLOB '*[آ-ی]*'
""")
conn.commit()

print("✅ لینک‌های خراب پاکسازی شدند")


# ========================================
# منوی دستورات
# ========================================

bot.set_my_commands([
    types.BotCommand("start", "شروع"),
    types.BotCommand("help", "راهنما"),
    types.BotCommand("admin", "پنل مدیریت"),
    types.BotCommand("advertisement", "ثبت درخواست تبلیغ")
])


# ========================================
# وضعیت‌های کاربر
# ========================================

user_states = {}
temp_data = {}

# قیمت‌ها
PRICES = {
    "روبیکا": 100000,
    "ایتا": 80000,
    "تلگرام": 120000
}


# ========================================
# توابع کمکی
# ========================================

def is_admin(user_id):
    """بررسی اینکه کاربر ادمین است یا نه"""
    return user_id in ADMIN_IDS


def generate_code():
    """تولید کد تصادفی"""
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))


def build_menu():
    """ساخت منوی لینک‌ها"""
    keyboard = types.InlineKeyboardMarkup(row_width=1)

    try:
        cur.execute("SELECT name, url FROM links")
        for name, url in cur.fetchall():
            if not url or not isinstance(url, str):
                continue

            url = url.strip()
            if len(url) < 10 or re.search(r'[آ-ی]', url):
                continue

            if not url.startswith("http"):
                url = "https://" + url

            keyboard.add(types.InlineKeyboardButton(name, url=url))

    except Exception as e:
        print(f"❌ خطا در ساخت منو: {e}")

    return keyboard


def broadcast_to_all(admin_message):
    """ارسال همگانی پیام به همه کاربران"""
    cur.execute("SELECT user_id FROM users")
    users = cur.fetchall()

    sent_count = 0
    failed_count = 0

    for user in users:
        user_id = user[0]
        try:
            bot.copy_message(
                chat_id=user_id,
                from_chat_id=admin_message.chat.id,
                message_id=admin_message.message_id
            )
            sent_count += 1
            time.sleep(0.05)
        except Exception as e:
            failed_count += 1
            print(f"❌ ارسال به {user_id} ناموفق: {e}")

    return sent_count, failed_count


def send_post_to_all(post_text):
    """ارسال پست به همه کاربران"""
    cur.execute("SELECT user_id FROM users")
    users = cur.fetchall()

    cur.execute("INSERT INTO posts (text, likes, dislikes) VALUES (?, 0, 0)", (post_text,))
    conn.commit()
    post_id = cur.lastrowid

    sent_count = 0
    failed_count = 0

    for user in users:
        user_id = user[0]
        try:
            bot.send_message(
                chat_id=user_id,
                text=f"📰 {post_text}",
                reply_markup=reaction_keyboard(post_id, user_id)
            )
            sent_count += 1
            time.sleep(0.05)
        except Exception as e:
            failed_count += 1
            print(f"❌ ارسال پست به {user_id} ناموفق: {e}")

    return sent_count, failed_count, post_id


def admin_panel_keyboard():
    """ساخت کیبورد پنل ادمین"""
    keyboard = types.InlineKeyboardMarkup()
    keyboard.add(
        types.InlineKeyboardButton("➕ افزودن لینک", callback_data="add_link"),
        types.InlineKeyboardButton("❌ حذف لینک", callback_data="del_link")
    )
    keyboard.add(
        types.InlineKeyboardButton("📰 ارسال پست", callback_data="post"),
        types.InlineKeyboardButton("📊 آمار", callback_data="stats")
    )
    keyboard.add(
        types.InlineKeyboardButton("📢 ارسال همگانی", callback_data="broadcast")
    )
    keyboard.add(
        types.InlineKeyboardButton("📋 درخواست‌های تبلیغات", callback_data="view_ads")
    )
    return keyboard


def reaction_keyboard(post_id, user_id=None):
    """ساخت کیبورد واکنش برای پست (فقط لایک و دیس‌لایک)"""
    keyboard = types.InlineKeyboardMarkup(row_width=2)

    cur.execute("SELECT likes, dislikes FROM posts WHERE id = ?", (post_id,))
    result = cur.fetchone()
    likes = result[0] if result else 0
    dislikes = result[1] if result else 0

    user_reaction = None
    if user_id:
        cur.execute(
            "SELECT reaction FROM user_reactions WHERE user_id = ? AND post_id = ?",
            (user_id, post_id)
        )
        result = cur.fetchone()
        if result:
            user_reaction = result[0]

    like_btn = "✅ 👍" if user_reaction == "like" else f"👍 {likes}"
    dislike_btn = "✅ 👎" if user_reaction == "dislike" else f"👎 {dislikes}"

    keyboard.add(
        types.InlineKeyboardButton(like_btn, callback_data=f"like_{post_id}"),
        types.InlineKeyboardButton(dislike_btn, callback_data=f"dislike_{post_id}")
    )

    return keyboard


def posts_list_keyboard():
    """ساخت کیبورد لیست پست‌ها برای مشاهده آمار"""
    keyboard = types.InlineKeyboardMarkup(row_width=2)

    cur.execute("SELECT id, text FROM posts ORDER BY id DESC")
    posts = cur.fetchall()

    if not posts:
        keyboard.add(types.InlineKeyboardButton("❌ هیچ پستی وجود ندارد", callback_data="no_posts"))
    else:
        for post_id, text in posts[:10]:
            short_text = text[:20] + "..." if len(text) > 20 else text
            keyboard.add(
                types.InlineKeyboardButton(
                    f"📌 پست {post_id}: {short_text}",
                    callback_data=f"view_post_{post_id}"
                )
            )

    keyboard.add(types.InlineKeyboardButton("🔙 برگشت به پنل", callback_data="back_to_admin"))
    return keyboard


def platforms_keyboard(selected=None):
    """ساخت کیبورد انتخاب پیام‌رسان‌ها"""
    keyboard = types.InlineKeyboardMarkup(row_width=2)

    platforms = ["روبیکا", "ایتا", "تلگرام"]
    prices = {"روبیکا": "250,۰۰۰", "ایتا": "150,۰۰۰", "تلگرام": "150,۰۰۰"}

    for platform in platforms:
        price = prices.get(platform, "۰")
        if selected and platform in selected:
            keyboard.add(
                types.InlineKeyboardButton(f"✅ {platform} ({price} تومان)", callback_data=f"platform_{platform}"))
        else:
            keyboard.add(
                types.InlineKeyboardButton(f"⬜ {platform} ({price} تومان)", callback_data=f"platform_{platform}"))

    keyboard.add(types.InlineKeyboardButton("✅ تایید و ادامه", callback_data="platform_confirm"))
    keyboard.add(types.InlineKeyboardButton("❌ انصراف", callback_data="ad_cancel"))

    return keyboard


def get_total_price(platforms):
    """محاسبه مجموع قیمت"""
    total = 0
    for p in platforms:
        total += PRICES.get(p, 0)
    return total


def format_price(price):
    """فرمت قیمت با کاما"""
    return f"{price:,}".replace(",", "٬")


# ========================================
# هندلرهای دستورات
# ========================================

@bot.message_handler(commands=['start'])
def start_command(message):
    """دستور استارت"""
    try:
        cur.execute("""
        INSERT OR IGNORE INTO users (user_id, first_name, username)
        VALUES (?, ?, ?)
        """, (message.chat.id, message.from_user.first_name, message.from_user.username))

        cur.execute("UPDATE stats SET value = value + 1 WHERE key = 'start_count'")
        conn.commit()

        bot.send_message(
            message.chat.id,
            "📰 بزرگترین پایگاه خبری آدراپانا در اسدآباد 👌\n برای عضویت در کانال های آدراپانا بروی لینک های زیر کلیک کنید: 👇 \n\n- برای ثبت درخاست تبلیغ از دستور /advertisement استفاده کنید.",
            reply_markup=build_menu()
        )
    except Exception as e:
        print(f"❌ خطا در start: {e}")
        bot.send_message(message.chat.id, "❌ خطا در ارتباط با سرور، لطفاً مجدداً تلاش کنید.")


@bot.message_handler(commands=['help'])
def help_command(message):
    """دستور راهنما"""
    bot.send_message(
        message.chat.id,
        "📌 راهنمای ربات:\n\n"
        "/start - نمایش منوی اصلی\n"
        "/help - نمایش این پیام\n"
        "/admin - ورود به پنل مدیریت\n"
        "/advertisement - ثبت درخواست تبلیغ"
    )


@bot.message_handler(commands=['admin'])
def admin_command(message):
    """دستور ورود به پنل ادمین"""
    if not is_admin(message.chat.id):
        return bot.send_message(message.chat.id, "⛔ شما دسترسی به این بخش ندارید!")

    bot.send_message(
        message.chat.id,
        "👨‍💻 پنل مدیریت:",
        reply_markup=admin_panel_keyboard()
    )


@bot.message_handler(commands=['advertisement'])
def advertisement_command(message):
    """دستور ثبت درخواست تبلیغ با سیستم جدید"""
    user_id = message.chat.id

    # ثبت کاربر
    try:
        cur.execute("""
        INSERT OR IGNORE INTO users (user_id, first_name, username)
        VALUES (?, ?, ?)
        """, (user_id, message.from_user.first_name, message.from_user.username))
        conn.commit()
    except Exception as e:
        print(f"❌ خطا در ثبت کاربر: {e}")

    # پاک کردن اطلاعات قبلی
    if user_id in temp_data:
        del temp_data[user_id]
    user_states[user_id] = None

    # شروع فرآیند - انتخاب پیام‌رسان
    user_states[user_id] = "ad_select_platform"
    temp_data[user_id] = {"platforms": []}

    bot.send_message(
        user_id,
        "📢 ثبت درخواست تبلیغ در پایگاه خبری آدراپانا\n\n"
        "سلام! خوشحالیم که می‌خواهید از خدمات تبلیغاتی آدراپانا استفاده کنید.\n\n"
        "🔹 مرحله ۱: انتخاب پیام‌رسان‌ها\n"
        "لطفاً پیام‌رسان‌هایی که می‌خواهید تبلیغ شما در آنها منتشر شود را انتخاب کنید:\n\n"
        "💰 قیمت هر پلتفرم:\n"
        "• روبیکا: ۱۰۰,۰۰۰ تومان\n"
        "• ایتا: ۸۰,۰۰۰ تومان\n"
        "• تلگرام: ۱۲۰,۰۰۰ تومان\n\n"
        "⚠️ می‌توانید چندین گزینه را انتخاب کنید.",
        reply_markup=platforms_keyboard()
    )


# ========================================
# هندلرهای دکمه‌ها (Callback)
# ========================================

@bot.callback_query_handler(func=lambda call: True)
def handle_callbacks(call):
    """مدیریت کلیک روی دکمه‌ها"""
    try:
        chat_id = call.message.chat.id
        user_id = call.from_user.id
        data = call.data

        # ===== مدیریت انتخاب پیام‌رسان =====
        if data.startswith("platform_"):
            platform = data.replace("platform_", "")

            if platform == "confirm":
                # تایید انتخاب
                platforms = temp_data.get(chat_id, {}).get("platforms", [])
                if not platforms:
                    bot.answer_callback_query(call.id, "⚠️ لطفاً حداقل یک پیام‌رسان را انتخاب کنید!")
                    return

                user_states[chat_id] = "ad_banner"

                total = get_total_price(platforms)
                platforms_text = "، ".join(platforms)

                # بررسی اینکه پیام حاوی عکس هست یا نه
                if call.message.photo:
                    bot.edit_message_caption(
                        caption=f"✅ انتخاب شما ثبت شد.\n\n"
                                f"📱 پیام‌رسان‌های انتخاب شده:\n{platforms_text}\n\n"
                                f"💰 مجموع هزینه: {format_price(total)} تومان\n\n"
                                f"🔹 مرحله ۲: ارسال بنر\n"
                                f"لطفاً بنر تبلیغاتی خود را ارسال کنید.\n"
                                f"(می‌توانید عکس یا تصویر ارسال کنید)\n\n"
                                f"📌 همچنین می‌توانید متن زیر بنر را نیز ارسال کنید.",
                        chat_id=chat_id,
                        message_id=call.message.message_id
                    )
                else:
                    bot.edit_message_text(
                        f"✅ انتخاب شما ثبت شد.\n\n"
                        f"📱 پیام‌رسان‌های انتخاب شده:\n{platforms_text}\n\n"
                        f"💰 مجموع هزینه: {format_price(total)} تومان\n\n"
                        f"🔹 مرحله ۲: ارسال بنر\n"
                        f"لطفاً بنر تبلیغاتی خود را ارسال کنید.\n"
                        f"(می‌توانید عکس یا تصویر ارسال کنید)\n\n"
                        f"📌 همچنین می‌توانید متن زیر بنر را نیز ارسال کنید.",
                        chat_id=chat_id,
                        message_id=call.message.message_id
                    )
                bot.answer_callback_query(call.id)
                return

            # انتخاب/لغو انتخاب یک پلتفرم
            platforms = temp_data.get(chat_id, {}).get("platforms", [])
            if platform in platforms:
                platforms.remove(platform)
            else:
                platforms.append(platform)

            temp_data[chat_id]["platforms"] = platforms

            # به‌روزرسانی کیبورد - بررسی نوع پیام
            if call.message.photo:
                caption_text = call.message.caption if call.message.caption else "📢 ثبت درخواست تبلیغ در پایگاه خبری آدراپانا\n\nلطفاً پیام‌رسان‌های مورد نظر را انتخاب کنید:"
                bot.edit_message_caption(
                    caption=caption_text,
                    chat_id=chat_id,
                    message_id=call.message.message_id,
                    reply_markup=platforms_keyboard(platforms)
                )
            else:
                bot.edit_message_text(
                    call.message.text,
                    chat_id=chat_id,
                    message_id=call.message.message_id,
                    reply_markup=platforms_keyboard(platforms)
                )

            bot.answer_callback_query(call.id)
            return

        # ===== انصراف =====
        elif data == "ad_cancel":
            user_states[chat_id] = None
            if chat_id in temp_data:
                del temp_data[chat_id]

            if call.message.photo:
                bot.edit_message_caption(
                    caption="❌ ثبت درخواست تبلیغ لغو شد.\n\nدر صورت تمایل می‌توانید مجدداً از دستور /advertisement استفاده کنید.",
                    chat_id=chat_id,
                    message_id=call.message.message_id
                )
            else:
                bot.edit_message_text(
                    "❌ ثبت درخواست تبلیغ لغو شد.\n\nدر صورت تمایل می‌توانید مجدداً از دستور /advertisement استفاده کنید.",
                    chat_id=chat_id,
                    message_id=call.message.message_id
                )
            bot.answer_callback_query(call.id)
            return

        # ===== مشاهده درخواست‌های تبلیغات =====
        if data == "view_ads":
            if not is_admin(user_id):
                bot.answer_callback_query(call.id, "⛔ شما دسترسی ندارید!")
                return

            cur.execute("""
                SELECT id, user_id, first_name, username, phone, platforms, 
                       banner_text, status, payment_status, created_at 
                FROM ad_requests 
                WHERE status IN ('pending', 'approved', 'payment_pending')
                ORDER BY created_at DESC
            """)
            ads = cur.fetchall()

            if not ads:
                bot.send_message(chat_id, "📋 هیچ درخواست تبلیغی وجود ندارد.")
                return

            for ad in ads:
                ad_id, ad_user_id, first_name, username, phone, platforms, banner_text, status, payment_status, created_at = ad

                # دریافت عکس بنر
                cur.execute("SELECT banner_file_id FROM ad_requests WHERE id = ?", (ad_id,))
                banner_result = cur.fetchone()
                banner_file_id = banner_result[0] if banner_result else None

                text = f"📋 درخواست تبلیغ #{ad_id}\n\n"
                text += f"👤 کاربر: {first_name}\n"
                if username:
                    text += f"🆔 @{username}\n"
                text += f"🆔 آیدی: `{ad_user_id}`\n"
                text += f"📱 تلفن: {phone}\n"
                text += f"📅 تاریخ: {created_at}\n\n"
                text += f"📱 پیام‌رسان‌ها:\n{platforms}\n\n"
                text += f"📝 متن بنر:\n{banner_text}\n\n"
                text += f"💰 مجموع هزینه: {format_price(get_total_price(platforms.split('، ')))} تومان\n"
                text += f"📌 وضعیت: {status}\n"
                text += f"💳 وضعیت پرداخت: {payment_status}"

                keyboard = types.InlineKeyboardMarkup()

                if status == "pending":
                    keyboard.add(
                        types.InlineKeyboardButton("✅ تایید درخواست", callback_data=f"ad_approve_{ad_id}"),
                        types.InlineKeyboardButton("❌ رد درخواست", callback_data=f"ad_reject_{ad_id}")
                    )
                elif status == "approved" and payment_status == "waiting_for_payment":
                    keyboard.add(
                        types.InlineKeyboardButton("✅ تایید واریز", callback_data=f"payment_confirm_{ad_id}"),
                        types.InlineKeyboardButton("❌ رد واریز", callback_data=f"payment_reject_{ad_id}")
                    )

                if banner_file_id:
                    bot.send_photo(
                        chat_id,
                        photo=banner_file_id,
                        caption=text,
                        reply_markup=keyboard
                    )
                else:
                    bot.send_message(chat_id, text, reply_markup=keyboard)

            return

        # ===== تایید درخواست تبلیغ (ادمین) =====
        elif data.startswith("ad_approve_"):
            if not is_admin(user_id):
                bot.answer_callback_query(call.id, "⛔ شما دسترسی ندارید!")
                return

            ad_id = int(data.split("_")[2])

            # بروزرسانی وضعیت
            cur.execute("""
                UPDATE ad_requests 
                SET status = 'approved', admin_approved = 1, payment_status = 'waiting_for_payment'
                WHERE id = ?
            """, (ad_id,))
            conn.commit()

            # دریافت اطلاعات برای ارسال به کاربر
            cur.execute("""
                SELECT user_id, first_name, platforms 
                FROM ad_requests 
                WHERE id = ?
            """, (ad_id,))
            result = cur.fetchone()

            if result:
                user_id_creator, first_name, platforms = result
                total = get_total_price(platforms.split("، "))

                # شماره حساب (مثال)
                account_number = "IR123456789012345678901234"

                try:
                    bot.send_message(
                        user_id_creator,
                        f"✅ تبریک! درخواست تبلیغ شما تایید شد\n\n"
                        f"📍 مرحله بعد: واریز وجه\n\n"
                        f"💰 مبلغ قابل پرداخت: {format_price(total)} تومان\n"
                        f"🏦 شماره حساب برای واریز:\n`{account_number}`\n\n"
                        f"📌 پس از واریز، لطفاً فیش واریزی را برای ما ارسال کنید.\n"
                        f"⏳ پس از تایید فیش، تبلیغ شما منتشر خواهد شد.\n\n"
                        f"🙏 از اعتماد شما سپاسگزاریم!"
                    )
                    # تغییر وضعیت کاربر برای دریافت فیش
                    user_states[user_id_creator] = "payment_receipt"
                except Exception as e:
                    print(f"❌ خطا در ارسال پیام تایید به کاربر: {e}")

            bot.edit_message_text(
                f"✅ درخواست #{ad_id} تایید شد. پیام واریز به کاربر ارسال شد.",
                chat_id=chat_id,
                message_id=call.message.message_id
            )
            bot.answer_callback_query(call.id, "✅ تایید شد!")
            return

        # ===== رد درخواست تبلیغ =====
        elif data.startswith("ad_reject_"):
            if not is_admin(user_id):
                bot.answer_callback_query(call.id, "⛔ شما دسترسی ندارید!")
                return

            ad_id = int(data.split("_")[2])

            cur.execute("""
                UPDATE ad_requests 
                SET status = 'rejected' 
                WHERE id = ?
            """, (ad_id,))
            conn.commit()

            cur.execute("""
                SELECT user_id, first_name 
                FROM ad_requests 
                WHERE id = ?
            """, (ad_id,))
            result = cur.fetchone()

            if result:
                user_id_creator, first_name = result
                try:
                    bot.send_message(
                        user_id_creator,
                        f"❌ متاسفانه درخواست تبلیغ شما رد شد\n\n"
                        f"🙏 از اعتماد شما سپاسگزاریم.\n"
                        f"📌 در صورت تمایل می‌توانید مجدداً با اطلاعات کامل‌تر درخواست دهید."
                    )
                except Exception as e:
                    print(f"❌ خطا در ارسال پیام رد به کاربر: {e}")

            bot.edit_message_text(
                f"❌ درخواست #{ad_id} رد شد.",
                chat_id=chat_id,
                message_id=call.message.message_id
            )
            bot.answer_callback_query(call.id, "❌ رد شد!")
            return

        # ===== تایید فیش واریزی =====
        elif data.startswith("payment_confirm_"):
            if not is_admin(user_id):
                bot.answer_callback_query(call.id, "⛔ شما دسترسی ندارید!")
                return

            ad_id = int(data.split("_")[2])

            cur.execute("""
                UPDATE ad_requests 
                SET payment_status = 'paid', status = 'completed'
                WHERE id = ?
            """, (ad_id,))
            conn.commit()

            cur.execute("""
                SELECT user_id, first_name 
                FROM ad_requests 
                WHERE id = ?
            """, (ad_id,))
            result = cur.fetchone()

            if result:
                user_id_creator, first_name = result
                try:
                    bot.send_message(
                        user_id_creator,
                        f"✅ پرداخت شما تایید شد!\n\n"
                        f"🎉 با تشکر از اعتماد شما.\n"
                        f"📢 تبلیغ شما به زودی در پیام‌رسان‌های انتخاب شده منتشر خواهد شد.\n"
                        f"🙏 از همراهی شما سپاسگزاریم."
                    )
                    user_states[user_id_creator] = None
                except Exception as e:
                    print(f"❌ خطا در ارسال پیام تایید پرداخت به کاربر: {e}")

            bot.edit_message_text(
                f"✅ پرداخت #{ad_id} تایید شد.",
                chat_id=chat_id,
                message_id=call.message.message_id
            )
            bot.answer_callback_query(call.id, "✅ تایید شد!")
            return

        # ===== رد فیش واریزی (با امکان ارسال مجدد) =====
        elif data.startswith("payment_reject_"):
            if not is_admin(user_id):
                bot.answer_callback_query(call.id, "⛔ شما دسترسی ندارید!")
                return

            ad_id = int(data.split("_")[2])

            cur.execute("""
                UPDATE ad_requests 
                SET payment_status = 'rejected'
                WHERE id = ?
            """, (ad_id,))
            conn.commit()

            cur.execute("""
                SELECT user_id, first_name 
                FROM ad_requests 
                WHERE id = ?
            """, (ad_id,))
            result = cur.fetchone()

            if result:
                user_id_creator, first_name = result
                try:
                    bot.send_message(
                        user_id_creator,
                        f"❌ فیش واریزی شما تایید نشد\n\n"
                        f"📌 لطفاً مجدداً فیش واریزی را ارسال کنید.\n"
                        f"🔹 اطمینان حاصل کنید که مبلغ دقیق واریز شده باشد.\n"
                        f"🔹 تصویر فیش باید واضح و خوانا باشد.\n\n"
                        f"📤 لطفاً فیش جدید را به صورت عکس ارسال کنید."
                    )
                    # برگردوندن وضعیت برای دریافت مجدد فیش
                    user_states[user_id_creator] = "payment_receipt"

                    # همچنین payment_status رو به 'waiting_for_payment' برمی‌گردونیم
                    cur.execute("""
                        UPDATE ad_requests 
                        SET payment_status = 'waiting_for_payment'
                        WHERE id = ?
                    """, (ad_id,))
                    conn.commit()

                except Exception as e:
                    print(f"❌ خطا در ارسال پیام رد پرداخت به کاربر: {e}")

            bot.edit_message_text(
                f"❌ پرداخت #{ad_id} رد شد. کاربر می‌تواند مجدداً فیش ارسال کند.",
                chat_id=chat_id,
                message_id=call.message.message_id
            )
            bot.answer_callback_query(call.id, "❌ رد شد!")
            return

        # ===== آمار =====
        if data == "stats":
            if not is_admin(user_id):
                bot.answer_callback_query(call.id, "⛔ شما دسترسی ندارید!")
                return

            cur.execute("SELECT COUNT(*) FROM users")
            total_users = cur.fetchone()[0]

            cur.execute("SELECT value FROM stats WHERE key = 'start_count'")
            start_count = cur.fetchone()[0]

            cur.execute("SELECT id, text, likes, dislikes FROM posts ORDER BY id DESC LIMIT 1")
            last_post = cur.fetchone()

            cur.execute("SELECT COUNT(*) FROM ad_requests WHERE status = 'pending'")
            pending_ads = cur.fetchone()[0]

            stats_text = f"📊 آمار ربات آدراپانا: \n\n"
            stats_text += f"👥 تعداد کاربران: {total_users} نفر\n"
            stats_text += f"📥 تعداد استارت‌ها: {start_count} بار\n"
            stats_text += f"📋 درخواست‌های تبلیغات در انتظار: {pending_ads} عدد\n"
            stats_text += "-" * 71 + "\n"

            if last_post:
                post_id, text, likes, dislikes = last_post
                short_text = text[:30] + "..." if len(text) > 30 else text
                stats_text += f"📰 آمار آخرین پست در ربات آدراپانا: \n\n"
                stats_text += f"🔖 شناسه: {post_id}\n"
                stats_text += f"📝 متن: {short_text}\n"
                stats_text += f"👍 لایک: {likes}\n"
                stats_text += f"👎 دیس‌لایک: {dislikes}\n"
            else:
                stats_text += f"❌ هنوز پستی ارسال نشده است!\n"

            stats_text += "-" * 71 + "\n"
            stats_text += f"📌 برای مشاهده لیست همه پست‌ها، روی دکمه زیر کلیک کنید:"

            bot.send_message(
                chat_id,
                stats_text,
                reply_markup=types.InlineKeyboardMarkup().add(
                    types.InlineKeyboardButton("📋 لیست همه پست‌ها", callback_data="show_posts_list")
                )
            )

        # ===== نمایش لیست پست‌ها =====
        elif data == "show_posts_list":
            if not is_admin(user_id):
                bot.answer_callback_query(call.id, "⛔ شما دسترسی ندارید!")
                return

            bot.send_message(
                chat_id,
                "📋 لیست پست‌ها\n\n"
                "برای مشاهده آمار هر پست، روی آن کلیک کنید:",
                reply_markup=posts_list_keyboard()
            )

        # ===== مشاهده آمار یک پست خاص =====
        elif data.startswith("view_post_"):
            if not is_admin(user_id):
                bot.answer_callback_query(call.id, "⛔ شما دسترسی ندارید!")
                return

            post_id = int(data.split("_")[2])

            cur.execute("SELECT text, likes, dislikes FROM posts WHERE id = ?", (post_id,))
            result = cur.fetchone()

            if result:
                text, likes, dislikes = result
                short_text = text[:50] + "..." if len(text) > 50 else text

                keyboard = types.InlineKeyboardMarkup()
                keyboard.add(
                    types.InlineKeyboardButton("🔙 برگشت به لیست", callback_data="show_posts_list"),
                    types.InlineKeyboardButton("🏠 برگشت به پنل", callback_data="back_to_admin")
                )

                bot.send_message(
                    chat_id,
                    f"📊 آمار پست {post_id}\n\n"
                    f"📝 متن: {short_text}\n"
                    f"👍 لایک: {likes}\n"
                    f"👎 دیس‌لایک: {dislikes}",
                    reply_markup=keyboard
                )
            else:
                bot.send_message(chat_id, "❌ پست مورد نظر یافت نشد!")

        # ===== برگشت به پنل ادمین =====
        elif data == "back_to_admin":
            if not is_admin(user_id):
                bot.answer_callback_query(call.id, "⛔ شما دسترسی ندارید!")
                return

            bot.edit_message_text(
                "👨‍💻 پنل مدیریت:",
                chat_id=chat_id,
                message_id=call.message.message_id,
                reply_markup=admin_panel_keyboard()
            )

        # ===== برادکست =====
        elif data == "broadcast":
            if not is_admin(user_id):
                bot.answer_callback_query(call.id, "⛔ شما دسترسی ندارید!")
                return

            user_states[chat_id] = "broadcast"
            bot.send_message(
                chat_id,
                "📢 ارسال همگانی\n\n"
                "لطفاً فقط متن یا تصویر ارسال کنید.\n"
                "❗️ سایر موارد پشتیبانی نمی‌شوند."
            )

        # ===== افزودن لینک =====
        elif data == "add_link":
            if not is_admin(user_id):
                bot.answer_callback_query(call.id, "⛔ شما دسترسی ندارید!")
                return

            user_states[chat_id] = "add_link_name"
            bot.send_message(chat_id, "🔗 افزودن لینک جدید\n\nلطفاً نام لینک را وارد کنید:")

        # ===== حذف لینک =====
        elif data == "del_link":
            if not is_admin(user_id):
                bot.answer_callback_query(call.id, "⛔ شما دسترسی ندارید!")
                return

            cur.execute("SELECT id, name FROM links")
            links = cur.fetchall()

            if not links:
                bot.send_message(chat_id, "❌ هیچ لینکی برای حذف وجود ندارد!")
            else:
                links_text = "\n".join([f"`{id}` - {name}" for id, name in links])
                bot.send_message(
                    chat_id,
                    f"🗑️ حذف لینک\n\n"
                    f"لیست لینک‌ها:\n{links_text}\n\n"
                    f"لطفاً ID مورد نظر را وارد کنید:"
                )
                user_states[chat_id] = "delete_link"

        # ===== ارسال پست =====
        elif data == "post":
            if not is_admin(user_id):
                bot.answer_callback_query(call.id, "⛔ شما دسترسی ندارید!")
                return

            user_states[chat_id] = "send_post"
            bot.send_message(chat_id, "📰 ارسال پست جدید\n\nمتن پست را وارد کنید:")

        # ===== مدیریت لایک =====
        elif data.startswith("like_"):
            post_id = int(data.split("_")[1])

            cur.execute(
                "SELECT reaction FROM user_reactions WHERE user_id = ? AND post_id = ?",
                (user_id, post_id)
            )
            result = cur.fetchone()

            if result:
                old_reaction = result[0]
                if old_reaction == "like":
                    bot.answer_callback_query(call.id, "⚠️ شما قبلاً به این پست لایک کرده‌اید!")
                    return
                elif old_reaction == "dislike":
                    cur.execute(
                        "UPDATE user_reactions SET reaction = 'like' WHERE user_id = ? AND post_id = ?",
                        (user_id, post_id)
                    )
                    cur.execute("UPDATE posts SET likes = likes + 1, dislikes = dislikes - 1 WHERE id = ?", (post_id,))
                    conn.commit()
                    bot.answer_callback_query(call.id, "👍 نظر شما به لایک تغییر کرد!")
            else:
                cur.execute(
                    "INSERT INTO user_reactions (user_id, post_id, reaction) VALUES (?, ?, 'like')",
                    (user_id, post_id)
                )
                cur.execute("UPDATE posts SET likes = likes + 1 WHERE id = ?", (post_id,))
                conn.commit()
                bot.answer_callback_query(call.id, "👍 لایک شد!")

            bot.edit_message_reply_markup(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                reply_markup=reaction_keyboard(post_id, user_id)
            )

        # ===== مدیریت دیس‌لایک =====
        elif data.startswith("dislike_"):
            post_id = int(data.split("_")[1])

            cur.execute(
                "SELECT reaction FROM user_reactions WHERE user_id = ? AND post_id = ?",
                (user_id, post_id)
            )
            result = cur.fetchone()

            if result:
                old_reaction = result[0]
                if old_reaction == "dislike":
                    bot.answer_callback_query(call.id, "⚠️ شما قبلاً به این پست دیس‌لایک کرده‌اید!")
                    return
                elif old_reaction == "like":
                    cur.execute(
                        "UPDATE user_reactions SET reaction = 'dislike' WHERE user_id = ? AND post_id = ?",
                        (user_id, post_id)
                    )
                    cur.execute("UPDATE posts SET likes = likes - 1, dislikes = dislikes + 1 WHERE id = ?", (post_id,))
                    conn.commit()
                    bot.answer_callback_query(call.id, "👎 نظر شما به دیس‌لایک تغییر کرد!")
            else:
                cur.execute(
                    "INSERT INTO user_reactions (user_id, post_id, reaction) VALUES (?, ?, 'dislike')",
                    (user_id, post_id)
                )
                cur.execute("UPDATE posts SET dislikes = dislikes + 1 WHERE id = ?", (post_id,))
                conn.commit()
                bot.answer_callback_query(call.id, "👎 دیس‌لایک شد!")

            bot.edit_message_reply_markup(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                reply_markup=reaction_keyboard(post_id, user_id)
            )

        bot.answer_callback_query(call.id)

    except Exception as e:
        print(f"❌ خطا در پردازش دکمه: {e}")


# ========================================
# هندلرهای پیام‌ها
# ========================================

@bot.message_handler(content_types=['photo'])
def handle_photo(message):
    """هندلر تصاویر"""
    chat_id = message.chat.id
    state = user_states.get(chat_id)

    # ===== برادکست =====
    if state == "broadcast":
        if not is_admin(chat_id):
            bot.send_message(chat_id, "⛔ شما دسترسی ندارید!")
            return

        sent, failed = broadcast_to_all(message)
        user_states[chat_id] = None
        bot.send_message(
            chat_id,
            f"📢 ارسال همگانی انجام شد!\n\n"
            f"✅ موفق: {sent}\n"
            f"❌ ناموفق: {failed}"
        )
        return

    # ===== دریافت بنر تبلیغات =====
    if state == "ad_banner":
        try:
            user_id = message.from_user.id
            first_name = message.from_user.first_name or "کاربر"
            username = message.from_user.username
            photo_file_id = message.photo[-1].file_id
            caption = message.caption if message.caption else "بدون متن"

            # ذخیره در temp_data
            temp_data[chat_id]["banner_file_id"] = photo_file_id
            temp_data[chat_id]["banner_text"] = caption

            # رفتن به مرحله بعد - دریافت شماره
            user_states[chat_id] = "ad_phone"

            bot.send_message(
                chat_id,
                "✅ بنر شما با موفقیت دریافت شد.\n\n"
                "🔹 مرحله ۳: اطلاعات تماس\n"
                "لطفاً شماره تلفن همراه خود را وارد کنید:\n\n"
                "📌 مثال: 09123456789"
            )

        except Exception as e:
            print(f"❌ خطا در دریافت بنر: {e}")
            bot.send_message(chat_id, "❌ خطا در دریافت بنر، لطفاً مجدداً تلاش کنید.")

        return

    # ===== دریافت فیش واریزی (با امکان ارسال مجدد) =====
    if state == "payment_receipt":
        try:
            user_id = message.from_user.id
            photo_file_id = message.photo[-1].file_id

            # پیدا کردن درخواست کاربر - حالا هم وضعیت 'rejected' رو هم چک می‌کنیم
            cur.execute("""
                SELECT id, platforms 
                FROM ad_requests 
                WHERE user_id = ? 
                AND status = 'approved' 
                AND payment_status IN ('waiting_for_payment', 'rejected')
                ORDER BY id DESC LIMIT 1
            """, (user_id,))
            result = cur.fetchone()

            if not result:
                bot.send_message(chat_id, "❌ هیچ درخواست تایید شده‌ای برای ارسال فیش یافت نشد.")
                user_states[chat_id] = None
                return

            ad_id, platforms = result

            # بروزرسانی دیتابیس
            cur.execute("""
                UPDATE ad_requests 
                SET payment_status = 'pending_verification'
                WHERE id = ?
            """, (ad_id,))
            conn.commit()

            # ارسال فیش به همه ادمین‌ها
            cur.execute("""
                SELECT first_name, username, phone, platforms, banner_text 
                FROM ad_requests 
                WHERE id = ?
            """, (ad_id,))
            user_info = cur.fetchone()

            if user_info:
                first_name, username, phone, platforms, banner_text = user_info

                admin_text = f"📋 فیش واریزی جدید\n\n"
                admin_text += f"👤 کاربر: {first_name}\n"
                if username:
                    admin_text += f"🆔 @{username}\n"
                admin_text += f"🆔 آیدی: `{user_id}`\n"
                admin_text += f"📱 تلفن: {phone}\n"
                admin_text += f"📱 پیام‌رسان‌ها:\n{platforms}\n\n"
                admin_text += f"📝 متن بنر:\n{banner_text}\n"
                admin_text += f"💳 وضعیت: در انتظار تایید"

                keyboard = types.InlineKeyboardMarkup()
                keyboard.add(
                    types.InlineKeyboardButton("✅ تایید واریز", callback_data=f"payment_confirm_{ad_id}"),
                    types.InlineKeyboardButton("❌ رد واریز", callback_data=f"payment_reject_{ad_id}")
                )

                # ارسال به همه ادمین‌ها
                for admin_id in ADMIN_IDS:
                    try:
                        bot.send_photo(
                            admin_id,
                            photo=photo_file_id,
                            caption=admin_text,
                            reply_markup=keyboard
                        )
                    except Exception as e:
                        print(f"❌ خطا در ارسال فیش به ادمین {admin_id}: {e}")

                bot.send_message(
                    chat_id,
                    "✅ فیش واریزی شما با موفقیت ارسال شد.\n\n"
                    "⏳ لطفاً منتظر باشید تا ادمین فیش شما را بررسی کند.\n"
                    "📌 پس از تایید، پیام تایید برای شما ارسال خواهد شد."
                )

            user_states[chat_id] = None

        except Exception as e:
            print(f"❌ خطا در دریافت فیش: {e}")
            bot.send_message(chat_id, "❌ خطا در ارسال فیش، لطفاً مجدداً تلاش کنید.")

        return


@bot.message_handler(content_types=['text'])
def handle_text(message):
    """هندلر متن‌ها"""
    chat_id = message.chat.id
    text = message.text.strip()
    state = user_states.get(chat_id)

    # ===== برادکست =====
    if state == "broadcast":
        if not is_admin(chat_id):
            bot.send_message(chat_id, "⛔ شما دسترسی ندارید!")
            user_states[chat_id] = None
            return

        sent, failed = broadcast_to_all(message)
        user_states[chat_id] = None

        bot.send_message(
            chat_id,
            f"📢 ارسال همگانی انجام شد!\n\n"
            f"✅ موفق: {sent}\n"
            f"❌ ناموفق: {failed}"
        )
        return

    # ===== دریافت شماره تلفن =====
    if state == "ad_phone":
        # اعتبارسنجی شماره تلفن
        phone_pattern = r'^09\d{9}$'
        if not re.match(phone_pattern, text):
            bot.send_message(
                chat_id,
                "❌ شماره تلفن وارد شده معتبر نیست!\n\n"
                "📌 لطفاً شماره را به صورت زیر وارد کنید:\n"
                "مثال: 09123456789\n\n"
                "⚠️ شماره باید با 09 شروع شود و ۱۱ رقم باشد."
            )
            return

        # ذخیره شماره
        temp_data[chat_id]["phone"] = text

        # نمایش فرم نهایی به کاربر
        platforms = temp_data[chat_id].get("platforms", [])
        total = get_total_price(platforms)
        platforms_text = "، ".join(platforms)
        banner_text = temp_data[chat_id].get("banner_text", "بدون متن")
        first_name = message.from_user.first_name or "کاربر"
        user_id = message.from_user.id

        # ذخیره در دیتابیس
        try:
            cur.execute("""
                INSERT INTO ad_requests (user_id, first_name, username, phone, platforms, banner_text, banner_file_id)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                user_id,
                first_name,
                message.from_user.username,
                text,
                platforms_text,
                banner_text,
                temp_data[chat_id].get("banner_file_id")
            ))
            conn.commit()
            ad_id = cur.lastrowid
        except Exception as e:
            print(f"❌ خطا در ذخیره درخواست: {e}")
            bot.send_message(chat_id, "❌ خطا در ثبت درخواست، لطفاً مجدداً تلاش کنید.")
            return

        # فرم نهایی برای کاربر
        form_text = f"📋 فرم ثبت درخواست تبلیغ\n\n"
        form_text += f"👤 کاربر: {first_name}\n"
        form_text += f"📱 شماره تماس: {text}\n\n"
        form_text += f"📱 پیام‌رسان‌های انتخاب شده:\n{platforms_text}\n\n"
        form_text += f"📝 متن بنر:\n{banner_text}\n\n"
        form_text += f"💰 مجموع هزینه: {format_price(total)} تومان\n\n"
        form_text += f"✅ درخواست شما با موفقیت ثبت شد!\n\n"
        form_text += f"⏳ لطفاً منتظر پاسخ ادمین باشید."

        bot.send_message(
            chat_id,
            form_text
        )

        # ارسال به همه ادمین‌ها
        admin_text = f"📢 درخواست تبلیغ جدید در پایگاه خبری آدراپانا\n\n"
        admin_text += f"👤 کاربر: {first_name}\n"
        if message.from_user.username:
            admin_text += f"🆔 @{message.from_user.username}\n"
        admin_text += f"🆔 آیدی: `{user_id}`\n"
        admin_text += f"📱 شماره تماس: {text}\n\n"
        admin_text += f"📱 پیام‌رسان‌های انتخاب شده:\n{platforms_text}\n\n"
        admin_text += f"📝 متن بنر:\n{banner_text}\n\n"
        admin_text += f"💰 مجموع هزینه: {format_price(total)} تومان\n"
        admin_text += f"📅 تاریخ ثبت: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        admin_text += f"🔹 برای تایید یا رد درخواست به پنل مدیریت بروید."

        # ارسال بنر به همه ادمین‌ها
        banner_file_id = temp_data[chat_id].get("banner_file_id")
        for admin_id in ADMIN_IDS:
            try:
                if banner_file_id:
                    bot.send_photo(
                        admin_id,
                        photo=banner_file_id,
                        caption=admin_text
                    )
                else:
                    bot.send_message(admin_id, admin_text)
            except Exception as e:
                print(f"❌ خطا در ارسال به ادمین {admin_id}: {e}")

        # پاک کردن وضعیت
        user_states[chat_id] = None
        if chat_id in temp_data:
            del temp_data[chat_id]

        return

    # ===== افزودن لینک - مرحله 1 =====
    if state == "add_link_name":
        if not is_admin(chat_id):
            bot.send_message(chat_id, "⛔ شما دسترسی ندارید!")
            user_states[chat_id] = None
            return

        temp_data[chat_id] = text
        user_states[chat_id] = "add_link_url"
        bot.send_message(chat_id, "🔗 حالا آدرس لینک را وارد کنید:")
        return

    # ===== افزودن لینک - مرحله 2 =====
    if state == "add_link_url":
        if not is_admin(chat_id):
            bot.send_message(chat_id, "⛔ شما دسترسی ندارید!")
            user_states[chat_id] = None
            return

        url = text
        if not url.startswith("http"):
            url = "https://" + url

        if re.search(r'[آ-ی]', url):
            bot.send_message(chat_id, "⛔ لینک نامعتبر است!")
            return

        cur.execute(
            "INSERT INTO links (name, url) VALUES (?, ?)",
            (temp_data.get(chat_id, "بدون نام"), url)
        )
        conn.commit()

        user_states[chat_id] = None
        temp_data[chat_id] = None
        bot.send_message(chat_id, "✅ لینک با موفقیت اضافه شد!")
        return

    # ===== حذف لینک =====
    if state == "delete_link":
        if not is_admin(chat_id):
            bot.send_message(chat_id, "⛔ شما دسترسی ندارید!")
            user_states[chat_id] = None
            return

        try:
            link_id = int(text)
            cur.execute("DELETE FROM links WHERE id = ?", (link_id,))
            conn.commit()
            user_states[chat_id] = None
            bot.send_message(chat_id, "✅ لینک با موفقیت حذف شد!")
        except:
            bot.send_message(chat_id, "⛔ ID نامعتبر است! لطفاً عدد وارد کنید.")
        return

    # ===== ارسال پست =====
    if state == "send_post":
        if not is_admin(chat_id):
            bot.send_message(chat_id, "⛔ شما دسترسی ندارید!")
            user_states[chat_id] = None
            return

        sent, failed, post_id = send_post_to_all(text)
        user_states[chat_id] = None

        bot.send_message(
            chat_id,
            f"📰 پست با موفقیت ارسال شد!\n\n"
            f"✅ ارسال به: {sent} کاربر\n"
            f"❌ ناموفق: {failed} کاربر\n"
            f"🔖 شناسه پست: {post_id}"
        )
        return


# ========================================
# هندلر موارد پشتیبانی نشده
# ========================================

@bot.message_handler(content_types=[
    'video', 'document', 'sticker', 'voice',
    'animation', 'audio', 'video_note'
])
def handle_unsupported(message):
    """هندلر مواردی که پشتیبانی نمی‌شوند"""
    chat_id = message.chat.id
    state = user_states.get(chat_id)

    if state == "broadcast":
        if is_admin(chat_id):
            bot.send_message(
                chat_id,
                "❌ نوع پیام پشتیبانی نمی‌شود!\n\n"
                "لطفاً فقط متن یا تصویر ارسال کنید."
            )
        else:
            user_states[chat_id] = None

    if state == "ad_banner":
        bot.send_message(
            chat_id,
            "❌ نوع فایل پشتیبانی نمی‌شود!\n\n"
            "لطفاً فقط عکس (بنر) ارسال کنید."
        )
        user_states[chat_id] = None


# ========================================
# اجرای ربات
# ========================================

print("✅ ربات با موفقیت راه‌اندازی شد!")
print(f"👥 تعداد ادمین‌ها: {len(ADMIN_IDS)}")
print(f"🆔 آیدی ادمین‌ها: {ADMIN_IDS}")
print("🤖 در حال اجرا...")

while True:
    try:
        bot.infinity_polling(
            timeout=60,
            long_polling_timeout=60,
            skip_pending=True
        )
    except Exception as e:
        error_msg = str(e)
        if "ReadTimeout" in error_msg or "timed out" in error_msg:
            print("⏰ زمان ارتباط با سرور به پایان رسید!")
            print("🔄 لطفاً VPN خود را بررسی کنید...")
            time.sleep(10)
            continue
        elif "Conflict" in error_msg and "409" in error_msg:
            print("⚠️ نمونه دیگری از ربات در حال اجراست!")
            print("🔄 در حال ریستارت کردن ربات...")
            time.sleep(5)
            continue
        else:
            print(f"❌ خطا: {e}")
            print("🔄 تلاش مجدد در 10 ثانیه...")
            time.sleep(10)
            continue