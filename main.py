import html
import json
import logging
import os
import re
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path

import pytz
import requests
from dotenv import load_dotenv

# تحميل المتغيرات السرية من ملف .env (أو من GitHub Secrets)
load_dotenv()

# ================= إعداد التسجيل (Logging) =================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

# ================= الإعدادات =================
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID   = os.getenv("TELEGRAM_CHAT_ID")
CALLMEBOT_PHONE    = os.getenv("CALLMEBOT_PHONE")
CALLMEBOT_APIKEY   = os.getenv("CALLMEBOT_APIKEY")
GOLD_API_KEY       = os.getenv("GOLD_API_KEY")

CAIRO_TZ    = pytz.timezone("Africa/Cairo")
PLACEHOLDER = "__"  # بديل أي قيمة تعذّر جلبها

# إعادة المحاولة: المحاولة الأولى + 3 محاولات إضافية، بانتظار 1 ثم 2 ثم 4 ثوانٍ
RETRY_STATUS_CODES = {429, 500, 502, 503, 504}
RETRY_DELAYS       = (1, 2, 4)
REQUEST_TIMEOUT    = 10

PRAYER_KEYS     = ("Fajr", "Sunrise", "Dhuhr", "Asr", "Maghrib", "Isha")
OUNCE_IN_GRAMS  = 31.1034768
LAST_PRICES_FILE = Path(__file__).resolve().parent / "last_prices.json"
PRICE_KEYS       = ("gold_24", "gold_21", "usd", "sar")


# ================= أدوات مساعدة =================
def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def describe_error(exc):
    """وصف آمن للخطأ دون تسريب الروابط (قد تحتوي على توكن أو مفتاح)."""
    if isinstance(exc, requests.RequestException):
        response = getattr(exc, "response", None)
        if response is not None:
            return f"{type(exc).__name__} (HTTP {response.status_code})"
        return type(exc).__name__
    return f"{type(exc).__name__}: {exc}"


def fetch_json(session, name, url, **kwargs):
    """
    طلب GET مع إعادة محاولة (3 مرات إضافية) عند Timeout أو انقطاع الشبكة
    أو أكواد 429/500/502/503/504. أي خطأ HTTP آخر (401/403/404...) لا يُعاد.
    """
    kwargs.setdefault("timeout", REQUEST_TIMEOUT)
    max_attempts = len(RETRY_DELAYS) + 1
    last_exc = None

    for attempt in range(1, max_attempts + 1):
        try:
            response = session.get(url, **kwargs)
            response.raise_for_status()
            return response.json()
        except requests.HTTPError as e:
            status = e.response.status_code if e.response is not None else None
            if status not in RETRY_STATUS_CODES:
                raise
            last_exc = e
        except (
            requests.Timeout,
            requests.ConnectionError,
            requests.exceptions.ChunkedEncodingError,
        ) as e:
            last_exc = e

        if attempt < max_attempts:
            delay = RETRY_DELAYS[attempt - 1]
            logger.warning(
                "%s: attempt %d/%d failed (%s) - retrying in %ds",
                name, attempt, max_attempts, describe_error(last_exc), delay,
            )
            time.sleep(delay)

    raise last_exc


def timed(fn, *args):
    """تشغيل دالة وتسجيل الزمن الذي استغرقته."""
    start = time.perf_counter()
    try:
        return fn(*args)
    finally:
        logger.info("%s finished in %.2fs", fn.__name__, time.perf_counter() - start)


def clean_time(value):
    """استخراج HH:MM فقط (بعض الردود تضيف مثل '(EET)')."""
    match = re.search(r"\d{1,2}:\d{2}", str(value))
    if not match:
        raise ValueError(f"Invalid time value: {value!r}")
    return match.group(0)


# ================= جلب البيانات =================
def _prayer_fallback():
    return {key: PLACEHOLDER for key in PRAYER_KEYS}, PLACEHOLDER, PLACEHOLDER, PLACEHOLDER


