# Cairo Daily Brief 🇪🇬

An automated, production-ready Python bot that delivers a personalized daily report every morning — covering prayer times, weather, gold prices, and currency exchange rates — directly to Telegram and WhatsApp.

---

## 🔍 System Purpose

Cairo Daily Brief eliminates the need to manually check multiple sources each morning. At a scheduled time, the system:

1. Fetches **prayer times & Hijri/Gregorian date** for Cairo (Aladhan API)
2. Retrieves **current weather** — temperature and conditions (Open-Meteo API)
3. Pulls **live gold prices** — 24K and 21K per gram in EGP (GoldAPI)
4. Fetches **currency exchange rates** — USD and SAR vs EGP (ExchangeRate API)
5. Calculates the **last third of the night** for Qiyam prayer
6. Sends a **formatted Arabic report** via Telegram bot and WhatsApp (CallMeBot)

---

## 🏗️ Architecture

```
GitHub Actions (Cron Scheduler)
        │
        ▼
   main.py (Python 3)
        │
        ├── Aladhan API      → Prayer Times + Hijri Date
        ├── Open-Meteo API   → Weather (no key required)
        ├── GoldAPI          → Gold Prices (EGP)
        ├── ExchangeRate API → USD / SAR rates
        │
        ├── Telegram Bot API → Telegram message delivery
        └── CallMeBot API    → WhatsApp message delivery
```

**Tech stack:**
- **Language:** Python 3
- **Scheduler:** GitHub Actions (`schedule: cron`)
- **HTTP client:** `requests` with per-call timeouts
- **Config:** Environment variables via `python-dotenv` / GitHub Secrets
- **Logging:** Python `logging` module (structured, timestamped)

---

## 🛡️ Production-Ready Resilience

This project is designed to **never silently fail**. A common pitfall in automation scripts is that one broken API call crashes the entire run — so no message is ever sent, and no error is recorded.

This system solves that with three layers of resilience:

### 1. Isolated Try-Except Blocks
Every API call is wrapped in its own `try/except Exception` block. Each function is fully independent — a failure in one has zero effect on the others.

### 2. Graceful Fallbacks
If any data source is unavailable, its section in the final message is replaced with a clear Arabic fallback text (`البيانات غير متاحة حالياً ⚠️`) rather than crashing or sending an incomplete/broken message.

| Data Source | On Failure |
|---|---|
| Prayer Times | Entire prayer block replaced with fallback; `last_third` calculation safely skipped |
| Weather | Temperature and description replaced with fallback |
| Gold Prices | Both 24K and 21K values replaced with fallback |
| Exchange Rates | USD and SAR values replaced with fallback |
| Telegram Send | Error logged; WhatsApp send still executes |
| WhatsApp Send | Error logged; does not affect Telegram |

### 3. Structured Logging
All errors and successes are recorded via Python's `logging` module with timestamps and severity levels — fully visible in the GitHub Actions run logs.

```
2025-07-15 08:00:01 [INFO]  Starting Cairo Daily Brief...
2025-07-15 08:00:03 [ERROR] Gold API failed: 429 Too Many Requests
2025-07-15 08:00:04 [INFO]  Telegram message sent successfully.
2025-07-15 08:00:05 [INFO]  WhatsApp message sent successfully.
2025-07-15 08:00:05 [INFO]  Cairo Daily Brief complete.
```

---

## ⚙️ Setup

### 1. Clone the repository
```bash
git clone https://github.com/YousefAutomates/cairo-daily-brief
cd cairo-daily-brief
pip install -r requirements.txt
```

### 2. Configure secrets
Create a `.env` file (for local runs) or add these as **GitHub Secrets** (for automation):

| Secret | Description |
|---|---|
| `TELEGRAM_BOT_TOKEN` | Your Telegram bot token from @BotFather |
| `TELEGRAM_CHAT_ID` | Your Telegram chat/channel ID |
| `CALLMEBOT_PHONE` | Phone number registered with CallMeBot |
| `CALLMEBOT_APIKEY` | Your CallMeBot API key |
| `GOLD_API_KEY` | Your key from goldapi.io |

### 3. Run locally
```bash
python main.py
```

### 4. Automate with GitHub Actions
The included workflow runs the script automatically via cron. Push to GitHub and configure your secrets under **Settings → Secrets and variables → Actions**.

---

## 📁 Project Structure

```
cairo-daily-brief/
├── main.py            # Core script — data fetching, formatting, delivery
├── requirements.txt   # Python dependencies
└── README.md
```

---

## 📄 License

MIT

---
---

# تقرير القاهرة اليومي 🇪🇬

بوت Python آلي ومتكامل يُرسل تقريرًا يوميًا مخصصًا في الصباح — يشمل مواقيت الصلاة، الطقس، أسعار الذهب، وأسعار العملات — مباشرةً إلى Telegram و WhatsApp.

---

## 🔍 الغرض من النظام

يُلغي "تقرير القاهرة اليومي" الحاجة إلى التحقق اليدوي من مصادر متعددة كل صباح. في الوقت المحدد، يقوم النظام بما يلي:

