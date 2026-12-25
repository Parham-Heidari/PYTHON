# bot.py - نسخه نهایی با کیبورد در آخرین بخش پیام‌های طولانی
import sqlite3
import logging
import os
import asyncio
from datetime import datetime
from typing import List, Tuple, Optional, Dict, Any
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup, BotCommand
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, \
    ConversationHandler, ContextTypes
from openpyxl import Workbook
import traceback

# ==================== تنظیمات ====================
TOKEN = "8981009302:AAHABlbqm-O6je8TgBBtK42ACEmch4SYTfM"
ADMIN_ID = 6850909124

# ماه‌های سال - ثابت
MONTHS = [
    "فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
    "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند"
]

# تنظیمات لاگ حرفه‌ای
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO,
    handlers=[
        logging.FileHandler('bot.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


# ==================== دیتابیس با بهینه‌سازی ====================
class Database:
    def __init__(self, db_name: str = "club_bot.db"):
        """راه‌اندازی دیتابیس با تنظیمات بهینه"""
        self.db_name = db_name
        self.conn = None
        self.cursor = None
        self._connect()
        self.create_tables()
        self.create_indexes()
        self.add_log("System", "✅ دیتابیس راه‌اندازی شد")

    def _connect(self):
        """اتصال به دیتابیس با تنظیمات بهینه"""
        try:
            self.conn = sqlite3.connect(self.db_name, check_same_thread=False, timeout=30)
            self.conn.execute("PRAGMA foreign_keys = ON")
            self.conn.execute("PRAGMA journal_mode = WAL")
            self.conn.execute("PRAGMA synchronous = NORMAL")
            self.conn.execute("PRAGMA cache_size = 10000")
            self.conn.execute("PRAGMA temp_store = MEMORY")
            self.cursor = self.conn.cursor()
            logger.info(f"📁 اتصال به دیتابیس {self.db_name} برقرار شد")
        except sqlite3.Error as e:
            logger.error(f"❌ خطا در اتصال به دیتابیس: {e}")
            raise

    def _ensure_connection(self):
        """اطمینان از اتصال دیتابیس"""
        try:
            self.cursor.execute("SELECT 1")
        except (sqlite3.Error, AttributeError):
            logger.warning("🔄 اتصال دیتابیس قطع شده، دوباره متصل می‌شود...")
            self._connect()

    def create_tables(self):
        """ایجاد جداول با ساختار بهینه"""
        try:
            # جدول دانش‌آموزان پایه
            self.cursor.execute("""
                CREATE TABLE IF NOT EXISTS base_students (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE COLLATE NOCASE,
                    register_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    is_active INTEGER DEFAULT 1
                )
            """)

            # جدول لیست اصلی ماهانه
            self.cursor.execute("""
                CREATE TABLE IF NOT EXISTS all_students (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    month TEXT NOT NULL,
                    name TEXT NOT NULL,
                    register_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(month, name)
                )
            """)

            # جدول شهریه‌داده‌ها
            self.cursor.execute("""
                CREATE TABLE IF NOT EXISTS paid_students (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    month TEXT NOT NULL,
                    name TEXT NOT NULL,
                    paid_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    payment_method TEXT DEFAULT 'cash',
                    UNIQUE(month, name)
                )
            """)

            # جدول لاگ‌ها با ایندکس
            self.cursor.execute("""
                CREATE TABLE IF NOT EXISTS logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    action TEXT,
                    details TEXT,
                    user_id INTEGER,
                    log_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # جدول تنظیمات
            self.cursor.execute("""
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            self.conn.commit()
            logger.info("📊 جداول دیتابیس با موفقیت ایجاد شدند")
        except sqlite3.Error as e:
            logger.error(f"❌ خطا در ایجاد جداول: {e}")
            raise

    def create_indexes(self):
        """ایجاد ایندکس‌ها برای بهبود کارایی"""
        try:
            self.cursor.execute("DROP INDEX IF EXISTS idx_all_month_name")
            self.cursor.execute("DROP INDEX IF EXISTS idx_paid_month_name")
            self.cursor.execute("DROP INDEX IF EXISTS idx_logs_date")

            self.cursor.execute("CREATE INDEX idx_all_month_name ON all_students(month, name COLLATE NOCASE)")
            self.cursor.execute("CREATE INDEX idx_paid_month_name ON paid_students(month, name COLLATE NOCASE)")
            self.cursor.execute("CREATE INDEX idx_logs_date ON logs(log_date DESC)")
            self.cursor.execute("CREATE INDEX idx_logs_action ON logs(action)")
            self.conn.commit()
            logger.info("🔍 ایندکس‌های دیتابیس ایجاد شدند")
        except sqlite3.Error as e:
            logger.error(f"❌ خطا در ایجاد ایندکس‌ها: {e}")

    def add_log(self, action: str, details: str, user_id: int = None):
        """ثبت لاگ با مدیریت خطا"""
        try:
            self._ensure_connection()
            self.cursor.execute(
                "INSERT INTO logs (action, details, user_id) VALUES (?, ?, ?)",
                (action, details, user_id or ADMIN_ID)
            )
            self.conn.commit()
            logger.info(f"📝 {action}: {details}")
        except sqlite3.Error as e:
            logger.error(f"❌ خطا در ثبت لاگ: {e}")

    def execute_with_retry(self, query: str, params: tuple = (), max_retries: int = 3) -> Any:
        """اجرای کوئری با تلاش مجدد در صورت خطا"""
        for attempt in range(max_retries):
            try:
                self._ensure_connection()
                self.cursor.execute(query, params)
                self.conn.commit()
                return self.cursor
            except sqlite3.OperationalError as e:
                if "database is locked" in str(e) and attempt < max_retries - 1:
                    logger.warning(f"⚠️ دیتابیس قفل است، تلاش مجدد {attempt + 1}/{max_retries}")
                    asyncio.sleep(0.5 * (attempt + 1))
                    continue
                logger.error(f"❌ خطا در اجرای کوئری: {e}")
                raise
            except sqlite3.Error as e:
                logger.error(f"❌ خطا در اجرای کوئری: {e}")
                raise

    # ---------- لیست پایه ----------
    def set_base_students(self, names: List[str]) -> List[str]:
        """تنظیم لیست پایه دانش‌آموزان"""
        added = []
        try:
            self.execute_with_retry("DELETE FROM base_students")
            for name in names:
                name = name.strip()
                if not name or len(name) > 100:
                    continue
                try:
                    self.execute_with_retry(
                        "INSERT INTO base_students (name) VALUES (?)",
                        (name,)
                    )
                    added.append(name)
                except sqlite3.IntegrityError:
                    continue
            self.add_log("Set Base", f"{len(added)} نام به لیست پایه اضافه شد")
            logger.info(f"✅ {len(added)} دانش‌آموز پایه ثبت شدند")
        except Exception as e:
            logger.error(f"❌ خطا در set_base_students: {e}")
            self.add_log("Error", f"خطا در تنظیم لیست پایه: {e}")
        return added

    def get_base_students(self) -> List[str]:
        """دریافت لیست پایه"""
        try:
            self._ensure_connection()
            self.cursor.execute("SELECT name FROM base_students ORDER BY name COLLATE NOCASE")
            return [row[0] for row in self.cursor.fetchall()]
        except sqlite3.Error as e:
            logger.error(f"❌ خطا در get_base_students: {e}")
            return []

    def get_base_students_count(self) -> int:
        """تعداد دانش‌آموزان پایه"""
        try:
            self._ensure_connection()
            self.cursor.execute("SELECT COUNT(*) FROM base_students")
            return self.cursor.fetchone()[0]
        except sqlite3.Error:
            return 0

    # ---------- Cascade کپی از ماه قبل ----------
    def get_previous_month(self, month: str) -> Optional[str]:
        """دریافت ماه قبل"""
        if month in MONTHS:
            idx = MONTHS.index(month)
            if idx > 0:
                return MONTHS[idx - 1]
        return None

    def get_next_month(self, month: str) -> Optional[str]:
        """دریافت ماه بعد"""
        if month in MONTHS:
            idx = MONTHS.index(month)
            if idx < len(MONTHS) - 1:
                return MONTHS[idx + 1]
        return None

    def cascade_copy(self, month: str) -> int:
        """کپی خودکار لیست از ماه قبل"""
        try:
            # اگر ماه جاری لیست دارد، نیازی به کپی نیست
            if self.get_all_students_count(month) > 0:
                return 0

            prev_month = self.get_previous_month(month)
            if not prev_month:
                return 0

            prev_students = self.get_all_students(prev_month)
            if not prev_students:
                logger.info(f"ℹ️ ماه {prev_month} لیستی ندارد برای کپی")
                return 0

            # کپی با تراکنش
            self.execute_with_retry("DELETE FROM all_students WHERE month = ?", (month,))
            added = 0
            for name in prev_students:
                try:
                    self.execute_with_retry(
                        "INSERT INTO all_students (month, name) VALUES (?, ?)",
                        (month, name)
                    )
                    added += 1
                except sqlite3.IntegrityError:
                    continue

            logger.info(f"✅ {added} نام از ماه {prev_month} به {month} کپی شد")
            self.add_log("Cascade Copy", f"{added} نام از {prev_month} به {month} کپی شد")
            return added
        except Exception as e:
            logger.error(f"❌ خطا در cascade_copy: {e}")
            return 0

    # ---------- کپی به ماه بعد (فقط لیست اصلی) ----------
    def copy_all_to_next_month(self, month: str) -> Tuple[int, str, List[str]]:
        """کپی کامل لیست اصلی ماه جاری به ماه بعد (فقط لیست اصلی، بدون شهریه)"""
        try:
            next_month = self.get_next_month(month)
            if not next_month:
                return 0, "ماه بعدی وجود ندارد!", []

            # گرفتن لیست ماه جاری
            current_students = self.get_all_students(month)
            if not current_students:
                return 0, f"ماه {month} لیستی ندارد!", []

            # پاک کردن لیست ماه بعد (در صورت وجود)
            self.execute_with_retry("DELETE FROM all_students WHERE month = ?", (next_month,))

            # کپی کردن فقط لیست اصلی
            added = 0
            for name in current_students:
                try:
                    self.execute_with_retry(
                        "INSERT INTO all_students (month, name) VALUES (?, ?)",
                        (next_month, name)
                    )
                    added += 1
                except sqlite3.IntegrityError:
                    continue

            logger.info(f"✅ {added} نام از ماه {month} به {next_month} کپی شد (فقط لیست اصلی)")
            self.add_log(f"Copy All To Next", f"{added} نام از {month} به {next_month} کپی شد (فقط لیست اصلی)")
            return added, next_month, current_students

        except Exception as e:
            logger.error(f"❌ خطا در copy_all_to_next_month: {e}")
            return 0, f"خطا: {e}", []

    # ---------- لیست اصلی ----------
    def add_all_students(self, month: str, names: List[str]) -> Tuple[List[str], int]:
        """افزودن لیست کامل به ماه (جایگزینی)"""
        added = []
        try:
            self.execute_with_retry("DELETE FROM all_students WHERE month = ?", (month,))
            for name in names:
                name = name.strip()
                if not name or len(name) > 100:
                    continue
                try:
                    self.execute_with_retry(
                        "INSERT INTO all_students (month, name) VALUES (?, ?)",
                        (month, name)
                    )
                    added.append(name)
                except sqlite3.IntegrityError:
                    continue

            logger.info(f"✅ {len(added)} نام به لیست اصلی {month} اضافه شد")
            self.add_log(f"Add All {month}", f"{len(added)} نام به لیست اصلی {month} اضافه شد")
        except Exception as e:
            logger.error(f"❌ خطا در add_all_students: {e}")
            self.add_log("Error", f"خطا در افزودن لیست اصلی: {e}")
        return added, 0

    def add_to_all_students(self, month: str, names: List[str]) -> Tuple[List[str], int]:
        """افزودن به لیست اصلی (اضافه کردن)"""
        added = []
        duplicates = 0
        try:
            for name in names:
                name = name.strip()
                if not name or len(name) > 100:
                    continue
                try:
                    self.execute_with_retry(
                        "INSERT INTO all_students (month, name) VALUES (?, ?)",
                        (month, name)
                    )
                    added.append(name)
                except sqlite3.IntegrityError:
                    duplicates += 1

            if added:
                logger.info(f"✅ {len(added)} نام به {month} اضافه شد")
                self.add_log(f"Add To All {month}", f"{len(added)} نام به {month} اضافه شد")
        except Exception as e:
            logger.error(f"❌ خطا در add_to_all_students: {e}")
        return added, duplicates

    def remove_all_students(self, month: str, names: List[str]) -> Tuple[List[str], List[str]]:
        """حذف از لیست اصلی"""
        removed = []
        not_found = []
        try:
            for name in names:
                name = name.strip()
                if not name:
                    continue
                self.execute_with_retry(
                    "DELETE FROM all_students WHERE month = ? AND name = ?",
                    (month, name)
                )
                if self.cursor.rowcount > 0:
                    removed.append(name)
                    # حذف از شهریه‌داده‌ها هم
                    self.execute_with_retry(
                        "DELETE FROM paid_students WHERE month = ? AND name = ?",
                        (month, name)
                    )
                else:
                    not_found.append(name)

            if removed:
                logger.info(f"✅ {len(removed)} نام از {month} حذف شد")
                self.add_log(f"Remove All {month}", f"{len(removed)} نام از {month} حذف شد")
        except Exception as e:
            logger.error(f"❌ خطا در remove_all_students: {e}")
        return removed, not_found

    def get_all_students(self, month: str) -> List[str]:
        """دریافت لیست اصلی ماه"""
        try:
            self._ensure_connection()
            self.cursor.execute(
                "SELECT name FROM all_students WHERE month = ? ORDER BY name COLLATE NOCASE",
                (month,)
            )
            return [row[0] for row in self.cursor.fetchall()]
        except sqlite3.Error as e:
            logger.error(f"❌ خطا در get_all_students: {e}")
            return []

    def get_all_students_count(self, month: str) -> int:
        """تعداد لیست اصلی ماه"""
        try:
            self._ensure_connection()
            self.cursor.execute("SELECT COUNT(*) FROM all_students WHERE month = ?", (month,))
            return self.cursor.fetchone()[0]
        except sqlite3.Error:
            return 0

    # ---------- شهریه داده‌ها (با قابلیت اضافه شدن اتوماتیک به لیست اصلی) ----------
    def add_paid_students(self, month: str, names: List[str]) -> Tuple[List[str], List[str], int, List[str]]:
        """ثبت لیست شهریه داده‌ها (جایگزینی) - اگر اسم در لیست اصلی نبود، اضافه کن"""
        added = []
        not_in_all = []
        added_to_all = []  # اسمایی که به لیست اصلی اضافه شدن

        try:
            self.execute_with_retry("DELETE FROM paid_students WHERE month = ?", (month,))
            for name in names:
                name = name.strip()
                if not name or len(name) > 100:
                    continue

                # بررسی وجود در لیست اصلی
                self._ensure_connection()
                self.cursor.execute(
                    "SELECT 1 FROM all_students WHERE month = ? AND name = ?",
                    (month, name)
                )
                if not self.cursor.fetchone():
                    not_in_all.append(name)
                    # اضافه کردن به لیست اصلی
                    try:
                        self.execute_with_retry(
                            "INSERT INTO all_students (month, name) VALUES (?, ?)",
                            (month, name)
                        )
                        added_to_all.append(name)
                        logger.info(f"✅ {name} به لیست اصلی {month} اضافه شد (چون در شهریه داده‌ها بود)")
                    except sqlite3.IntegrityError:
                        pass

                # اضافه کردن به شهریه داده‌ها
                try:
                    self.execute_with_retry(
                        "INSERT INTO paid_students (month, name) VALUES (?, ?)",
                        (month, name)
                    )
                    added.append(name)
                except sqlite3.IntegrityError:
                    continue

            if added:
                logger.info(f"✅ {len(added)} نام به شهریه‌داده‌های {month} اضافه شد")
                if added_to_all:
                    logger.info(f"✅ {len(added_to_all)} نام به لیست اصلی {month} اضافه شد")
                self.add_log(f"Add Paid {month}", f"{len(added)} نام به شهریه‌داده‌های {month} اضافه شد")
        except Exception as e:
            logger.error(f"❌ خطا در add_paid_students: {e}")
        return added, not_in_all, 0, added_to_all

    def add_to_paid_students(self, month: str, names: List[str]) -> Tuple[List[str], List[str], int, List[str]]:
        """افزودن به شهریه داده‌ها - اگر اسم در لیست اصلی نبود، اضافه کن"""
        added = []
        not_in_all = []
        duplicates = 0
        added_to_all = []  # اسمایی که به لیست اصلی اضافه شدن

        try:
            for name in names:
                name = name.strip()
                if not name or len(name) > 100:
                    continue

                # بررسی وجود در لیست اصلی
                self._ensure_connection()
                self.cursor.execute(
                    "SELECT 1 FROM all_students WHERE month = ? AND name = ?",
                    (month, name)
                )
                if not self.cursor.fetchone():
                    not_in_all.append(name)
                    # اضافه کردن به لیست اصلی
                    try:
                        self.execute_with_retry(
                            "INSERT INTO all_students (month, name) VALUES (?, ?)",
                            (month, name)
                        )
                        added_to_all.append(name)
                        logger.info(f"✅ {name} به لیست اصلی {month} اضافه شد (چون در شهریه داده‌ها بود)")
                    except sqlite3.IntegrityError:
                        pass

                # اضافه کردن به شهریه داده‌ها
                try:
                    self.execute_with_retry(
                        "INSERT INTO paid_students (month, name) VALUES (?, ?)",
                        (month, name)
                    )
                    added.append(name)
                except sqlite3.IntegrityError:
                    duplicates += 1

            if added:
                logger.info(f"✅ {len(added)} نام به شهریه‌داده‌های {month} اضافه شد")
                if added_to_all:
                    logger.info(f"✅ {len(added_to_all)} نام به لیست اصلی {month} اضافه شد")
                self.add_log(f"Add To Paid {month}", f"{len(added)} نام به شهریه‌داده‌های {month} اضافه شد")
        except Exception as e:
            logger.error(f"❌ خطا در add_to_paid_students: {e}")
        return added, not_in_all, duplicates, added_to_all

    def remove_paid_students(self, month: str, names: List[str]) -> Tuple[List[str], List[str]]:
        """حذف از شهریه داده‌ها"""
        removed = []
        not_found = []
        try:
            for name in names:
                name = name.strip()
                if not name:
                    continue
                self.execute_with_retry(
                    "DELETE FROM paid_students WHERE month = ? AND name = ?",
                    (month, name)
                )
                if self.cursor.rowcount > 0:
                    removed.append(name)
                else:
                    not_found.append(name)

            if removed:
                logger.info(f"✅ {len(removed)} نام از شهریه‌داده‌های {month} حذف شد")
                self.add_log(f"Remove Paid {month}", f"{len(removed)} نام از شهریه‌داده‌های {month} حذف شد")
        except Exception as e:
            logger.error(f"❌ خطا در remove_paid_students: {e}")
        return removed, not_found

    def get_paid_students(self, month: str) -> List[str]:
        """دریافت لیست شهریه داده‌ها"""
        try:
            self._ensure_connection()
            self.cursor.execute(
                "SELECT name FROM paid_students WHERE month = ? ORDER BY name COLLATE NOCASE",
                (month,)
            )
            return [row[0] for row in self.cursor.fetchall()]
        except sqlite3.Error as e:
            logger.error(f"❌ خطا در get_paid_students: {e}")
            return []

    def get_paid_students_count(self, month: str) -> int:
        """تعداد شهریه داده‌ها"""
        try:
            self._ensure_connection()
            self.cursor.execute("SELECT COUNT(*) FROM paid_students WHERE month = ?", (month,))
            return self.cursor.fetchone()[0]
        except sqlite3.Error:
            return 0

    # ---------- شهریه ندادگان (بهینه‌شده) ----------
    def get_unpaid_students(self, month: str) -> List[str]:
        """دریافت لیست شهریه ندادگان - بهینه‌شده با LEFT JOIN"""
        try:
            self._ensure_connection()
            self.cursor.execute("""
                SELECT a.name 
                FROM all_students a
                LEFT JOIN paid_students p ON a.month = p.month AND a.name = p.name
                WHERE a.month = ? AND p.name IS NULL
                ORDER BY a.name COLLATE NOCASE
            """, (month,))
            return [row[0] for row in self.cursor.fetchall()]
        except sqlite3.Error as e:
            logger.error(f"❌ خطا در get_unpaid_students: {e}")
            return []

    def get_unpaid_students_count(self, month: str) -> int:
        """تعداد شهریه ندادگان - با محاسبه ساده و دقیق"""
        try:
            self._ensure_connection()
            # تعداد کل رو بگیر
            self.cursor.execute("SELECT COUNT(*) FROM all_students WHERE month = ?", (month,))
            total = self.cursor.fetchone()[0]

            # تعداد شهریه داده‌ها رو بگیر
            self.cursor.execute("SELECT COUNT(*) FROM paid_students WHERE month = ?", (month,))
            paid = self.cursor.fetchone()[0]

            # اختلاف = شهریه ندادگان
            unpaid = total - paid
            return max(0, unpaid)  # اگه منفی شد صفر برگردون

        except sqlite3.Error as e:
            logger.error(f"❌ خطا در get_unpaid_students_count: {e}")
            return 0

    # ---------- آمار ----------
    def get_stats(self, month: str) -> Dict[str, Any]:
        """دریافت آمار کامل ماه"""
        total = self.get_all_students_count(month)
        paid = self.get_paid_students_count(month)
        unpaid = self.get_unpaid_students_count(month)
        percent = round((paid / total * 100), 2) if total > 0 else 0

        return {
            "total": total,
            "paid": paid,
            "unpaid": unpaid,
            "percent": percent,
            "month": month
        }

    def clear_all_students(self):
        """پاک کردن همه داده‌ها"""
        try:
            self.execute_with_retry("DELETE FROM all_students")
            self.execute_with_retry("DELETE FROM paid_students")
            self.execute_with_retry("DELETE FROM base_students")
            self.execute_with_retry("DELETE FROM logs")  # پاک کردن لاگ‌ها هم
            logger.warning("🗑️ همه داده‌ها پاک شدند")
            self.add_log("Clear All", "همه چیز پاک شد")
        except Exception as e:
            logger.error(f"❌ خطا در clear_all_students: {e}")

    def close(self):
        """بستن اتصال دیتابیس"""
        try:
            if self.conn:
                self.conn.close()
                logger.info("🔒 اتصال دیتابیس بسته شد")
        except Exception as e:
            logger.error(f"❌ خطا در بستن دیتابیس: {e}")


db = Database()

# ==================== مراحل مکالمه ====================
WAITING_MAIN_LIST, WAITING_PAID_LIST, WAITING_REMOVE_ALL, WAITING_REMOVE_PAID, WAITING_RESET_CONFIRM = range(5)


# ==================== توابع کمکی ====================
def split_text_into_parts(text: str, max_length: int = 4000) -> List[str]:
    """شکستن متن طولانی به بخش‌های کوچکتر"""
    parts = []
    current_part = ""
    lines = text.split('\n')

    for line in lines:
        if len(current_part) + len(line) + 1 > max_length:
            parts.append(current_part)
            current_part = ""
        current_part += line + '\n'

    if current_part:
        parts.append(current_part)

    return parts


async def send_long_message(update: Update, text: str, reply_markup=None, parse_mode="Markdown", query=None):
    """ارسال پیام‌های طولانی با شکستن به بخش‌های کوچکتر - کیبورد فقط در بخش آخر"""
    MAX_LENGTH = 4000

    if len(text) <= MAX_LENGTH:
        if query:
            await query.edit_message_text(text, reply_markup=reply_markup, parse_mode=parse_mode)
        else:
            await update.message.reply_text(text, reply_markup=reply_markup, parse_mode=parse_mode)
        return

    # شکستن متن به بخش‌ها
    parts = split_text_into_parts(text, MAX_LENGTH)
    total_parts = len(parts)

    # ارسال بخش اول (بدون کیبورد)
    if query:
        await query.edit_message_text(parts[0], parse_mode=parse_mode)
    else:
        await update.message.reply_text(parts[0], parse_mode=parse_mode)

    # ارسال بخش‌های میانی (بدون کیبورد)
    for i in range(1, total_parts - 1):
        if query:
            await query.message.reply_text(f"📄 **بخش {i + 1} از {total_parts}**\n\n{parts[i]}", parse_mode=parse_mode)
        else:
            await update.message.reply_text(f"📄 **بخش {i + 1} از {total_parts}**\n\n{parts[i]}", parse_mode=parse_mode)

    # ارسال بخش آخر با کیبورد
    if total_parts > 1:
        if query:
            await query.message.reply_text(
                f"📄 **بخش {total_parts} از {total_parts}**\n\n{parts[-1]}",
                reply_markup=reply_markup,
                parse_mode=parse_mode
            )
        else:
            await update.message.reply_text(
                f"📄 **بخش {total_parts} از {total_parts}**\n\n{parts[-1]}",
                reply_markup=reply_markup,
                parse_mode=parse_mode
            )


def format_numbered_list(title: str, items: List[str], max_items: int = 10000) -> str:
    """فرمت‌دهی لیست شماره‌دار با محدودیت ۱۰۰۰۰"""
    if not items:
        return f"⚠️ **{title}** خالی است!"

    text = f"📋 **{title}**\n" + "━" * 30 + "\n"
    display_items = items[:max_items]
    for idx, name in enumerate(display_items, 1):
        text += f"{idx}. {name}\n"

    if len(items) > max_items:
        text += f"\n⚠️ و {len(items) - max_items} هنرجوی دیگر..."

    text += f"\n📊 مجموع: **{len(items)}** نفر"
    return text


def get_bottom_menu():
    """منوی پایین با دکمه استارت"""
    keyboard = [
        [KeyboardButton("🚀 استارت")]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)


def get_month_keyboard() -> InlineKeyboardMarkup:
    """کیبورد انتخاب ماه با طراحی بهتر"""
    keyboard = []
    row = []
    for i, month in enumerate(MONTHS):
        row.append(InlineKeyboardButton(month, callback_data=f"month_{i + 1}"))
        if len(row) == 3:
            keyboard.append(row)
            row = []
    if row:
        keyboard.append(row)
    return InlineKeyboardMarkup(keyboard)


def get_main_menu_keyboard(month: str) -> InlineKeyboardMarkup:
    """منوی اصلی مدیریت ماه"""
    keyboard = [
        [InlineKeyboardButton("📋 لیست تمامی هنرجویان", callback_data=f"show_all_{month}")],
        [InlineKeyboardButton("💰 لیست شهریه داده‌ها", callback_data=f"show_paid_{month}")],
        [InlineKeyboardButton("❌ لیست شهریه ندادگان", callback_data=f"show_unpaid_{month}")],
        [InlineKeyboardButton("📊 آمار کامل", callback_data=f"stats_{month}")],
        [InlineKeyboardButton("🏠 بازگشت به انتخاب ماه", callback_data="back_to_months")],
    ]
    return InlineKeyboardMarkup(keyboard)


def get_list_management_keyboard(month: str, list_type: str) -> InlineKeyboardMarkup:
    """کیبورد مدیریت لیست‌ها (با دکمه کپی به ماه بعد)"""
    if list_type == "all":
        keyboard = [
            [InlineKeyboardButton("➕ افزودن به لیست اصلی", callback_data=f"add_to_all_{month}")],
            [InlineKeyboardButton("❌ حذف از لیست اصلی", callback_data=f"remove_from_all_{month}")],
            [InlineKeyboardButton("📋 کپی به ماه بعد", callback_data=f"copy_next_{month}")],
            [InlineKeyboardButton("🔙 منوی مدیریت", callback_data=f"mainmenu_{month}")],
        ]
    else:
        keyboard = [
            [InlineKeyboardButton("➕ افزودن به شهریه داده‌ها", callback_data=f"add_to_paid_{month}")],
            [InlineKeyboardButton("❌ حذف از شهریه داده‌ها", callback_data=f"remove_from_paid_{month}")],
            [InlineKeyboardButton("🔙 منوی مدیریت", callback_data=f"mainmenu_{month}")],
        ]
    return InlineKeyboardMarkup(keyboard)


def get_simple_back_keyboard(month: str) -> InlineKeyboardMarkup:
    """کیبورد ساده با دکمه بازگشت"""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🔙 منوی مدیریت", callback_data=f"mainmenu_{month}")]
    ])


# ==================== تنظیم منوی کشویی ====================
async def set_bot_commands(application: Application):
    """تنظیم منوی کشویی بات (دستورات /start و /reset)"""
    commands = [
        BotCommand("start", "🚀 شروع و انتخاب ماه"),
        BotCommand("reset", "🔄 ریست کامل بات (فقط ادمین)")
    ]
    try:
        await application.bot.set_my_commands(commands)
        logger.info("📋 منوی کشویی با ۲ دستور تنظیم شد")
    except Exception as e:
        logger.error(f"❌ خطا در تنظیم منوی کشویی: {e}")


# ==================== هندلرهای اصلی ====================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """دستور start - نمایش صفحه اصلی"""
    user_id = update.effective_user.id

    if user_id != ADMIN_ID:
        await update.message.reply_text("⛔ شما دسترسی به این بات ندارید!")
        logger.warning(f"⚠️ تلاش غیرمجاز از کاربر {user_id}")
        return

    await update.message.reply_text(
        "👋 به بات مدیریت باشگاه خوش آمدید!\n"
        "📌 لطفاً از منوی زیر ماه مورد نظر را انتخاب کنید:",
        reply_markup=get_bottom_menu()
    )
    await show_month_selection(update.message, None)


async def show_month_selection(message, query=None):
    """نمایش انتخاب ماه"""
    text = (
        "🗓 **انتخاب ماه**\n\n"
        "لطفاً ماه مورد نظر را برای مدیریت انتخاب کنید:\n\n"
        "💡 اگر ماهی لیست نداشته باشد، تعداد هنرجویان از ماه قبل کپی می‌شود."
    )

    if query:
        await query.edit_message_text(text, reply_markup=get_month_keyboard(), parse_mode="Markdown")
    else:
        await message.reply_text(text, reply_markup=get_month_keyboard(), parse_mode="Markdown")


async def show_main_menu(update: Update, query, month_name: str):
    """نمایش منوی اصلی ماه"""
    try:
        # بررسی و کپی خودکار
        if db.get_all_students_count(month_name) == 0:
            db.cascade_copy(month_name)

        stats = db.get_stats(month_name)

        text = (
            f"🗓 **ماه {month_name}**\n\n"
            f"📊 وضعیت فعلی:\n"
            f"• کل هنرجویان: **{stats['total']}** نفر\n"
            f"• شهریه‌داده‌ها: **{stats['paid']}** نفر\n"
            f"• شهریه‌نداده‌ها: **{stats['unpaid']}** نفر\n"
            f"• درصد پرداختی: **{stats['percent']}%**"
        )

        if stats['total'] == 0:
            text += "\n\n⚠️ لیست این ماه خالی است.\nبرای شروع، از دکمه **«افزودن به لیست اصلی»** استفاده کنید."

        await query.edit_message_text(text, reply_markup=get_main_menu_keyboard(month_name), parse_mode="Markdown")
        logger.info(f"📋 نمایش منوی ماه {month_name} برای کاربر {update.effective_user.id}")

    except Exception as e:
        logger.error(f"❌ خطا در show_main_menu: {e}")
        await query.edit_message_text("⚠️ خطایی رخ داد. لطفاً دوباره تلاش کنید.")


# ==================== هندلر دکمه‌ها (بهینه‌شده) ====================
async def month_selection_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """مدیریت انتخاب ماه"""
    query = update.callback_query
    await query.answer()

    if update.effective_user.id != ADMIN_ID:
        await query.edit_message_text("⛔ شما دسترسی ندارید!")
        logger.warning(f"⚠️ تلاش غیرمجاز در انتخاب ماه از کاربر {update.effective_user.id}")
        return

    data = query.data

    if data == "back_to_months":
        await show_month_selection(None, query)
        return

    if data.startswith("month_"):
        month_num = data.split("_")[1]
        month_name = MONTHS[int(month_num) - 1]
        await show_main_menu(update, query, month_name)


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """هندلر اصلی دکمه‌ها - بهینه‌شده با ساختار بهتر"""
    query = update.callback_query
    await query.answer()

    if update.effective_user.id != ADMIN_ID:
        await query.edit_message_text("⛔ شما دسترسی ندارید!")
        return

    data = query.data
    parts = data.split("_")
    action = parts[0]

    try:
        # ===== بازگشت به منوی مدیریت =====
        if action == "mainmenu":
            month = "_".join(parts[1:])
            await show_main_menu(update, query, month)
            return

        # ===== کپی به ماه بعد (فقط لیست اصلی) =====
        if action == "copy" and parts[1] == "next":
            month = "_".join(parts[2:])

            # بررسی اینکه ماه بعد وجود داره یا نه
            next_month = db.get_next_month(month)
            if not next_month:
                await query.edit_message_text(
                    f"⚠️ ماه {month} آخرین ماه سال است و ماه بعدی وجود ندارد!",
                    reply_markup=get_simple_back_keyboard(month),
                    parse_mode="Markdown"
                )
                return

            # گرفتن لیست ماه جاری
            current_students = db.get_all_students(month)
            if not current_students:
                await query.edit_message_text(
                    f"⚠️ ماه {month} لیستی ندارد تا کپی شود!",
                    reply_markup=get_simple_back_keyboard(month),
                    parse_mode="Markdown"
                )
                return

            # انجام کپی (فقط لیست اصلی)
            added, next_month_name, students = db.copy_all_to_next_month(month)

            # نمایش نتیجه
            result_text = (
                    f"✅ **کپی لیست اصلی با موفقیت انجام شد!**\n\n"
                    f"📋 از ماه **{month}** به ماه **{next_month_name}**\n"
                    f"• تعداد کپی‌شده: **{added}** نفر\n\n"
                    f"📝 لیست کپی‌شده:\n"
                    f"━" * 20 + "\n"
            )

            # نمایش ۲۰ اسم اول
            for idx, name in enumerate(students[:20], 1):
                result_text += f"{idx}. {name}\n"
            if len(students) > 20:
                result_text += f"• و {len(students) - 20} نفر دیگر...\n"

            result_text += f"\n💡 توجه: فقط لیست اصلی کپی شد (شهریه‌ها کپی نشدند)"

            await query.edit_message_text(
                result_text,
                reply_markup=get_list_management_keyboard(month, "all"),
                parse_mode="Markdown"
            )
            return

        # ===== نمایش لیست‌ها با مدیریت پیام‌های طولانی =====
        if action == "show":
            list_type = parts[1]
            month = "_".join(parts[2:])

            if list_type == "all":
                students = db.get_all_students(month)
                text = format_numbered_list(f"لیست تمامی هنرجویان - {month}", students)
                await send_long_message(update, text, reply_markup=get_list_management_keyboard(month, "all"),
                                        query=query)

            elif list_type == "paid":
                students = db.get_paid_students(month)
                text = format_numbered_list(f"لیست شهریه داده‌ها - {month}", students)
                await send_long_message(update, text, reply_markup=get_list_management_keyboard(month, "paid"),
                                        query=query)

            elif list_type == "unpaid":
                students = db.get_unpaid_students(month)
                text = format_numbered_list(f"لیست شهریه ندادگان - {month}", students)
                await send_long_message(update, text, reply_markup=get_simple_back_keyboard(month), query=query)

            return

        # ===== آمار =====
        if action == "stats":
            month = "_".join(parts[1:])
            stats = db.get_stats(month)

            text = (
                    f"📊 **آمار ماه {month}**\n"
                    + "━" * 30 + "\n\n"
                                 f"👥 کل هنرجویان: **{stats['total']}** نفر\n"
                                 f"✅ شهریه‌داده‌ها: **{stats['paid']}** نفر\n"
                                 f"❌ شهریه‌نداده‌ها: **{stats['unpaid']}** نفر\n"
                                 f"📈 درصد پرداختی: **{stats['percent']}%**\n\n"
            )

            if stats['total'] > 0:
                bar_length = 20
                filled = int((stats['paid'] / stats['total']) * bar_length)
                bar = "█" * filled + "░" * (bar_length - filled)
                text += f"وضعیت: {bar}\n"

            await query.edit_message_text(text, reply_markup=get_simple_back_keyboard(month), parse_mode="Markdown")
            return

        # ===== عملیات‌های مدیریتی =====
        if len(parts) >= 4:
            if action == "add" and parts[1] == "to" and parts[2] == "all":
                month = "_".join(parts[3:])
                context.user_data['action'] = f'add_to_all_{month}'
                await query.edit_message_text(
                    f"➕ **افزودن به لیست اصلی - ماه {month}**\n\n"
                    "لطفاً اسامی جدید را به صورت خط‌به‌خط ارسال کنید:\n"
                    "• هر اسم در یک خط جداگانه\n"
                    "• اسامی تکراری نادیده گرفته می‌شوند\n\n"
                    "❌ برای لغو، /cancel را بفرستید.",
                    parse_mode="Markdown"
                )
                return WAITING_MAIN_LIST

            if action == "remove" and parts[1] == "from" and parts[2] == "all":
                month = "_".join(parts[3:])
                context.user_data['action'] = f'remove_from_all_{month}'
                await query.edit_message_text(
                    f"❌ **حذف از لیست اصلی - ماه {month}**\n\n"
                    "لطفاً اسامی مورد نظر را به صورت خط‌به‌خط ارسال کنید:\n"
                    "• هر اسم در یک خط جداگانه\n\n"
                    "❌ برای لغو، /cancel را بفرستید.",
                    parse_mode="Markdown"
                )
                return WAITING_REMOVE_ALL

            if action == "add" and parts[1] == "to" and parts[2] == "paid":
                month = "_".join(parts[3:])
                context.user_data['action'] = f'add_to_paid_{month}'
                await query.edit_message_text(
                    f"➕ **افزودن به شهریه داده‌ها - ماه {month}**\n\n"
                    "لطفاً اسامی افرادی که **شهریه داده‌اند** را ارسال کنید:\n"
                    "• هر اسم در یک خط جداگانه\n"
                    "• اسامی تکراری نادیده گرفته می‌شوند\n\n"
                    "❌ برای لغو، /cancel را بفرستید.",
                    parse_mode="Markdown"
                )
                return WAITING_PAID_LIST

            if action == "remove" and parts[1] == "from" and parts[2] == "paid":
                month = "_".join(parts[3:])
                context.user_data['action'] = f'remove_from_paid_{month}'
                await query.edit_message_text(
                    f"❌ **حذف از شهریه داده‌ها - ماه {month}**\n\n"
                    "لطفاً اسامی مورد نظر را به صورت خط‌به‌خط ارسال کنید:\n"
                    "• هر اسم در یک خط جداگانه\n\n"
                    "❌ برای لغو، /cancel را بفرستید.",
                    parse_mode="Markdown"
                )
                return WAITING_REMOVE_PAID

        # ===== ثبت شهریه داده‌ها (جایگزینی) =====
        if action == "set" and parts[1] == "paid":
            month = "_".join(parts[2:])
            context.user_data['action'] = f'set_paid_{month}'
            await query.edit_message_text(
                f"💰 **ثبت لیست شهریه داده‌ها - ماه {month}**\n\n"
                "⚠️ این کار لیست قبلی را **پاک** می‌کند.\n"
                "لطفاً لیست اسامی را به صورت خط‌به‌خط ارسال کنید:\n"
                "• هر اسم در یک خط جداگانه\n\n"
                "❌ برای لغو، /cancel را بفرستید.",
                parse_mode="Markdown"
            )
            return WAITING_PAID_LIST

    except Exception as e:
        logger.error(f"❌ خطا در button_handler: {e}\n{traceback.format_exc()}")
        await query.edit_message_text("⚠️ خطایی رخ داد. لطفاً دوباره تلاش کنید.")
        return ConversationHandler.END


# ==================== هندلر ریست بات با تأیید دو مرحله‌ای ====================
async def reset_bot_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """شروع فرآیند ریست بات - فقط برای ادمین"""
    user_id = update.effective_user.id

    if user_id != ADMIN_ID:
        await update.message.reply_text("⛔ شما دسترسی به این عملیات ندارید!")
        return

    # پیام اول تأیید
    await update.message.reply_text(
        "⚠️ **هشدار!**\n\n"
        "شما در حال ریست کردن کامل بات هستید.\n"
        "همه داده‌ها (لیست هنرجویان، شهریه‌ها، لاگ‌ها و ...) برای همیشه پاک خواهند شد.\n\n"
        "لطفاً برای تأیید، عبارت **«بله، مطمئنم»** را ارسال کنید.\n"
        "برای لغو، /cancel را بفرستید.",
        parse_mode="Markdown"
    )
    return WAITING_RESET_CONFIRM


async def reset_bot_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """مرحله دوم تأیید ریست بات"""
    user_id = update.effective_user.id

    if user_id != ADMIN_ID:
        await update.message.reply_text("⛔ شما دسترسی ندارید!")
        return ConversationHandler.END

    text = update.message.text.strip()

    if text != "بله، مطمئنم":
        await update.message.reply_text(
            "❌ عملیات ریست لغو شد.\n"
            "برای ریست مجدد، از دکمه «ریست بات» استفاده کنید."
        )
        return ConversationHandler.END

    # پیام دوم تأیید
    await update.message.reply_text(
        "⚠️ **تأیید نهایی**\n\n"
        "آیا از ریست کردن کامل بات اطمینان دارید؟\n"
        "این عملیات غیرقابل بازگشت است!\n\n"
        "برای تأیید نهایی، عبارت **«آره، ریست کن»** را ارسال کنید.\n"
        "برای لغو، /cancel را بفرستید.",
        parse_mode="Markdown"
    )
    return WAITING_RESET_CONFIRM  # همان مرحله را نگه می‌داریم اما با انتظار برای تأیید دوم


async def reset_bot_final(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """مرحله نهایی - اجرای ریست بات"""
    user_id = update.effective_user.id

    if user_id != ADMIN_ID:
        await update.message.reply_text("⛔ شما دسترسی ندارید!")
        return ConversationHandler.END

    text = update.message.text.strip()

    if text != "آره، ریست کن":
        await update.message.reply_text(
            "❌ عملیات ریست لغو شد.\n"
            "برای ریست مجدد، از دکمه «ریست بات» استفاده کنید."
        )
        return ConversationHandler.END

    # اجرای ریست
    try:
        # پاک کردن همه داده‌ها
        db.clear_all_students()

        # بستن و باز کردن مجدد دیتابیس برای اطمینان
        db.close()
        db._connect()
        db.create_tables()
        db.create_indexes()

        await update.message.reply_text(
            "✅ **بات با موفقیت ریست شد!**\n\n"
            "همه داده‌ها پاک شدند.\n"
            "برای شروع مجدد، روی دکمه «🚀 استارت» کلیک کنید.",
            parse_mode="Markdown",
            reply_markup=get_bottom_menu()
        )

        logger.info(f"🔄 بات توسط ادمین {user_id} ریست شد")

    except Exception as e:
        logger.error(f"❌ خطا در ریست بات: {e}")
        await update.message.reply_text(
            "⚠️ خطایی در ریست بات رخ داد. لطفاً دوباره تلاش کنید."
        )

    return ConversationHandler.END


async def cancel_reset(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """لغو فرآیند ریست بات"""
    await update.message.reply_text(
        "❌ عملیات ریست لغو شد.\n"
        "برای ریست مجدد، از دکمه «ریست بات» استفاده کنید."
    )
    return ConversationHandler.END


# ==================== هندلر دستور /reset ====================
async def reset_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """هندلر دستور /reset - شروع فرآیند ریست"""
    return await reset_bot_start(update, context)


# ==================== دریافت پیام‌ها (بهینه‌شده) ====================
async def receive_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """دریافت و پردازش پیام‌های متنی"""
    user_id = update.effective_user.id

    if user_id != ADMIN_ID:
        await update.message.reply_text("⛔ شما دسترسی ندارید!")
        return

    text = update.message.text

    # ===== دکمه‌های منوی پایین =====
    if text == "🚀 استارت":
        await start(update, context)
        return

    # بررسی وضعیت مکالمه
    action = context.user_data.get('action')
    if not action:
        return

    # پردازش نام‌ها
    names = [line.strip() for line in text.split('\n') if line.strip()]

    # محدودیت تعداد نام‌ها
    if len(names) > 500:
        await update.message.reply_text("⚠️ حداکثر ۵۰۰ نام مجاز است. لطفاً لیست را کوچکتر کنید.")
        return

    if not names:
        await update.message.reply_text("⚠️ لیست خالی است! لطفاً دوباره ارسال کنید.")
        return

    try:
        # ===== افزودن به لیست اصلی =====
        if action.startswith('add_to_all_'):
            month = action.replace('add_to_all_', '')
            added, duplicates = db.add_to_all_students(month, names)

            result = f"✅ **{len(added)}** نفر به لیست اصلی ماه {month} اضافه شدند.\n"
            if duplicates > 0:
                result += f"• تکراری‌ها: {duplicates} عدد نادیده گرفته شد"

            await update.message.reply_text(result, parse_mode="Markdown")
            context.user_data['action'] = None
            return ConversationHandler.END

        # ===== حذف از لیست اصلی =====
        elif action.startswith('remove_from_all_'):
            month = action.replace('remove_from_all_', '')
            removed, not_found = db.remove_all_students(month, names)

            result = ""
            if removed:
                result += f"✅ **{len(removed)}** نفر از لیست اصلی ماه {month} حذف شدند:\n"
                result += "━" * 20 + "\n"
                for name in removed[:20]:
                    result += f"• {name}\n"
                if len(removed) > 20:
                    result += f"• و {len(removed) - 20} نفر دیگر...\n"

            if not_found:
                result += f"\n⚠️ **{len(not_found)}** نفر در لیست اصلی پیدا نشدند:\n"
                result += "━" * 20 + "\n"
                for name in not_found[:20]:
                    result += f"• {name}\n"
                if len(not_found) > 20:
                    result += f"• و {len(not_found) - 20} نفر دیگر...\n"

            await update.message.reply_text(result, parse_mode="Markdown")
            context.user_data['action'] = None
            return ConversationHandler.END

        # ===== ثبت شهریه داده‌ها (جایگزینی) =====
        elif action.startswith('set_paid_'):
            month = action.replace('set_paid_', '')
            added, not_in_all, duplicates, added_to_all = db.add_paid_students(month, names)

            result = f"✅ **لیست شهریه داده‌ها - ماه {month} ثبت شد!**\n"
            result += f"• تعداد: {len(added)} نفر\n"
            if duplicates > 0:
                result += f"• تکراری‌ها: {duplicates} عدد نادیده گرفته شد\n"
            if not_in_all:
                result += f"\n✅ **{len(not_in_all)}** نفر در لیست اصلی وجود نداشتند اما به لیست اصلی اضافه شدند:\n"
                result += "━" * 20 + "\n"
                for name in not_in_all[:20]:
                    result += f"• {name}\n"
                if len(not_in_all) > 20:
                    result += f"• و {len(not_in_all) - 20} نفر دیگر...\n"
            if added_to_all:
                result += f"\n✅ **{len(added_to_all)}** نفر به لیست اصلی اضافه شدند."

            await update.message.reply_text(result, parse_mode="Markdown")
            context.user_data['action'] = None
            return ConversationHandler.END

        # ===== افزودن به شهریه داده‌ها =====
        elif action.startswith('add_to_paid_'):
            month = action.replace('add_to_paid_', '')
            added, not_in_all, duplicates, added_to_all = db.add_to_paid_students(month, names)

            result = f"✅ **{len(added)}** نفر به شهریه‌داده‌های ماه {month} اضافه شدند.\n"
            if duplicates > 0:
                result += f"• تکراری‌ها: {duplicates} عدد نادیده گرفته شد\n"
            if not_in_all:
                result += f"\n✅ **{len(not_in_all)}** نفر در لیست اصلی وجود نداشتند اما به لیست اصلی اضافه شدند:\n"
                result += "━" * 20 + "\n"
                for name in not_in_all[:20]:
                    result += f"• {name}\n"
                if len(not_in_all) > 20:
                    result += f"• و {len(not_in_all) - 20} نفر دیگر...\n"
            if added_to_all:
                result += f"\n✅ **{len(added_to_all)}** نفر به لیست اصلی اضافه شدند."

            await update.message.reply_text(result, parse_mode="Markdown")
            context.user_data['action'] = None
            return ConversationHandler.END

        # ===== حذف از شهریه داده‌ها =====
        elif action.startswith('remove_from_paid_'):
            month = action.replace('remove_from_paid_', '')
            removed, not_found = db.remove_paid_students(month, names)

            result = ""
            if removed:
                result += f"✅ **{len(removed)}** نفر از شهریه‌داده‌های ماه {month} حذف شدند:\n"
                result += "━" * 20 + "\n"
                for name in removed[:20]:
                    result += f"• {name}\n"
                if len(removed) > 20:
                    result += f"• و {len(removed) - 20} نفر دیگر...\n"

            if not_found:
                result += f"\n⚠️ **{len(not_found)}** نفر در شهریه‌داده‌ها پیدا نشدند:\n"
                result += "━" * 20 + "\n"
                for name in not_found[:20]:
                    result += f"• {name}\n"
                if len(not_found) > 20:
                    result += f"• و {len(not_found) - 20} نفر دیگر...\n"

            await update.message.reply_text(result, parse_mode="Markdown")
            context.user_data['action'] = None
            return ConversationHandler.END

    except Exception as e:
        logger.error(f"❌ خطا در receive_text: {e}\n{traceback.format_exc()}")
        await update.message.reply_text("⚠️ خطایی رخ داد. لطفاً دوباره تلاش کنید.")
        context.user_data['action'] = None
        return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """لغو عملیات جاری"""
    context.user_data['action'] = None
    await update.message.reply_text("❌ عملیات لغو شد.")
    return ConversationHandler.END


async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """مدیریت خطاهای کلی"""
    logger.error(f"❌ خطا: {context.error}\n{traceback.format_exc()}")

    if update and update.effective_user:
        user_id = update.effective_user.id
        if user_id == ADMIN_ID:
            await update.message.reply_text("⚠️ خطایی رخ داد. لطفاً دوباره تلاش کنید.")


# ==================== راه‌اندازی ====================
async def post_init(application: Application):
    """تنظیمات بعد از راه‌اندازی"""
    await set_bot_commands(application)


def main():
    """راه‌اندازی اصلی بات"""
    try:
        app = Application.builder().token(TOKEN).post_init(post_init).build()

        # ثبت هندلرها
        app.add_handler(CallbackQueryHandler(month_selection_handler, pattern="^(month_|back_to_months)"))

        # مکالمه افزودن به لیست اصلی
        app.add_handler(ConversationHandler(
            entry_points=[CallbackQueryHandler(button_handler, pattern="^add_to_all_")],
            states={WAITING_MAIN_LIST: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_text)]},
            fallbacks=[CommandHandler("cancel", cancel)],
            name="add_to_all"
        ))

        # مکالمه حذف از لیست اصلی
        app.add_handler(ConversationHandler(
            entry_points=[CallbackQueryHandler(button_handler, pattern="^remove_from_all_")],
            states={WAITING_REMOVE_ALL: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_text)]},
            fallbacks=[CommandHandler("cancel", cancel)],
            name="remove_from_all"
        ))

        # مکالمه شهریه داده‌ها
        app.add_handler(ConversationHandler(
            entry_points=[
                CallbackQueryHandler(button_handler, pattern="^set_paid_"),
                CallbackQueryHandler(button_handler, pattern="^add_to_paid_")
            ],
            states={WAITING_PAID_LIST: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_text)]},
            fallbacks=[CommandHandler("cancel", cancel)],
            name="paid"
        ))

        # مکالمه حذف از شهریه داده‌ها
        app.add_handler(ConversationHandler(
            entry_points=[CallbackQueryHandler(button_handler, pattern="^remove_from_paid_")],
            states={WAITING_REMOVE_PAID: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_text)]},
            fallbacks=[CommandHandler("cancel", cancel)],
            name="remove_from_paid"
        ))

        # دستور /reset
        app.add_handler(CommandHandler("reset", reset_command))

        # هندلرهای اصلی
        app.add_handler(CommandHandler("start", start))
        app.add_handler(CallbackQueryHandler(button_handler))
        app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, receive_text))

        # هندلر خطا
        app.add_error_handler(error_handler)

        logger.info("🤖 بات مدیریت باشگاه با موفقیت راه‌اندازی شد!")
        logger.info(f"👤 ادمین: {ADMIN_ID}")
        logger.info("📊 دیتابیس: club_bot.db")
        logger.info("📝 لاگ‌ها: bot.log")
        logger.info("📌 دکمه کیبورد: استارت")
        logger.info("📋 منوی کشویی: /start و /reset")
        logger.info("📋 دکمه کپی: داخل لیست هنرجویان")
        logger.info("📈 محدودیت نمایش: ۱۰۰۰۰ نفر")
        logger.info("📄 مدیریت پیام‌های طولانی: فعال (کیبورد در بخش آخر)")

        app.run_polling()

    except Exception as e:
        logger.critical(f"💥 خطای بحرانی در راه‌اندازی: {e}\n{traceback.format_exc()}")


if __name__ == "__main__":
    main()