def get_prayer_and_date(session):
    """جلب مواعيد الصلاة والتاريخ الهجري والميلادي للقاهرة"""
    try:
        # تمرير تاريخ القاهرة صراحةً حتى لا يتأثر اليوم بتوقيت سيرفر GitHub (UTC)
        today = datetime.now(CAIRO_TZ).strftime("%d-%m-%Y")
        url = f"https://api.aladhan.com/v1/timingsByCity/{today}"
        params = {"city": "Cairo", "country": "Egypt", "method": 5}
        payload = fetch_json(session, "Aladhan", url, params=params)

        data           = payload["data"]
        raw_timings    = data["timings"]
        date_hijri     = data["date"]["hijri"]
        date_gregorian = data["date"]["gregorian"]

        timings       = {key: clean_time(raw_timings[key]) for key in PRAYER_KEYS}
        day_ar        = date_hijri["weekday"]["ar"]
        hijri_str     = f"{date_hijri['day']} {date_hijri['month']['ar']} {date_hijri['year']} هـ"
        gregorian_str = f"{date_gregorian['weekday']['en']}, {date_gregorian['day']} {date_gregorian['month']['en']}"
        return timings, day_ar, hijri_str, gregorian_str
    except Exception as e:
        logger.error("Prayer/date API failed: %s", describe_error(e))
        return _prayer_fallback()


def calculate_last_third(maghrib_str, fajr_str):
    """حساب بداية الثلث الأخير من الليل"""
    if PLACEHOLDER in (maghrib_str, fajr_str):
        return PLACEHOLDER
    try:
        base         = datetime(2000, 1, 1)  # التاريخ غير مهم، المهم الفرق بين الوقتين
        maghrib_time = datetime.strptime(maghrib_str, "%H:%M").replace(year=base.year, month=base.month, day=base.day)
        fajr_time    = datetime.strptime(fajr_str, "%H:%M").replace(year=base.year, month=base.month, day=base.day)

        # الفجر في اليوم التالي
        fajr_time += timedelta(days=1)

        night_duration   = fajr_time - maghrib_time
        last_third_start = maghrib_time + (night_duration * 2 / 3)

        suffix = "ص" if last_third_start.hour < 12 else "م"
        hour12 = last_third_start.hour % 12 or 12
        return f"{hour12:02d}:{last_third_start.minute:02d} {suffix}"
    except Exception as e:
        logger.error("Last-third calculation failed: %s", describe_error(e))
        return PLACEHOLDER


def describe_weather(code):
    if code in (0, 1):
        return "مشمس/صافي ☀️"
    if code == 2:
        return "غائم جزئياً ⛅"
    if code == 3:
        return "غائم ☁️"
    if code in (45, 48):
        return "ضباب 🌫️"
    if code is not None and 95 <= code <= 99:
        return "عاصفة رعدية ⛈️"
    if code is not None and (51 <= code <= 67 or 80 <= code <= 82):
        return "ممطر 🌧️"
    return "غائم جزئياً ⛅"


def get_weather(session):
    """جلب حالة الطقس للقاهرة (بدون مفتاح API)"""
    try:
        params = {
            "latitude": 30.0626,
            "longitude": 31.2497,
            "daily": "weathercode,temperature_2m_max,temperature_2m_min",
            "timezone": "Africa/Cairo",
        }
        payload = fetch_json(session, "Open-Meteo", "https://api.open-meteo.com/v1/forecast", params=params)
        daily        = payload["daily"]
        max_temp     = daily["temperature_2m_max"][0]
        min_temp     = daily["temperature_2m_min"][0]
        weather_code = daily["weathercode"][0]
        if max_temp is None or min_temp is None:
            raise ValueError("Temperature values missing")
        return max_temp, min_temp, describe_weather(weather_code)
    except Exception as e:
        logger.error("Weather API failed: %s", describe_error(e))
        return PLACEHOLDER, PLACEHOLDER, PLACEHOLDER