1. جلب **مواقيت الصلاة والتاريخ الهجري/الميلادي** للقاهرة (Aladhan API)
2. استرداد **حالة الطقس الحالية** — درجات الحرارة والحالة الجوية (Open-Meteo API)
3. جلب **أسعار الذهب الآنية** — عيار 24 و 21 بالجرام بالجنيه المصري (GoldAPI)
4. جلب **أسعار صرف العملات** — الدولار والريال السعودي مقابل الجنيه (ExchangeRate API)
5. حساب **الثلث الأخير من الليل** لصلاة القيام
6. إرسال **تقرير عربي منسّق** عبر بوت Telegram و WhatsApp (CallMeBot)

---

## 🏗️ المعمارية التقنية

```
GitHub Actions (جدولة بـ Cron)
        │
        ▼
   main.py (Python 3)
        │
        ├── Aladhan API      → مواقيت الصلاة + التاريخ الهجري
        ├── Open-Meteo API   → الطقس (بدون مفتاح API)
        ├── GoldAPI          → أسعار الذهب (جنيه مصري)
        ├── ExchangeRate API → أسعار الدولار والريال
        │
        ├── Telegram Bot API → إرسال رسالة Telegram
        └── CallMeBot API    → إرسال رسالة WhatsApp
```

**التقنيات المستخدمة:**
- **اللغة:** Python 3
- **الجدولة:** GitHub Actions (`schedule: cron`)
- **HTTP:** مكتبة `requests` مع مهلة زمنية لكل استدعاء
- **الإعدادات:** متغيرات بيئية عبر `python-dotenv` / GitHub Secrets
- **التسجيل:** وحدة `logging` في Python (منظّمة مع طوابع زمنية)

---

## 🛡️ المتانة والاستعداد للإنتاج

صُمِّم هذا المشروع لـ **عدم الفشل بصمت أبدًا**. المشكلة الشائعة في سكريبتات الأتمتة هي أن فشل استدعاء API واحد يُعطّل السكريبت بأكمله — فلا تُرسَل أي رسالة، ولا يُسجَّل أي خطأ.

يحل هذا النظام المشكلة بثلاث طبقات من الصلابة:

### 1. كتل Try-Except معزولة
كل استدعاء API مُغلَّف في كتلة `try/except Exception` مستقلة. كل دالة مستقلة تمامًا — فشل إحداها لا يؤثر على الأخريات.

### 2. قيم بديلة عند الفشل
إذا كان أي مصدر بيانات غير متاح، يُستبدل قسمه في الرسالة النهائية بنص عربي واضح (`البيانات غير متاحة حالياً ⚠️`) بدلًا من تعطّل السكريبت أو إرسال رسالة ناقصة.

| مصدر البيانات | عند الفشل |
|---|---|
| مواقيت الصلاة | يُستبدل القسم كاملًا؛ حساب الثلث الأخير يُتجاوز بأمان |
| الطقس | درجات الحرارة والحالة تُستبدل بنص بديل |
| أسعار الذهب | قيمتا العيار 24 و 21 تُستبدلان بنص بديل |
| أسعار العملات | قيم الدولار والريال تُستبدل بنص بديل |
| إرسال Telegram | يُسجَّل الخطأ؛ إرسال WhatsApp يستمر |
| إرسال WhatsApp | يُسجَّل الخطأ؛ لا يؤثر على Telegram |

### 3. تسجيل منظّم للأحداث
تُسجَّل جميع الأخطاء والنجاحات عبر وحدة `logging` في Python مع طوابع زمنية ومستويات خطورة — مرئية بالكامل في سجلات تشغيل GitHub Actions.

---

## ⚙️ الإعداد

### 1. استنساخ المستودع
```bash
git clone https://github.com/YousefAutomates/cairo-daily-brief
cd cairo-daily-brief
pip install -r requirements.txt
```

### 2. إعداد المتغيرات السرية
أنشئ ملف `.env` (للتشغيل المحلي) أو أضفها كـ **GitHub Secrets** (للأتمتة):

| المتغير | الوصف |
|---|---|
| `TELEGRAM_BOT_TOKEN` | توكن بوت Telegram من @BotFather |
| `TELEGRAM_CHAT_ID` | معرّف المحادثة أو القناة على Telegram |
| `CALLMEBOT_PHONE` | رقم الهاتف المسجل على CallMeBot |
| `CALLMEBOT_APIKEY` | مفتاح API الخاص بـ CallMeBot |
| `GOLD_API_KEY` | مفتاحك من goldapi.io |

### 3. التشغيل محليًا
```bash
python main.py
```

### 4. الأتمتة عبر GitHub Actions
يُشغِّل الـ workflow المضمّن السكريبت تلقائيًا بجدولة Cron. ادفع الكود إلى GitHub وأعدّ متغيراتك السرية من **Settings → Secrets and variables → Actions**.

---

## 📁 هيكل المشروع

```
cairo-daily-brief/
├── main.py            # السكريبت الأساسي — جلب البيانات، التنسيق، الإرسال
├── requirements.txt   # تبعيات Python
└── README.md
```

---

## 📄 الرخصة

MIT
