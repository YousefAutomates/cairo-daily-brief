import os
import logging
import requests
import urllib.parse
from datetime import datetime, timedelta
import pytz
from dotenv import load_dotenv

# تحميل المتغيرات السرية من ملف .env (أو من GitHub Secrets)
load_dotenv()

# ================= إعداد التسجيل (Logging) =================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)

# ================= إعدادات واجهات برمجة التطبيقات (APIs) =================
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID   = os.getenv("TELEGRAM_CHAT_ID")
CALLMEBOT_PHONE    = os.getenv("CALLMEBOT_PHONE")
CALLMEBOT_APIKEY   = os.getenv("CALLMEBOT_APIKEY")
GOLD_API_KEY       = os.getenv("GOLD_API_KEY")

CAIRO_TZ    = pytz.timezone('Africa/Cairo')
UNAVAILABLE = "البيانات غير متاحة حالياً ⚠️"


def get_prayer_and_date():
    """جلب مواعيد الصلاة والتاريخ الهجري والميلادي للقاهرة"""
    try:
        url = "http://api.aladhan.com/v1/timingsByCity"
        params = {"city": "Cairo", "country": "Egypt", "method": 5}
        response = requests.get(url, params=params, timeout=10).json()

        data           = response['data']
        timings        = data['timings']
        date_hijri     = data['date']['hijri']
        date_gregorian = data['date']['gregorian']

        day_ar        = date_hijri['weekday']['ar']
        hijri_str     = f"{date_hijri['day']} {date_hijri['month']['ar']} {date_hijri['year']} هـ"
        gregorian_str = f"{date_gregorian['weekday']['en']}, {date_gregorian['day']} {date_gregorian['month']['en']}"

        return timings, day_ar, hijri_str, gregorian_str
    except Exception as e:
        logger.error(f"Prayer/date API failed: {e}")
        return None, None, None, None


def calculate_last_third(maghrib_str, fajr_str):
    """حساب الثلث الأخير من الليل"""
    try:
        now          = datetime.now(CAIRO_TZ)
        maghrib_time = datetime.strptime(maghrib_str, "%H:%M").replace(year=now.year, month=now.month, day=now.day)
        fajr_time    = datetime.strptime(fajr_str,    "%H:%M").replace(year=now.year, month=now.month, day=now.day)

        # الفجر في اليوم التالي
        fajr_time += timedelta(days=1)

        night_duration   = fajr_time - maghrib_time
        last_third_start = maghrib_time + (night_duration / 3 * 2)
        return last_third_start.strftime("%I:%M %p")
    except Exception as e:
        logger.error(f"Last-third calculation failed: {e}")
        return UNAVAILABLE


def get_weather():
    """جلب حالة الطقس للقاهرة (بدون مفتاح API)"""
    try:
        url      = "https://api.open-meteo.com/v1/forecast?latitude=30.0626&longitude=31.2497&daily=weathercode,temperature_2m_max,temperature_2m_min&timezone=Africa%2FCairo"
        response = requests.get(url, timeout=10).json()

        max_temp     = response['daily']['temperature_2m_max'][0]
        min_temp     = response['daily']['temperature_2m_min'][0]
        weather_code = response['daily']['weathercode'][0]

        weather_desc = (
            "مشمس/صافي ☀️"      if weather_code <= 3  else
            "غائم جزئياً ⛅"    if weather_code <= 48 else
            "ممطر 🌧️"
        )
        return max_temp, min_temp, weather_desc
    except Exception as e:
        logger.error(f"Weather API failed: {e}")
        return "—", "—", UNAVAILABLE


def get_gold_prices():
    """جلب أسعار الذهب في مصر (باستخدام GoldAPI)"""
    try:
        headers  = {"x-access-token": GOLD_API_KEY, "Content-Type": "application/json"}
        response = requests.get("https://www.goldapi.io/api/XAU/EGP", headers=headers, timeout=10).json()

        price_per_ounce = response['price']
        # الأونصة = 31.1034768 جرام
        price_24k = price_per_ounce / 31.1034768
        price_21k = price_24k * (21 / 24)

        return round(price_24k, 2), round(price_21k, 2)
    except Exception as e:
        logger.error(f"Gold API failed: {e}")
        return UNAVAILABLE, UNAVAILABLE


