<a id="english"></a>

<div align="center">

# Cairo Daily Brief 🇪🇬

**A production-minded automation that delivers a daily Arabic report for Cairo to Telegram and WhatsApp.**
Prayer times · Weather · Gold prices · Exchange rates · Price-change tracking

[![Python](https://img.shields.io/badge/Python-3.10-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![GitHub Actions](https://img.shields.io/badge/GitHub%20Actions-workflow__dispatch-2088FF?logo=githubactions&logoColor=white)](https://github.com/YousefAutomates/cairo-daily-brief/actions)
[![Scheduler](https://img.shields.io/badge/Scheduler-cron--job.org-0A7B83)](#exact-scheduling-with-cron-joborg)
[![Telegram](https://img.shields.io/badge/Delivery-Telegram-26A5E4?logo=telegram&logoColor=white)](#what-it-does)
[![WhatsApp](https://img.shields.io/badge/Delivery-WhatsApp-25D366?logo=whatsapp&logoColor=white)](#what-it-does)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](#license)

[🌐 Portfolio (English)](https://yousefautomates.pages.dev/en) · [🌐 الموقع بالعربية](https://yousefautomates.pages.dev/) · [🇸🇦 النسخة العربية](#arabic)

</div>

---

## Built by

<table>
  <tr>
    <td>

**Eng. Youssef El-Sherbiny**
**Automation & AI Solutions Engineer**

- Designing custom automation systems for every business
- Seamlessly connecting tools and platforms
- AI solutions that understand and respond to customers
- Real-time reports and alerts to track performance
- Ongoing technical support after delivery

🌐 **Portfolio (English):** [yousefautomates.pages.dev/en](https://yousefautomates.pages.dev/en)
🌐 **Portfolio (Arabic):** [yousefautomates.pages.dev](https://yousefautomates.pages.dev/)

   </td>
  </tr>
</table>

> This repository is a working example of that approach: a scheduled, reliable system that connects several external services and delivers a clear report, with failures handled gracefully.

---

## Contents

- [At a Glance](#at-a-glance)
- [What It Does](#what-it-does)
- [Sample Report](#sample-report)
- [Architecture](#architecture)
- [Engineering Highlights](#engineering-highlights)
- [Project Structure](#project-structure)
- [Setup and Running the Script](#setup-and-running-the-script)
- [Exact Scheduling with cron-job.org](#exact-scheduling-with-cron-joborg)
- [Reading the Run Logs](#reading-the-run-logs)
- [Troubleshooting](#troubleshooting)
- [Known Limitations](#known-limitations)
- [Contact and Portfolio](#contact-and-portfolio)
- [License](#license)

---

## At a Glance

| | |
|---|---|
| **Trigger** | `workflow_dispatch`, called by **cron-job.org** on the `Africa/Cairo` timezone |
| **Data sources** | Aladhan, Open-Meteo, GoldAPI, ExchangeRate API |
| **Delivery** | Telegram Bot API and WhatsApp (CallMeBot) |
| **Concurrency** | 4 parallel fetch workers, 2 parallel send workers, one shared `requests.Session` |
| **Reliability** | First attempt + 3 retries (1s, 2s, 4s) on transient errors; `__` fallback per value |
| **State** | `last_prices.json` committed by the workflow only when it changes |
| **Observability** | Per-function timing and total runtime via `time.perf_counter()` |
| **Secrets** | 5 environment variables / GitHub Secrets, never logged |

---

## What It Does

Each run performs these steps:

1. Fetches **prayer times and Hijri/Gregorian dates** for Cairo ([Aladhan API](https://aladhan.com/prayer-times-api), method 5).
2. Fetches **today's weather** (max/min temperature and condition) from [Open-Meteo](https://open-meteo.com/), with no API key.
3. Fetches **gold prices in EGP per gram** (24K and 21K) from [GoldAPI](https://www.goldapi.io/).
4. Fetches **USD and SAR rates** against EGP from [ExchangeRate API](https://www.exchangerate-api.com/).
5. Calculates the **start of the last third of the night** (from Maghrib to the next day's Fajr).
6. **Compares each price with the last successful run** and shows the difference beside it.
7. Sends the formatted Arabic report to **Telegram** and **WhatsApp** in parallel.
8. Commits `last_prices.json` back to the repo **only if it actually changed**.

---

## Sample Report

The message is in Arabic. `X.XX`, `XX` and `HH:MM` below are placeholders, not real data.

```text
تقرير اليوم: <اسم اليوم>
📅 هجري: <اليوم> <الشهر> <السنة> هـ
🗓️ ميلادي: <weekday>, <day> <month>
━━━━━━━━━━
🕋 مواقيت الصلاة (بتوقيت القاهرة):
• الفجر: HH:MM
• الشروق: HH:MM
• الظهر: HH:MM
• العصر: HH:MM
• المغرب: HH:MM
• العشاء: HH:MM
✨ الثلث الأخير من الليل يبدأ اليوم الساعة: HH:MM ص
━━━━━━━━━━
🌤️ حالة الطقس (القاهرة):
• الحالة: مشمس/صافي ☀️
• العظمى: XX°C | الصغرى: XX°C
━━━━━━━━━━
💰 أسعار الذهب (جرام/مصر):
• عيار 24: X.XX ج.م (▲ +X.XX)
• عيار 21: X.XX ج.م (▼ -X.XX)
━━━━━━━━━━
💵 أسعار العملات:
• الدولار 🇺🇸: X.XX ج.م (➖ 0.00)
• الريال 🇸🇦: X.XX ج.م (▲ +X.XX)
```

Any value that could not be fetched is shown as `__`, and the rest of the report is still sent.

---

## Architecture

```text
 cron-job.org  (schedule set in the Africa/Cairo timezone)
      │
      │  HTTP POST  →  GitHub REST API  (workflow_dispatch)
      ▼
 GitHub Actions  ·  concurrency lock  ·  timeout 10 min
      │   checkout@v5 → setup-python@v6 (pip cache) → pip install
      ▼
 main.py
      │
      │   ┌─ ThreadPoolExecutor(max_workers=4) ── shared requests.Session ─┐
      ├──►│  Aladhan API       → prayer times + Hijri/Gregorian date       │
      │   │  Open-Meteo API    → weather                                   │
      │   │  GoldAPI           → 24K / 21K gold price (EGP/gram)           │
      │   │  ExchangeRate API  → USD / SAR vs EGP                          │
      │   └─ each call: fetch_json() → retry 1s / 2s / 4s on transient errors
      │
      ├── compare with last_prices.json  →  ▲ / ▼ / ➖ deltas
      ├── build the Arabic message
      │
      │   ┌─ ThreadPoolExecutor(max_workers=2) ── no automatic retry ──────┐
      ├──►│  Telegram Bot API  → Telegram message                          │
      │   │  CallMeBot API     → WhatsApp message                          │
      │   └────────────────────────────────────────────────────────────────┘
      ▼
 save last_prices.json (successful numeric values only, atomic write)
      ▼
 workflow step: git add / commit / push  (only if the file changed)
```

**Tech stack**

| Area | Choice |
|---|---|
| Language | Python 3.10 (as used in the workflow) |
| HTTP | `requests` with a shared `Session` and per-call timeouts |
| Concurrency | `concurrent.futures.ThreadPoolExecutor` |
| Time zones | `pytz` (`Africa/Cairo`) |
| Config | Environment variables via `python-dotenv` locally and GitHub Secrets in CI |
| Scheduling | `cron-job.org` → GitHub `workflow_dispatch` |
| CI | GitHub Actions (`actions/checkout@v5`, `actions/setup-python@v6`, `cache: 'pip'`) |
| Logging | Python `logging` with timestamps and levels |

---

## Engineering Highlights

### 1. Exact scheduling: `workflow_dispatch` + cron-job.org

The workflow deliberately has **no `schedule:` trigger**. GitHub's built-in cron has three drawbacks for a morning report:

- Scheduled runs go through GitHub's shared queue and can **start late**, especially at busy times.
- Timing is **not exact**, so a report meant for a fixed minute can arrive noticeably later.
- Cron expressions are in **UTC**, so Cairo local time must be converted by hand, and the offset changes with daylight saving.

Instead, the workflow only declares `on: workflow_dispatch:`. **cron-job.org** sends an HTTP `POST` to the GitHub API at the configured time, using the **`Africa/Cairo` timezone** directly. The request is authenticated with a **Fine-grained Personal Access Token** limited to:

- **this repository only**, and
- **`Actions: Read and write`** only.

The request pins the API version with the `X-GitHub-Api-Version: 2026-03-10` header, so behavior doesn't change silently if GitHub changes its default. Full setup: [Exact Scheduling with cron-job.org](#exact-scheduling-with-cron-joborg).

### 2. Parallelism and speed

- The four data sources are fetched **at the same time** with `ThreadPoolExecutor(max_workers=4)` over **one shared `requests.Session()`**. Total fetch time is roughly that of the slowest source, not the sum of all four.
- Telegram and WhatsApp deliveries run **at the same time** with `ThreadPoolExecutor(max_workers=2)`.
- Every fetch function is timed. The script reports the parallel fetch time, the send time, and the **total execution time** using `time.perf_counter()`.
- In CI, `actions/setup-python@v6` runs with `cache: 'pip'`, so dependencies are restored from cache on later runs. The separate `pip install --upgrade pip` step was removed.
- The workflow sets `concurrency` (no overlapping runs, so two runs can't collide on the `last_prices.json` push) and `timeout-minutes: 10`.

### 3. Reliability: retries and graceful fallback

All four data fetches go through one helper, `fetch_json()`:

| Behavior | Detail |
|---|---|
| Attempts | First attempt + **3 retries** (4 in total) |
| Backoff | **1s → 2s → 4s** between attempts |
| Retried errors | Timeout, connection errors, chunked-encoding errors, and HTTP **429, 500, 502, 503, 504** |
| Not retried | Permanent client errors such as **401, 403, 404**. They fail immediately because repeating them cannot succeed |
| HTTP errors | `response.raise_for_status()` is called on every request so HTTP failures are detected |
| Sending messages | **No automatic retry** for `send_telegram` / `send_whatsapp`. A slow response for a message that was actually delivered would otherwise cause a **duplicate notification** |

If a source still fails after all attempts, its values become **`__`** (replacing the older long text `البيانات غير متاحة حالياً ⚠️`), and the rest of the report is still built and sent.

| Source | On final failure |
|---|---|
| Prayer times / dates | Day, Hijri date, Gregorian date, all prayer times, and the last-third time show `__` |
| Weather | Max/min temperature and condition show `__` |
| Gold | 24K and 21K show `__` (also when `GOLD_API_KEY` is not set, with a warning in the log) |
| Exchange rates | USD and SAR show `__` |
| Telegram / WhatsApp | The error is logged; the other channel is unaffected |
| Missing credentials | That channel is skipped with a warning; the other still runs |

Each future's result is also guarded, so an unexpected exception in one fetch thread cannot stop the others.

### 4. Stateful price tracking: `last_prices.json`

The script remembers the last successful prices for **24K gold, 21K gold, USD, and SAR** in `last_prices.json` at the repo root. On each run, every new price is compared with its stored value:

| Case | Shown in the message |
|---|---|
| Price increased | `(▲ +X.XX)` |
| Price decreased | `(▼ -X.XX)` |
| Unchanged | `(➖ 0.00)` |
| First run (no stored price) or current value is `__` | No difference shown, so nothing misleading appears |

Details:

- Only **successful numeric** values are merged into the file. A `__` never overwrites a stored price.
- The file is written **atomically** (temp file, then `os.replace`) and only when its content actually changed. It contains no timestamp, so identical prices produce no new commit.
- The workflow runs `git add`, `git commit`, and `git push` as its last step, with `permissions: contents: write`, **only if the file really changed**.

### 5. Production details and edge cases

| Decision | Why |
|---|---|
| `describe_error()` for logging | `requests` error messages can contain full URLs, and the Telegram and CallMeBot URLs contain a token or API key. Only the exception type and HTTP status are logged, so secrets don't leak into the logs of a **public** repo. |
| Explicit Cairo date in the Aladhan URL (`https://api.aladhan.com/v1/timingsByCity/{today}`) | GitHub runners use UTC, so "today" on the server can differ from today in Cairo around midnight. |
| Aladhan over `https://` | The old `http://` URL was replaced. |
| Time cleaning | Only `HH:MM` is extracted from each prayer time, because some responses append a suffix such as `(EET)`. |
| Last third of the night | Computed as Maghrib + ⅔ of the span to the next day's Fajr, displayed with Arabic `ص` / `م`. |
| Finer weather classification | Clear, partly cloudy, cloudy, fog, rain, and thunderstorm are distinguished instead of a coarse split. |
| Gold calculation | Uses `price_gram_24k` / `price_gram_21k` from the API when present; otherwise derives them from the ounce price (÷ 31.1034768, and 21K = 24K × 21/24). |
| `html.escape` for Telegram | The message is sent with `parse_mode=HTML`, so special characters must not break the request. |
| `urllib.parse.quote(..., safe='')` for WhatsApp | Phone, text, and API key are fully encoded so characters like `+` are not lost. |
| `raise_for_status()` when sending | "Sent successfully" is logged only when the API actually accepted the message. |
| Workflow `concurrency` + `timeout-minutes: 10` | No overlapping runs, and a hung run can't last long. |

---

## Project Structure

```text
cairo-daily-brief/
├── .github/
│   └── workflows/
│       └── schedule.yml     # workflow_dispatch workflow: run script, commit last_prices.json
├── main.py                  # fetch (parallel + retry), compare, format, send (parallel)
├── requirements.txt         # requests, python-dotenv, pytz
├── last_prices.json         # auto-generated: last successful prices (committed by the workflow)
└── README.md
```

> The workflow file is still named `schedule.yml` for historical reasons. It no longer contains a `schedule:` trigger.

---

## Setup and Running the Script

### 1. Clone and install

```bash
git clone https://github.com/YousefAutomates/cairo-daily-brief
cd cairo-daily-brief

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure secrets

| Secret | Description |
|---|---|
| `TELEGRAM_BOT_TOKEN` | Your Telegram bot token from @BotFather |
| `TELEGRAM_CHAT_ID` | Your Telegram chat/channel ID |
| `CALLMEBOT_PHONE` | Phone number registered with CallMeBot |
| `CALLMEBOT_APIKEY` | Your CallMeBot API key |
| `GOLD_API_KEY` | Your key from goldapi.io |

- **Locally:** create a `.env` file in the project root and make sure it is git-ignored:

  ```env
  TELEGRAM_BOT_TOKEN=your_value
  TELEGRAM_CHAT_ID=your_value
  CALLMEBOT_PHONE=your_value
  CALLMEBOT_APIKEY=your_value
  GOLD_API_KEY=your_value
  ```

- **On GitHub:** add the same five names under **Settings → Secrets and variables → Actions → New repository secret**.

Missing credentials never crash the script. A channel without credentials is skipped with a warning, and a missing `GOLD_API_KEY` makes the gold values show `__`.

### 3. Run locally

```bash
python main.py
```

> ⚠️ A local run **sends real messages** to every channel whose credentials are set. It also creates or updates `last_prices.json` locally. Don't commit it unless you intend to.

### 4. Run on GitHub Actions

Trigger the workflow in any of these ways:

- **GitHub UI:** **Actions → Daily Auto Report → Run workflow**
- **GitHub CLI:**
  ```bash
  gh workflow run schedule.yml
  ```
- **HTTP API** (what cron-job.org does): see the next section.

---

## Exact Scheduling with cron-job.org

### Step 1: Create a Fine-grained Personal Access Token

1. Go to **GitHub → Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token**.
2. **Repository access:** *Only select repositories* → choose `cairo-daily-brief`.
3. **Permissions → Repository permissions → Actions:** *Read and write*.
4. Choose an expiration date, generate the token, and copy it. Use it only inside cron-job.org. **Never commit it to the repo.**

### Step 2: Create the cron job on cron-job.org

| Field | Value |
|---|---|
| URL | `https://api.github.com/repos/YousefAutomates/cairo-daily-brief/actions/workflows/schedule.yml/dispatches` |
| Request method | `POST` |
| Request body | `{"ref":"main"}` (use your default branch name if it is not `main`) |
| Schedule | Your desired time, with the job timezone set to **`Africa/Cairo`** |

**Request headers**

| Header | Value |
|---|---|
| `Accept` | `application/vnd.github+json` |
| `Authorization` | `Bearer <YOUR_FINE_GRAINED_PAT>` |
| `X-GitHub-Api-Version` | `2026-03-10` |
| `Content-Type` | `application/json` |

A successful dispatch returns **HTTP 204 (No Content)**, and a new run then appears in the **Actions** tab.

### Test the same request from a terminal

```bash
curl -i -X POST \
  -H "Accept: application/vnd.github+json" \
  -H "Authorization: Bearer <YOUR_FINE_GRAINED_PAT>" \
  -H "X-GitHub-Api-Version: 2026-03-10" \
  -H "Content-Type: application/json" \
  https://api.github.com/repos/YousefAutomates/cairo-daily-brief/actions/workflows/schedule.yml/dispatches \
  -d '{"ref":"main"}'
```

---

## Reading the Run Logs

Open the **Run Script** step of a workflow run. The lines below show the format; durations appear as `X.XXs`.

```text
<timestamp> [INFO]    Starting Cairo Daily Brief...
<timestamp> [WARNING] GoldAPI: attempt 1/4 failed (Timeout) - retrying in 1s
<timestamp> [INFO]    get_weather finished in X.XXs
<timestamp> [INFO]    get_exchange_rates finished in X.XXs
<timestamp> [INFO]    get_prayer_and_date finished in X.XXs
<timestamp> [INFO]    get_gold_prices finished in X.XXs
<timestamp> [INFO]    All data fetched in X.XXs (parallel).
<timestamp> [INFO]    last_prices.json updated.
<timestamp> [INFO]    Telegram message sent successfully.
<timestamp> [INFO]    WhatsApp message sent successfully.
<timestamp> [INFO]    Messages sent in X.XXs (parallel).
<timestamp> [INFO]    Cairo Daily Brief complete.
<timestamp> [INFO]    Total execution time: X.XXs
```

| Where to look | What it shows |
|---|---|
| `get_*` lines | Duration of each individual source |
| `All data fetched in ... (parallel)` | The parallel fetch time, roughly the slowest source |
| `attempt N/4 failed ... retrying in Ns` | A retry that happened, and why |
| `Messages sent in ... (parallel)` | Time to deliver both notifications |
| `Total execution time` | Total script duration (`time.perf_counter()`) |
| **Set up Python** step | A `Cache restored` line when the pip cache is used |

---

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| cron-job.org gets **401** | The token is wrong or expired. Generate a new one. |
| cron-job.org gets **403** | The token lacks `Actions: Read and write`, or wasn't granted to this repository. |
| cron-job.org gets **404** | Wrong owner, repo, or workflow file name, or the token cannot access the repo. |
| cron-job.org gets **422** | `ref` is not an existing branch, or the workflow file on that branch has no `workflow_dispatch`. |
| Values show `__` | Check the run log for the failed source. For gold, also verify `GOLD_API_KEY`. |
| No WhatsApp message | Verify `CALLMEBOT_PHONE` and `CALLMEBOT_APIKEY`, and that your number is activated with CallMeBot. |
| Commit/push step fails | Branch protection may block pushes from the workflow, or `permissions: contents: write` was removed. |

---

## Known Limitations

- **Price differences are relative to the last successful stored value**, not necessarily yesterday's. If a source fails for a few days, the next comparison is against the last price that was saved successfully.
- **Message sending is intentionally not retried**, to avoid duplicate notifications. A failed delivery is logged but not resent automatically.
- The free tiers of third-party services (GoldAPI, CallMeBot, etc.) have their own limits and availability. Check each provider's current terms.
- The Fine-grained PAT **expires** on the date you chose. Renew it in cron-job.org before then.
- In a public repository, `last_prices.json` is public too. It contains only the four price values.

---

## Contact and Portfolio

<div align="center">

**Eng. Youssef El-Sherbiny**
**Automation & AI Solutions Engineer**

*Custom automation systems · Tool and platform integration · AI that responds to customers · Real-time reports and alerts · Ongoing support after delivery*

[🌐 Portfolio (English)](https://yousefautomates.pages.dev/en) · [🌐 Portfolio (Arabic)](https://yousefautomates.pages.dev/)

</div>

---

## License

MIT

<br>

---
---

<br>

<a id="arabic"></a>

<div dir="rtl">

<div align="center">

# تقرير القاهرة اليومي 🇪🇬

**أتمتة جاهزة للإنتاج تُرسل تقريراً عربياً يومياً للقاهرة إلى Telegram وWhatsApp.**
مواقيت الصلاة · الطقس · أسعار الذهب · أسعار العملات · تتبّع تغيّر الأسعار

[![Python](https://img.shields.io/badge/Python-3.10-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![GitHub Actions](https://img.shields.io/badge/GitHub%20Actions-workflow__dispatch-2088FF?logo=githubactions&logoColor=white)](https://github.com/YousefAutomates/cairo-daily-brief/actions)
[![Scheduler](https://img.shields.io/badge/Scheduler-cron--job.org-0A7B83)](#الجدولة-الدقيقة-عبر-cron-joborg)
[![Telegram](https://img.shields.io/badge/Delivery-Telegram-26A5E4?logo=telegram&logoColor=white)](#ما-الذي-يفعله-المشروع)
[![WhatsApp](https://img.shields.io/badge/Delivery-WhatsApp-25D366?logo=whatsapp&logoColor=white)](#ما-الذي-يفعله-المشروع)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](#الرخصة)

[🌐 معرض الأعمال (عربي)](https://yousefautomates.pages.dev/) · [🌐 Portfolio (English)](https://yousefautomates.pages.dev/en) · [🇬🇧 English version](#english)

</div>

---

## من صنع المشروع

<table dir="rtl">
  <tr>
    <td>

**م/ يوسف الشربيني**
**مهندس حلول الأتمتة والذكاء الاصطناعي**

- تصميم أنظمة أتمتة مخصصة لكل نشاط
- ربط الأدوات والمنصات مع بعضها بسلاسة
- حلول ذكاء اصطناعي تفهم وتردّ على العملاء
- تقارير وتنبيهات فورية لمتابعة الأداء
- دعم فني مستمر بعد التسليم

🌐 **معرض الأعمال (عربي):** [yousefautomates.pages.dev](https://yousefautomates.pages.dev/)
🌐 **معرض الأعمال (English):** [yousefautomates.pages.dev/en](https://yousefautomates.pages.dev/en)

   </td>
  </tr>
</table>

> هذا المستودع مثال عملي على هذا النهج: نظام مجدول وموثوق يربط عدة خدمات خارجية ويُسلّم تقريراً واضحاً، مع معالجة الأعطال بسلاسة.

---

## المحتويات

- [نظرة سريعة](#نظرة-سريعة)
- [ما الذي يفعله المشروع](#ما-الذي-يفعله-المشروع)
- [نموذج التقرير](#نموذج-التقرير)
- [المعمارية](#المعمارية)
- [أبرز القرارات الهندسية](#أبرز-القرارات-الهندسية)
- [هيكل المشروع](#هيكل-المشروع)
- [الإعداد وطريقة تشغيل السكربت](#الإعداد-وطريقة-تشغيل-السكربت)
- [الجدولة الدقيقة عبر cron-job.org](#الجدولة-الدقيقة-عبر-cron-joborg)
- [قراءة سجل التشغيل](#قراءة-سجل-التشغيل)
- [حل المشكلات](#حل-المشكلات)
- [حدود معروفة](#حدود-معروفة)
- [التواصل ومعرض الأعمال](#التواصل-ومعرض-الأعمال)
- [الرخصة](#الرخصة)

---

## نظرة سريعة

| | |
|---|---|
| **المُشغِّل** | `workflow_dispatch` يستدعيه **cron-job.org** بتوقيت `Africa/Cairo` |
| **مصادر البيانات** | Aladhan وOpen-Meteo وGoldAPI وExchangeRate API |
| **قنوات الإرسال** | Telegram Bot API وWhatsApp (CallMeBot) |
| **التوازي** | 4 خيوط للجلب، وخيطان للإرسال، و`requests.Session` واحدة مشتركة |
| **الاعتمادية** | المحاولة الأولى + 3 إعادات (1 ثم 2 ثم 4 ثوانٍ) للأعطال المؤقتة، والقيمة البديلة `__` لكل قيمة |
| **الحالة المحفوظة** | `last_prices.json` يحفظه الوركفلو فقط عند تغيّره |
| **المراقبة** | قياس زمن كل دالة والزمن الكلي عبر `time.perf_counter()` |
| **الأسرار** | 5 متغيرات بيئية / GitHub Secrets، ولا تُسجَّل أبداً |

---

## ما الذي يفعله المشروع

في كل تشغيل ينفّذ النظام الخطوات التالية:

1. جلب **مواقيت الصلاة والتاريخ الهجري/الميلادي** للقاهرة ([Aladhan API](https://aladhan.com/prayer-times-api)، الطريقة رقم 5).
2. جلب **طقس اليوم** (العظمى والصغرى والحالة الجوية) من [Open-Meteo](https://open-meteo.com/) بدون مفتاح API.
3. جلب **أسعار الذهب بالجنيه للجرام** (عيار 24 وعيار 21) من [GoldAPI](https://www.goldapi.io/).
4. جلب **أسعار الدولار والريال السعودي** مقابل الجنيه من [ExchangeRate API](https://www.exchangerate-api.com/).
5. حساب **بداية الثلث الأخير من الليل** (من المغرب إلى فجر اليوم التالي).
6. **مقارنة كل سعر بآخر تشغيل ناجح** وعرض الفرق بجواره.
7. إرسال التقرير العربي المنسّق إلى **Telegram** و**WhatsApp** بالتوازي.
8. حفظ `last_prices.json` في الريبو **فقط إذا تغيّر فعلاً**.

---

## نموذج التقرير

الرسالة بالعربية. القيم `X.XX` و`XX` و`HH:MM` أدناه **رموز مكانية** وليست بيانات حقيقية.

<div dir="ltr">

```text
تقرير اليوم: <اسم اليوم>
📅 هجري: <اليوم> <الشهر> <السنة> هـ
🗓️ ميلادي: <weekday>, <day> <month>
━━━━━━━━━━
🕋 مواقيت الصلاة (بتوقيت القاهرة):
• الفجر: HH:MM
• الشروق: HH:MM
• الظهر: HH:MM
• العصر: HH:MM
• المغرب: HH:MM
• العشاء: HH:MM
✨ الثلث الأخير من الليل يبدأ اليوم الساعة: HH:MM ص
━━━━━━━━━━
🌤️ حالة الطقس (القاهرة):
• الحالة: مشمس/صافي ☀️
• العظمى: XX°C | الصغرى: XX°C
━━━━━━━━━━
💰 أسعار الذهب (جرام/مصر):
• عيار 24: X.XX ج.م (▲ +X.XX)
• عيار 21: X.XX ج.م (▼ -X.XX)
━━━━━━━━━━
💵 أسعار العملات:
• الدولار 🇺🇸: X.XX ج.م (➖ 0.00)
• الريال 🇸🇦: X.XX ج.م (▲ +X.XX)
```

</div>

أي قيمة تعذّر جلبها تظهر **`__`** ويُرسَل باقي التقرير كالمعتاد.

---

## المعمارية

<div dir="ltr">

```text
 cron-job.org  (الجدولة بتوقيت Africa/Cairo)
      │
      │  HTTP POST  →  GitHub REST API  (workflow_dispatch)
      ▼
 GitHub Actions  ·  concurrency lock  ·  timeout 10 min
      │   checkout@v5 → setup-python@v6 (pip cache) → pip install
      ▼
 main.py
      │
      │   ┌─ ThreadPoolExecutor(max_workers=4) ── requests.Session مشتركة ─┐
      ├──►│  Aladhan API       → مواقيت الصلاة + التاريخ                   │
      │   │  Open-Meteo API    → الطقس                                     │
      │   │  GoldAPI           → ذهب عيار 24 / 21 (جنيه/جرام)              │
      │   │  ExchangeRate API  → الدولار / الريال مقابل الجنيه             │
      │   └─ كل طلب عبر fetch_json() ← إعادة محاولة 1s / 2s / 4s           │
      │
      ├── مقارنة مع last_prices.json  →  فروقات ▲ / ▼ / ➖
      ├── بناء الرسالة العربية
      │
      │   ┌─ ThreadPoolExecutor(max_workers=2) ── بدون إعادة محاولة ───────┐
      ├──►│  Telegram Bot API  → رسالة Telegram                            │
      │   │  CallMeBot API     → رسالة WhatsApp                            │
      │   └────────────────────────────────────────────────────────────────┘
      ▼
 حفظ last_prices.json (القيم الرقمية الناجحة فقط، كتابة ذرية)
      ▼
 خطوة في الوركفلو: git add / commit / push  (فقط إذا تغيّر الملف)
```

</div>

**التقنيات المستخدمة**

| المجال | الاختيار |
|---|---|
| اللغة | Python 3.10 (حسب الوركفلو) |
| HTTP | مكتبة `requests` مع `Session` مشتركة ومهلة لكل طلب |
| التوازي | `concurrent.futures.ThreadPoolExecutor` |
| المناطق الزمنية | `pytz` (`Africa/Cairo`) |
| الإعدادات | متغيرات بيئية عبر `python-dotenv` محلياً وGitHub Secrets في الأتمتة |
| الجدولة | `cron-job.org` ← GitHub `workflow_dispatch` |
| التكامل المستمر | GitHub Actions (`actions/checkout@v5` و`actions/setup-python@v6` و`cache: 'pip'`) |
| التسجيل | وحدة `logging` في Python مع طوابع زمنية ومستويات |

---

## أبرز القرارات الهندسية

### 1. الجدولة الدقيقة: `workflow_dispatch` + cron-job.org

الوركفلو **لا يحتوي عمداً على `schedule:`**، لأن cron المدمج في GitHub له ثلاثة عيوب لتقرير صباحي:

- التشغيلات المجدولة تمر عبر **الطابور المشترك** في GitHub وقد **تبدأ متأخرة**، خصوصاً في أوقات الضغط.
- التوقيت **غير دقيق**، فقد يصل تقرير مطلوب في دقيقة محددة متأخراً بشكل ملحوظ.
- تعبيرات cron تكون بتوقيت **UTC**، فيجب تحويل توقيت القاهرة يدوياً، والفارق يتغير مع التوقيت الصيفي.

لذلك يكتفي الوركفلو بـ `on: workflow_dispatch:`، ويقوم **cron-job.org** بإرسال طلب HTTP `POST` إلى GitHub API في الوقت المحدد مباشرة بتوقيت **`Africa/Cairo`**. يُصادَق الطلب بـ **Fine-grained Personal Access Token** صلاحياته محدودة:

- على **هذا الريبو فقط**، و
- **`Actions: Read and write`** فقط.

ويثبّت الطلب إصدار الـ API بالترويسة `X-GitHub-Api-Version: 2026-03-10` حتى لا يتغير السلوك بصمت إذا غيّرت GitHub الإصدار الافتراضي. خطوات الإعداد الكاملة: [الجدولة الدقيقة عبر cron-job.org](#الجدولة-الدقيقة-عبر-cron-joborg).

### 2. التوازي والسرعة

- المصادر الأربعة تُجلب **في نفس الوقت** عبر `ThreadPoolExecutor(max_workers=4)` فوق **`requests.Session()` واحدة مشتركة**. فيكون زمن الجلب الكلي قريباً من زمن أبطأ مصدر، وليس مجموع الأربعة.
- إرسال Telegram وWhatsApp يتم **في نفس الوقت** عبر `ThreadPoolExecutor(max_workers=2)`.
- كل دالة جلب يُقاس زمنها، ويسجّل السكربت زمن الجلب المتوازي وزمن الإرسال و**الزمن الكلي للتنفيذ** باستخدام `time.perf_counter()`.
- في الوركفلو يعمل `actions/setup-python@v6` مع `cache: 'pip'`، فتُستعاد الاعتماديات من الكاش في التشغيلات التالية، وحُذفت خطوة `pip install --upgrade pip`.
- الوركفلو يضبط `concurrency` (لا تشغيلات متداخلة، فلا يتعارض دفع `last_prices.json` بين تشغيلين) و`timeout-minutes: 10`.

### 3. الاعتمادية: إعادة المحاولة والقيمة البديلة

كل طلبات الجلب الأربعة تمر عبر دالة واحدة هي `fetch_json()`:

| السلوك | التفصيل |
|---|---|
| عدد المحاولات | المحاولة الأولى + **3 إعادات** (4 في المجموع) |
| الانتظار | **1 ثانية ← 2 ← 4** بين المحاولات |
| الأخطاء التي تُعاد | Timeout، انقطاع الشبكة، أخطاء chunked encoding، وأكواد HTTP **429 و500 و502 و503 و504** |
| الأخطاء التي لا تُعاد | أخطاء العميل الدائمة مثل **401 و403 و404**، وتفشل فوراً لأن تكرارها لن ينجح |
| أخطاء HTTP | يُستدعى `response.raise_for_status()` في كل طلب حتى تُكتشف أخطاء HTTP |
| إرسال الرسائل | **بدون إعادة محاولة تلقائية** في `send_telegram` و`send_whatsapp`، لأن رداً بطيئاً لرسالة وصلت فعلاً كان سيسبب **تكرار الإشعار** |

إذا فشل مصدر بعد كل المحاولات، تصبح قيمه **`__`** (بدلاً من النص الطويل القديم `البيانات غير متاحة حالياً ⚠️`)، ويُبنى باقي التقرير ويُرسل.

| المصدر | عند الفشل النهائي |
|---|---|
| مواقيت الصلاة والتاريخ | اليوم والتاريخ الهجري والميلادي وكل المواقيت ووقت الثلث الأخير تظهر `__` |
| الطقس | العظمى والصغرى والحالة تظهر `__` |
| الذهب | عيار 24 وعيار 21 يظهران `__` (وكذلك إذا لم يُضبط `GOLD_API_KEY`، مع تحذير في السجل) |
| أسعار العملات | الدولار والريال يظهران `__` |
| Telegram / WhatsApp | يُسجَّل الخطأ ولا تتأثر القناة الأخرى |
| بيانات اعتماد ناقصة | تُتخطى تلك القناة مع تحذير، وتعمل الأخرى |

ونتيجة كل مهمة محمية أيضاً، فأي استثناء غير متوقع في خيط جلب واحد لا يوقف الخيوط الأخرى.

### 4. تتبّع تغيّر الأسعار بحالة محفوظة: `last_prices.json`

يحتفظ السكربت بآخر الأسعار الناجحة لـ **ذهب عيار 24 وعيار 21 والدولار والريال** في `last_prices.json` بجذر الريبو. وفي كل تشغيل يُقارَن كل سعر جديد بقيمته المحفوظة:

| الحالة | ما يظهر في الرسالة |
|---|---|
| زيادة في السعر | `(▲ +X.XX)` |
| نقصان في السعر | `(▼ -X.XX)` |
| تساوي | `(➖ 0.00)` |
| أول تشغيل (لا سعر سابق) أو القيمة الحالية `__` | لا يُعرض فرق، حتى لا يظهر رقم مضلل |

تفاصيل:

- تُدمج **القيم الرقمية الناجحة فقط** في الملف، ولا تستبدل `__` أي سعر محفوظ.
- يُكتب الملف **بشكل ذري** (ملف مؤقت ثم `os.replace`) وفقط عند تغيّر محتواه فعلاً. لا يحتوي الملف طابعاً زمنياً، فلا يُنشأ commit جديد عند تطابق الأسعار.
- يُنفّذ الوركفلو `git add` و`git commit` و`git push` في آخر خطوة، بصلاحية `permissions: contents: write`، **فقط إذا تغيّر الملف فعلاً**.

### 5. تفاصيل الإنتاج والحالات الحدّية

| القرار | السبب |
|---|---|
| `describe_error()` في التسجيل | رسائل أخطاء `requests` قد تحتوي الرابط الكامل، وروابط Telegram وCallMeBot تحتوي توكن أو مفتاحاً. يُسجَّل نوع الاستثناء وكود HTTP فقط، فلا تتسرب الأسرار في سجلات ريبو **عام**. |
| تمرير تاريخ القاهرة صراحةً في رابط Aladhan (`https://api.aladhan.com/v1/timingsByCity/{today}`) | سيرفرات GitHub تعمل بتوقيت UTC، فقد يختلف "اليوم" عن اليوم في القاهرة قرب منتصف الليل. |
| Aladhan عبر `https://` | استُبدل رابط `http://` القديم. |
| تنظيف الأوقات | يُستخرج `HH:MM` فقط من كل موعد، لأن بعض الردود تضيف لاحقة مثل `(EET)`. |
| الثلث الأخير من الليل | يُحسب بصيغة المغرب + ⅔ المدة حتى فجر اليوم التالي، ويُعرض بـ `ص` / `م`. |
| تصنيف أدق للطقس | يُفرَّق بين صافٍ وغائم جزئياً وغائم وضباب وأمطار وعواصف رعدية بدل تقسيم خشن. |
| حساب الذهب | يستخدم `price_gram_24k` و`price_gram_21k` من الـ API إن وُجدا، وإلا يحسبهما من سعر الأونصة (÷ 31.1034768، وعيار 21 = عيار 24 × 21/24). |
| `html.escape` لتليجرام | الرسالة تُرسل بـ `parse_mode=HTML`، فيجب ألا تُفسد الرموز الخاصة الطلب. |
| `urllib.parse.quote(..., safe='')` لواتساب | الهاتف والنص والمفتاح تُرمَّز بالكامل حتى لا تضيع رموز مثل `+`. |
| `raise_for_status()` عند الإرسال | لا يُسجَّل "تم الإرسال" إلا إذا قبلت الـ API الرسالة فعلاً. |
| `concurrency` + `timeout-minutes: 10` في الوركفلو | لا تشغيلات متداخلة، ولا يعلق تشغيل لفترة طويلة. |

---

## هيكل المشروع

<div dir="ltr">

```text
cairo-daily-brief/
├── .github/
│   └── workflows/
│       └── schedule.yml     # وركفلو workflow_dispatch: تشغيل السكربت وحفظ last_prices.json
├── main.py                  # الجلب (متوازي + إعادة محاولة)، المقارنة، التنسيق، الإرسال (متوازي)
├── requirements.txt         # requests, python-dotenv, pytz
├── last_prices.json         # يُنشأ تلقائياً: آخر أسعار ناجحة (يحفظه الوركفلو في الريبو)
└── README.md
```

</div>

> ما زال اسم ملف الوركفلو `schedule.yml` لأسباب تاريخية، ولم يعد يحتوي على `schedule:`.

---

## الإعداد وطريقة تشغيل السكربت

### 1. الاستنساخ والتثبيت

<div dir="ltr">

```bash
git clone https://github.com/YousefAutomates/cairo-daily-brief
cd cairo-daily-brief

python -m venv .venv
source .venv/bin/activate        # على ويندوز: .venv\Scripts\activate
pip install -r requirements.txt
```

</div>

### 2. إعداد المتغيرات السرية

| المتغير | الوصف |
|---|---|
| `TELEGRAM_BOT_TOKEN` | توكن بوت Telegram من @BotFather |
| `TELEGRAM_CHAT_ID` | معرّف المحادثة أو القناة على Telegram |
| `CALLMEBOT_PHONE` | رقم الهاتف المسجل على CallMeBot |
| `CALLMEBOT_APIKEY` | مفتاح API الخاص بـ CallMeBot |
| `GOLD_API_KEY` | مفتاحك من goldapi.io |

- **محلياً:** أنشئ ملف `.env` في جذر المشروع وتأكد أنه مستبعد من git:

<div dir="ltr">

  ```env
  TELEGRAM_BOT_TOKEN=your_value
  TELEGRAM_CHAT_ID=your_value
  CALLMEBOT_PHONE=your_value
  CALLMEBOT_APIKEY=your_value
  GOLD_API_KEY=your_value
  ```

</div>

- **على GitHub:** أضف نفس الأسماء الخمسة من **Settings ← Secrets and variables ← Actions ← New repository secret**.

نقص بيانات الاعتماد لا يوقف السكربت. القناة التي ينقصها مفتاح تُتخطى مع تحذير، ونقص `GOLD_API_KEY` يجعل قيم الذهب تظهر `__`.

### 3. التشغيل محلياً

<div dir="ltr">

```bash
python main.py
```

</div>

> ⚠️ التشغيل المحلي **يرسل رسائل حقيقية** إلى كل قناة بياناتها مضبوطة، وينشئ أو يحدّث `last_prices.json` محلياً. لا ترفعه إلى الريبو إلا إذا كان ذلك مقصوداً.

### 4. التشغيل على GitHub Actions

شغّل الوركفلو بأي طريقة من هذه:

- **واجهة GitHub:** **Actions ← Daily Auto Report ← Run workflow**
- **GitHub CLI:**

<div dir="ltr">

  ```bash
  gh workflow run schedule.yml
  ```

</div>

- **عبر HTTP API** (وهو ما يفعله cron-job.org): راجع القسم التالي.

---

## الجدولة الدقيقة عبر cron-job.org

### الخطوة 1: إنشاء Fine-grained Personal Access Token

1. من **GitHub ← Settings ← Developer settings ← Personal access tokens ← Fine-grained tokens ← Generate new token**.
2. **Repository access:** *Only select repositories* ← اختر `cairo-daily-brief`.
3. **Permissions ← Repository permissions ← Actions:** *Read and write*.
4. اختر تاريخ انتهاء، ثم أنشئ التوكن وانسخه. استخدمه داخل cron-job.org فقط. **لا ترفعه إلى الريبو أبداً.**

### الخطوة 2: إنشاء المهمة في cron-job.org

| الحقل | القيمة |
|---|---|
| URL | `https://api.github.com/repos/YousefAutomates/cairo-daily-brief/actions/workflows/schedule.yml/dispatches` |
| Request method | `POST` |
| Request body | `{"ref":"main"}` (استخدم اسم فرعك الافتراضي إن لم يكن `main`) |
| الجدولة | الوقت المطلوب، مع ضبط المنطقة الزمنية للمهمة على **`Africa/Cairo`** |

**ترويسات الطلب (Headers)**

| الترويسة | القيمة |
|---|---|
| `Accept` | `application/vnd.github+json` |
| `Authorization` | `Bearer <YOUR_FINE_GRAINED_PAT>` |
| `X-GitHub-Api-Version` | `2026-03-10` |
| `Content-Type` | `application/json` |

النجاح يعني رد **HTTP 204 (No Content)**، ثم يظهر تشغيل جديد في تبويب **Actions**.

### تجربة نفس الطلب من الطرفية

<div dir="ltr">

```bash
curl -i -X POST \
  -H "Accept: application/vnd.github+json" \
  -H "Authorization: Bearer <YOUR_FINE_GRAINED_PAT>" \
  -H "X-GitHub-Api-Version: 2026-03-10" \
  -H "Content-Type: application/json" \
  https://api.github.com/repos/YousefAutomates/cairo-daily-brief/actions/workflows/schedule.yml/dispatches \
  -d '{"ref":"main"}'
```

</div>

---

## قراءة سجل التشغيل

افتح خطوة **Run Script** في أي تشغيل. الأسطر التالية توضح الصيغة، والأزمنة معروضة بالشكل `X.XXs`.

<div dir="ltr">

```text
<timestamp> [INFO]    Starting Cairo Daily Brief...
<timestamp> [WARNING] GoldAPI: attempt 1/4 failed (Timeout) - retrying in 1s
<timestamp> [INFO]    get_weather finished in X.XXs
<timestamp> [INFO]    get_exchange_rates finished in X.XXs
<timestamp> [INFO]    get_prayer_and_date finished in X.XXs
<timestamp> [INFO]    get_gold_prices finished in X.XXs
<timestamp> [INFO]    All data fetched in X.XXs (parallel).
<timestamp> [INFO]    last_prices.json updated.
<timestamp> [INFO]    Telegram message sent successfully.
<timestamp> [INFO]    WhatsApp message sent successfully.
<timestamp> [INFO]    Messages sent in X.XXs (parallel).
<timestamp> [INFO]    Cairo Daily Brief complete.
<timestamp> [INFO]    Total execution time: X.XXs
```

</div>

| أين تنظر | ماذا يوضح |
|---|---|
| أسطر `get_*` | زمن كل مصدر على حدة |
| `All data fetched in ... (parallel)` | زمن الجلب المتوازي، وهو قريب من زمن أبطأ مصدر |
| `attempt N/4 failed ... retrying in Ns` | إعادة محاولة حدثت وسببها |
| `Messages sent in ... (parallel)` | زمن إرسال الإشعارين |
| `Total execution time` | الزمن الكلي للسكربت (`time.perf_counter()`) |
| خطوة **Set up Python** | سطر `Cache restored` عند استخدام كاش pip |

---

## حل المشكلات

| العَرَض | السبب المحتمل |
|---|---|
| cron-job.org يستقبل **401** | التوكن خاطئ أو منتهي. أنشئ توكناً جديداً. |
| cron-job.org يستقبل **403** | التوكن ينقصه `Actions: Read and write`، أو لم يُمنح لهذا الريبو. |
| cron-job.org يستقبل **404** | اسم المالك أو الريبو أو ملف الوركفلو خاطئ، أو التوكن لا يصل إلى الريبو. |
| cron-job.org يستقبل **422** | `ref` ليس فرعاً موجوداً، أو ملف الوركفلو في ذلك الفرع لا يحتوي `workflow_dispatch`. |
| قيم تظهر `__` | راجع سجل التشغيل لمعرفة المصدر الفاشل. وللذهب تأكد أيضاً من `GOLD_API_KEY`. |
| لا تصل رسالة WhatsApp | تحقق من `CALLMEBOT_PHONE` و`CALLMEBOT_APIKEY` ومن تفعيل رقمك لدى CallMeBot. |
| فشل خطوة commit/push | قد تمنع قواعد حماية الفرع الدفع من الوركفلو، أو أُزيل `permissions: contents: write`. |

---

## حدود معروفة

- **فروق الأسعار نسبةً لآخر قيمة ناجحة محفوظة**، وليست بالضرورة لقيمة الأمس. إذا فشل مصدر عدة أيام، فستكون المقارنة التالية مع آخر سعر حُفظ بنجاح.
- **إرسال الرسائل لا يُعاد عمداً** لتجنّب تكرار الإشعار. فالإرسال الفاشل يُسجَّل ولا يُعاد تلقائياً.
- الخطط المجانية للخدمات الخارجية (GoldAPI وCallMeBot وغيرهما) لها حدودها وتوفرها الخاص. راجع شروط كل مزوّد الحالية.
- الـ Fine-grained PAT **ينتهي** في التاريخ الذي اخترته. جدّده في cron-job.org قبل ذلك.
- في الريبو العام يكون `last_prices.json` عاماً أيضاً، وهو لا يحتوي إلا على أربع قيم أسعار.

---

## التواصل ومعرض الأعمال

<div align="center">

**م/ يوسف الشربيني**
**مهندس حلول الأتمتة والذكاء الاصطناعي**

*تصميم أنظمة أتمتة مخصصة · ربط الأدوات والمنصات · ذكاء اصطناعي يردّ على العملاء · تقارير وتنبيهات فورية · دعم فني مستمر بعد التسليم*

[🌐 معرض الأعمال (عربي)](https://yousefautomates.pages.dev/) · [🌐 Portfolio (English)](https://yousefautomates.pages.dev/en)

</div>

---

## الرخصة

MIT

</div>