def get_gold_prices(session):
    """جلب أسعار الذهب في مصر (باستخدام GoldAPI)"""
    if not GOLD_API_KEY:
        logger.warning("GOLD_API_KEY is not set - skipping gold prices.")
        return PLACEHOLDER, PLACEHOLDER
    try:
        headers = {"x-access-token": GOLD_API_KEY, "Content-Type": "application/json"}
        data = fetch_json(session, "GoldAPI", "https://www.goldapi.io/api/XAU/EGP", headers=headers)

        price_24k = data.get("price_gram_24k")
        if not is_number(price_24k) or price_24k <= 0:
            price_24k = float(data["price"]) / OUNCE_IN_GRAMS
        price_21k = data.get("price_gram_21k")
        if not is_number(price_21k) or price_21k <= 0:
            price_21k = price_24k * (21 / 24)

        return round(price_24k, 2), round(price_21k, 2)
    except Exception as e:
        logger.error("Gold API failed: %s", describe_error(e))
        return PLACEHOLDER, PLACEHOLDER


def get_exchange_rates(session):
    """جلب أسعار العملات (دولار وريال سعودي) مقابل الجنيه"""
    try:
        data = fetch_json(session, "ExchangeRate", "https://api.exchangerate-api.com/v4/latest/USD")
        usd_to_egp = float(data["rates"]["EGP"])
        usd_to_sar = float(data["rates"]["SAR"])
        sar_to_egp = usd_to_egp / usd_to_sar
        return round(usd_to_egp, 2), round(sar_to_egp, 2)
    except Exception as e:
        logger.error("Exchange rate API failed: %s", describe_error(e))
        return PLACEHOLDER, PLACEHOLDER


def _result(future, fallback, name):
    """حماية إضافية: أي استثناء غير متوقع لا يوقف باقي السكربت."""
    try:
        return future.result()
    except Exception as e:
        logger.error("%s crashed unexpectedly: %s", name, describe_error(e))
        return fallback