def get_exchange_rates():
    """جلب أسعار العملات (دولار وريال سعودي) مقابل الجنيه"""
    try:
        response   = requests.get("https://api.exchangerate-api.com/v4/latest/USD", timeout=10).json()
        usd_to_egp = response['rates']['EGP']
        usd_to_sar = response['rates']['SAR']
        sar_to_egp = usd_to_egp / usd_to_sar

        return round(usd_to_egp, 2), round(sar_to_egp, 2)
    except Exception as e:
        logger.error(f"Exchange rate API failed: {e}")
        return UNAVAILABLE, UNAVAILABLE


def send_telegram(message):
    """إرسال رسالة تليجرام"""
    try:
        url     = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        payload = {"chat_id": TELEGRAM_CHAT_ID, "text": message, "parse_mode": "HTML"}
        requests.post(url, data=payload, timeout=15)
        logger.info("Telegram message sent successfully.")
    except Exception as e:
        logger.error(f"Telegram send failed: {e}")


def send_whatsapp(message):
    """إرسال رسالة واتساب عبر CallMeBot"""
    try:
        encoded = urllib.parse.quote(message)
        url     = f"https://api.callmebot.com/whatsapp.php?phone={CALLMEBOT_PHONE}&text={encoded}&apikey={CALLMEBOT_APIKEY}"
        requests.get(url, timeout=15)
        logger.info("WhatsApp message sent successfully.")
    except Exception as e:
        logger.error(f"WhatsApp send failed: {e}")


def main():
    logger.info("Starting Cairo Daily Brief...")

    # ── جلب البيانات ──────────────────────────────────────────
    timings, day_ar, hijri_str, gregorian_str = get_prayer_and_date()

    # بناء قسم الصلاة — فقط إذا كانت البيانات متاحة
    if timings:
        last_third   = calculate_last_third(timings['Maghrib'], timings['Fajr'])
        prayer_block = f"""🕋 مواقيت الصلاة (بتوقيت القاهرة):
• الفجر: {timings['Fajr']}
• الشروق: {timings['Sunrise']}
• الظهر: {timings['Dhuhr']}
• العصر: {timings['Asr']}
• المغرب: {timings['Maghrib']}
• العشاء: {timings['Isha']}

✨ الثلث الأخير من الليل يبدأ اليوم الساعة: {last_third}"""
    else:
        day_ar        = UNAVAILABLE
        hijri_str     = UNAVAILABLE
        gregorian_str = UNAVAILABLE
        prayer_block  = f"🕋 مواقيت الصلاة: {UNAVAILABLE}"

    max_temp, min_temp, weather_desc = get_weather()
    gold_24, gold_21                 = get_gold_prices()
    usd, sar                         = get_exchange_rates()

    # ── تنسيق الرسالة ─────────────────────────────────────────
    message = f"""
تقرير اليوم: {day_ar}
📅 هجري: {hijri_str}
🗓️ ميلادي: {gregorian_str}
━━━━━━━━━━
{prayer_block}
━━━━━━━━━━
🌤️ حالة الطقس (القاهرة):
• الحالة: {weather_desc}
• العظمى: {max_temp}°C | الصغرى: {min_temp}°C
━━━━━━━━━━
💰 أسعار الذهب (جرام/مصر):
• عيار 24: {gold_24} ج.م
• عيار 21: {gold_21} ج.م
━━━━━━━━━━
💵 أسعار العملات:
• الدولار 🇺🇸: {usd} ج.م
• الريال 🇸🇦: {sar} ج.م
"""

    # ── الإرسال ───────────────────────────────────────────────
    if TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID:
        send_telegram(message)
    if CALLMEBOT_PHONE and CALLMEBOT_APIKEY:
        send_whatsapp(message)

    logger.info("Cairo Daily Brief complete.")


if __name__ == "__main__":
    main()
