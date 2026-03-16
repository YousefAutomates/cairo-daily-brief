import os
import requests
from datetime import datetime, timedelta
import pytz
from dotenv import load_dotenv

# تحميل المتغيرات السرية من ملف .env (أو من GitHub Secrets)
load_dotenv()

# ================= إعدادات واجهات برمجة التطبيقات (APIs) =================
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
CALLMEBOT_PHONE = os.getenv("CALLMEBOT_PHONE")
CALLMEBOT_APIKEY = os.getenv("CALLMEBOT_APIKEY")
GOLD_API_KEY = os.getenv("GOLD_API_KEY")

CAIRO_TZ = pytz.timezone('Africa/Cairo')

def get_prayer_and_date():
    """جلب مواعيد الصلاة والتاريخ الهجري والميلادي للقاهرة"""
    url = "http://api.aladhan.com/v1/timingsByCity"
    params = {"city": "Cairo", "country": "Egypt", "method": 5} # 5: الهيئة العامة للمساحة المصرية
    response = requests.get(url, params=params).json()
    
    data = response['data']
    timings = data['timings']
    date_hijri = data['date']['hijri']
    date_gregorian = data['date']['gregorian']
    
    # تنسيق التاريخ
    day_ar = date_hijri['weekday']['ar']
    hijri_str = f"{date_hijri['day']} {date_hijri['month']['ar']} {date_hijri['year']} هـ"
    gregorian_str = f"{date_gregorian['day']} {date_gregorian['month']['en']} {date_gregorian['year']} م"
    
    return timings, day_ar, hijri_str, gregorian_str

def calculate_last_third(maghrib_str, fajr_str):
    """حساب الثلث الأخير من الليل"""
    now = datetime.now(CAIRO_TZ)
    maghrib_time = datetime.strptime(maghrib_str, "%H:%M").replace(year=now.year, month=now.month, day=now.day)
    fajr_time = datetime.strptime(fajr_str, "%H:%M").replace(year=now.year, month=now.month, day=now.day)
    
    # الفجر في اليوم التالي
    fajr_time = fajr_time + timedelta(days=1)
    
    # حساب طول الليل
    night_duration = fajr_time - maghrib_time
    one_third = night_duration / 3
    
    # بداية الثلث الأخير = المغرب + ثلثي الليل
    last_third_start = maghrib_time + (one_third * 2)
    return last_third_start.strftime("%I:%M %p")

def get_weather():
    """جلب حالة الطقس للقاهرة (بدون مفتاح API)"""
    # إحداثيات القاهرة
    url = "https://api.open-meteo.com/v1/forecast?latitude=30.0626&longitude=31.2497&daily=weathercode,temperature_2m_max,temperature_2m_min&timezone=Africa%2FCairo"
    response = requests.get(url).json()
    
    max_temp = response['daily']['temperature_2m_max'][0]
    min_temp = response['daily']['temperature_2m_min'][0]
    weather_code = response['daily']['weathercode'][0]
    
    # ترجمة مبسطة لحالة الطقس
    weather_desc = "مشمس/صافي ☀️" if weather_code <= 3 else "غائم جزئياً ⛅" if weather_code <= 48 else "ممطر 🌧️"
    
    return max_temp, min_temp, weather_desc

def get_gold_prices():
    """جلب أسعار الذهب في مصر (باستخدام GoldAPI المجاني)"""
    headers = {"x-access-token": GOLD_API_KEY, "Content-Type": "application/json"}
    try:
        url = "https://www.goldapi.io/api/XAU/EGP"
        response = requests.get(url, headers=headers).json()
        price_per_ounce = response['price']
        
        # الأونصة = 31.1034768 جرام
        price_24k = price_per_ounce / 31.1034768
        price_21k = price_24k * (21 / 24)
        
        return round(price_24k, 2), round(price_21k, 2)
    except:
        return "غير متاح", "غير متاح"

def get_exchange_rates():
    """جلب أسعار العملات (دولار وريال سعودي) مقابل الجنيه"""
    url = "https://api.exchangerate-api.com/v4/latest/USD"
    response = requests.get(url).json()
    
    usd_to_egp = response['rates']['EGP']
    usd_to_sar = response['rates']['SAR']
    sar_to_egp = usd_to_egp / usd_to_sar
    
    return round(usd_to_egp, 2), round(sar_to_egp, 2)

def send_telegram(message):
    """إرسال رسالة تليجرام"""
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {"chat_id": TELEGRAM_CHAT_ID, "text": message, "parse_mode": "HTML"}
    requests.post(url, data=payload)

def send_whatsapp(message):
    """إرسال رسالة واتساب عبر CallMeBot"""
    import urllib.parse
    encoded_message = urllib.parse.quote(message)
    url = f"https://api.callmebot.com/whatsapp.php?phone={CALLMEBOT_PHONE}&text={encoded_message}&apikey={CALLMEBOT_APIKEY}"
    requests.get(url)

def main():
    # تجميع البيانات
    timings, day_ar, hijri_str, gregorian_str = get_prayer_and_date()
    last_third = calculate_last_third(timings['Maghrib'], timings['Fajr'])
    max_temp, min_temp, weather_desc = get_weather()
    gold_24, gold_21 = get_gold_prices()
    usd, sar = get_exchange_rates()
    
    # تنسيق الرسالة
    message = f"""
بِسْمِ اللَّهِ الرَّحْمَنِ الرَّحِيمِ 🌿
تقرير اليوم: {day_ar}
📅 هجري: {hijri_str}
🗓️ ميلادي: {gregorian_str}
━━━━━━━━━━━━━━━━━━
🕋 مواقيت الصلاة (بتوقيت القاهرة):
• الفجر: {timings['Fajr']}
• الشروق: {timings['Sunrise']}
• الظهر: {timings['Dhuhr']}
• العصر: {timings['Asr']}
• المغرب: {timings['Maghrib']}
• العشاء: {timings['Isha']}

✨ الثلث الأخير من الليل يبدأ اليوم الساعة: {last_third}
━━━━━━━━━━━━━━━━━━
🌤️ حالة الطقس (القاهرة):
• الحالة: {weather_desc}
• العظمى: {max_temp}°C | الصغرى: {min_temp}°C
━━━━━━━━━━━━━━━━━━
💰 أسعار الذهب (جرام/مصر):
• عيار 24: {gold_24} ج.م
• عيار 21: {gold_21} ج.م
━━━━━━━━━━━━━━━━━━
💵 أسعار العملات:
• الدولار 🇺🇸: {usd} ج.م
• الريال 🇸🇦: {sar} ج.م
"""
    
    # الإرسال
    if TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID:
        send_telegram(message)
    if CALLMEBOT_PHONE and CALLMEBOT_APIKEY:
        send_whatsapp(message)

if __name__ == "__main__":
    main()