# ================= مقارنة الأسعار =================
def load_last_prices():
    try:
        with open(LAST_PRICES_FILE, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as e:
        logger.warning("Could not read last_prices.json: %s", describe_error(e))
        return {}
    if not isinstance(data, dict):
        return {}
    return {k: v for k, v in data.items() if k in PRICE_KEYS and is_number(v)}


def save_last_prices(old_prices, current_prices):
    """حفظ القيم الناجحة فقط؛ القيمة __ لا تستبدل أي سعر محفوظ."""
    merged = dict(old_prices)
    for key, value in current_prices.items():
        if key in PRICE_KEYS and is_number(value):
            merged[key] = value
    if merged == old_prices:
        return
    try:
        tmp = LAST_PRICES_FILE.with_suffix(".json.tmp")
        tmp.write_text(
            json.dumps(merged, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        os.replace(tmp, LAST_PRICES_FILE)
        logger.info("last_prices.json updated.")
    except OSError as e:
        logger.error("Could not save last_prices.json: %s", describe_error(e))


def format_price(value):
    return f"{value:.2f}" if is_number(value) else PLACEHOLDER


def format_delta(current, previous):
    """يرجع نص الفرق، أو نصاً فارغاً إذا لا توجد مقارنة صحيحة."""
    if not is_number(current) or not is_number(previous):
        return ""
    diff = round(current - previous, 2)
    if diff > 0:
        return f" (▲ +{diff:.2f})"
    if diff < 0:
        return f" (▼ -{abs(diff):.2f})"
    return " (➖ 0.00)"


# ================= الإرسال (بدون إعادة محاولة) =================
def send_telegram(session, message):
    """إرسال رسالة تليجرام"""
    try:
        url     = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        payload = {
            "chat_id": TELEGRAM_CHAT_ID,
            "text": html.escape(message, quote=False),
            "parse_mode": "HTML",
        }
        response = session.post(url, data=payload, timeout=15)
        response.raise_for_status()
        logger.info("Telegram message sent successfully.")
        return True
    except requests.HTTPError as e:
        detail = ""
        try:
            detail = f" - {e.response.json().get('description', '')}"
        except Exception:
            pass
        logger.error("Telegram send failed: %s%s", describe_error(e), detail)
    except Exception as e:
        logger.error("Telegram send failed: %s", describe_error(e))
    return False


def send_whatsapp(session, message):
    """إرسال رسالة واتساب عبر CallMeBot"""
    try:
        url = (
            "https://api.callmebot.com/whatsapp.php"
            f"?phone={urllib.parse.quote(CALLMEBOT_PHONE, safe='')}"
            f"&text={urllib.parse.quote(message, safe='')}"
            f"&apikey={urllib.parse.quote(CALLMEBOT_APIKEY, safe='')}"
        )
        response = session.get(url, timeout=15)
        response.raise_for_status()
        logger.info("WhatsApp message sent successfully.")
        return True
    except Exception as e:
        logger.error("WhatsApp send failed: %s", describe_error(e))
        return False


# ================= البرنامج الرئيسي =================
def main():
    total_start = time.perf_counter()
    logger.info("Starting Cairo Daily Brief...")

    with requests.Session() as session:
        session.headers.update({"User-Agent": "cairo-daily-brief/2.0"})

        # ── جلب البيانات بالتوازي ─────────────────────────────
        fetch_start = time.perf_counter()
        with ThreadPoolExecutor(max_workers=4) as executor:
            f_prayer  = executor.submit(timed, get_prayer_and_date, session)
            f_weather = executor.submit(timed, get_weather, session)
            f_gold    = executor.submit(timed, get_gold_prices, session)
            f_fx      = executor.submit(timed, get_exchange_rates, session)

            timings, day_ar, hijri_str, gregorian_str = _result(f_prayer, _prayer_fallback(), "get_prayer_and_date")
            max_temp, min_temp, weather_desc = _result(
                f_weather, (PLACEHOLDER, PLACEHOLDER, PLACEHOLDER), "get_weather"
            )
            gold_24, gold_21 = _result(f_gold, (PLACEHOLDER, PLACEHOLDER), "get_gold_prices")
            usd, sar         = _result(f_fx, (PLACEHOLDER, PLACEHOLDER), "get_exchange_rates")
        logger.info("All data fetched in %.2fs (parallel).", time.perf_counter() - fetch_start)

        # ── مقارنة الأسعار بآخر تشغيل ─────────────────────────
        current_prices = {"gold_24": gold_24, "gold_21": gold_21, "usd": usd, "sar": sar}
        last_prices    = load_last_prices()
        delta          = {key: format_delta(current_prices[key], last_prices.get(key)) for key in PRICE_KEYS}

        # ── تنسيق الرسالة ─────────────────────────────────────
        last_third = calculate_last_third(timings["Maghrib"], timings["Fajr"])
        prayer_block = f"""🕋 مواقيت الصلاة (بتوقيت القاهرة):
• الفجر: {timings['Fajr']}
• الشروق: {timings['Sunrise']}
• الظهر: {timings['Dhuhr']}
• العصر: {timings['Asr']}
• المغرب: {timings['Maghrib']}
• العشاء: {timings['Isha']}
✨ الثلث الأخير من الليل يبدأ اليوم الساعة: {last_third}"""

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
• عيار 24: {format_price(gold_24)} ج.م{delta['gold_24']}
• عيار 21: {format_price(gold_21)} ج.م{delta['gold_21']}
━━━━━━━━━━
💵 أسعار العملات:
• الدولار 🇺🇸: {format_price(usd)} ج.م{delta['usd']}
• الريال 🇸🇦: {format_price(sar)} ج.م{delta['sar']}
""".strip()

        # حفظ الأسعار الناجحة فقط (بعد حساب الفروقات)
        save_last_prices(last_prices, current_prices)

        # ── الإرسال بالتوازي ──────────────────────────────────
        senders = []
        if TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID:
            senders.append(send_telegram)
        else:
            logger.warning("Telegram credentials missing - skipping Telegram.")
        if CALLMEBOT_PHONE and CALLMEBOT_APIKEY:
            senders.append(send_whatsapp)
        else:
            logger.warning("CallMeBot credentials missing - skipping WhatsApp.")

        if senders:
            send_start = time.perf_counter()
            with ThreadPoolExecutor(max_workers=2) as executor:
                futures = [executor.submit(sender, session, message) for sender in senders]
                for future in futures:
                    future.result()  # دوال الإرسال تلتقط أخطاءها بنفسها
            logger.info("Messages sent in %.2fs (parallel).", time.perf_counter() - send_start)

    logger.info("Cairo Daily Brief complete.")
    logger.info("Total execution time: %.2fs", time.perf_counter() - total_start)


if __name__ == "__main__":
    main()
