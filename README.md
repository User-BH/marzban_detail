# Marzban Detail Panel

A professional **side panel** for [Marzban](https://github.com/gozargah/marzban) that
adds a real-time monitoring dashboard, deep user analytics, Xray-based online
detection, and a smart **IP-limit enforcement** system with Telegram alerts.

---

## 🇮🇷 راهنمای نصب و راه‌اندازی (فارسی)

### پیش‌نیازها

- **Docker** و **Docker Compose** (روش پیشنهادی)
- یا برای اجرای محلی: **Python 3.11+** و **Node.js 20+**
- یک نسخه‌ی نصب‌شده‌ی Marzban با دسترسی به API آن (یا استفاده از حالت دمو/Mock)
- (اختیاری) یک bot token تلگرام و آیدی کانال کنترل برای ارسال هشدارها

### روش ۱ — نصب با Docker (پیشنهادی)

```bash
# ۱) دریافت پروژه
git clone <repo-url> marzban_detail
cd marzban_detail

# ۲) ساخت فایل تنظیمات
cp .env.example .env

# ۳) ویرایش .env و مقداردهی کلیدهای زیر:
#   SECRET_KEY=<یک رشته‌ی تصادفی حداقل ۳۲ کاراکتری>
#   BOOTSTRAP_ADMIN_USERNAME=admin
#   BOOTSTRAP_ADMIN_PASSWORD=<پسورد قوی>
#   MOCK_MODE=false                       # برای دمو true بگذارید
#   MARZBAN_BASE_URL=https://panel.example.com
#   MARZBAN_USERNAME=<ادمین مرزبان>
#   MARZBAN_PASSWORD=<رمز ادمین مرزبان>
#   MARZBAN_VERIFY_SSL=true

# ۴) بالا آوردن سرویس‌ها
docker compose up -d --build

# ۵) بررسی سلامت
docker compose ps
docker compose logs -f backend     # برای دیدن لاگ
```

پس از بالا آمدن:
- پنل: <http://SERVER_IP:3000>
- API + Swagger: <http://SERVER_IP:8000/docs>

**ورود اول:** نام کاربری و رمز همان `BOOTSTRAP_ADMIN_*` در فایل `.env` است.

### اولین استفاده از پنل

1. وارد پنل شوید (`admin` / پسورد تعیین‌شده).
2. به تب **تنظیمات → Marzban URL** بروید و آدرس/نام‌کاربری/رمز مرزبان را وارد کنید.
   پنل قبل از ذخیره، اتصال را تست می‌کند.
3. به **تنظیمات → IP Limit** بروید و سیاست را پیکربندی کنید:
   - پنجره‌ی تشخیص (پیش‌فرض ۱۲۰ ثانیه)
   - مهلت اخطار (۵ دقیقه)، مدت مسدودی (۳۰ دقیقه)، حداکثر تخلف (۱۰)
   - `action_on_violation` = `warn_then_block`
   - **مهم:** ابتدا `test_mode` را روشن نگه دارید تا پیام‌ها فقط به کانال کنترل بروند.
4. به **تنظیمات → Telegram** بروید: `bot_token`، `control_channel_id` (مثل `-100xxxxxxxx`) و
   `support_username` (مثل `@User_BH`) را وارد کنید. سپس دکمه‌ی **Test Telegram** را بزنید.
5. به **IP Limit** بروید — سرویس‌هایی که note معتبر JSON دارند (`{"name":"...", "id":..., "user":N}`)
   به‌صورت خودکار از Marzban همگام می‌شوند.
6. وقتی همه چیز درست بود، در **تنظیمات → IP Limit** گزینه‌ی `enabled` را روشن کنید و
   `test_mode` را خاموش کنید تا پیام‌ها به کاربران واقعی هم برسد.

### روش ۲ — اجرای محلی (برای توسعه)

**Backend:**
```bash
cd backend
python -m venv .venv
source .venv/bin/activate              # ویندوز: .venv\Scripts\activate
pip install -r requirements.txt
cp ../.env.example .env                # یا متغیرها را export کنید
alembic upgrade head                   # ساخت جداول دیتابیس
uvicorn app.main:app --reload --port 8000
```

**Frontend (در ترمینال دیگر):**
```bash
cd frontend
npm install
BACKEND_URL=http://localhost:8000 npm run dev
```

سپس <http://localhost:3000> را باز کنید.

### اجرا در حالت دمو (Mock)

برای دیدن پنل بدون اتصال به Marzban واقعی:

```bash
# در .env:
MOCK_MODE=true

docker compose up -d --build
```

داده‌های کاربر، نود، لاگ Xray و آمار به‌صورت مصنوعی ساخته می‌شوند و موتور IP Limit
روی همین داده‌ها قابل تست است.

### استفاده از PostgreSQL به‌جای SQLite (Production)

```bash
# در .env:
DATABASE_URL=postgresql+asyncpg://mdp:mdp@db:5432/mdp

docker compose --profile postgres up -d --build
```

### استقرار پشت HTTPS (Production)

پشت یک reverse proxy (Nginx / Caddy / Traefik) با گواهی SSL راه بیندازید و این
موارد را در `.env` تنظیم کنید:

```env
COOKIE_SECURE=true
COOKIE_SAMESITE=lax
SECRET_KEY=<رشته‌ی تصادفی طولانی>
ENCRYPTION_KEY=<خروجی دستور زیر>
```

برای تولید کلید رمزنگاری امن:
```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

نمونه‌ی Nginx برای reverse proxy:
```nginx
server {
    listen 443 ssl http2;
    server_name panel.example.com;

    location / {
        proxy_pass http://127.0.0.1:3000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-Proto https;
    }

    # WebSocket لاگ‌ها
    location /api/logs/stream {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_read_timeout 86400;
    }
}
```

### عیب‌یابی متداول

| مشکل | راه‌حل |
|------|--------|
| `Permission denied` روی پورت ۳۰۰۰/۸۰۰۰ | پورت‌ها در حال استفاده‌اند؛ در `docker-compose.yml` تغییرشان دهید. |
| `could not reach Marzban` هنگام ذخیره‌ی اتصال | URL و گواهی SSL را بررسی کنید؛ اگر گواهی self-signed است `verify_ssl` را خاموش کنید. |
| لاگ‌های Xray در تب Logs نمایش داده نمی‌شوند | مطمئن شوید `MARZBAN_*` صحیح است و نودها در Marzban وضعیت `connected` دارند. |
| پیام تلگرام ارسال نمی‌شود | `bot_token` و `control_channel_id` را بررسی کنید؛ ربات باید عضو کانال باشد. برای کانال خصوصی آیدی با `-100` شروع می‌شود. |
| `bcrypt password longer than 72 bytes` در اجرای محلی | از `requirements.txt` استفاده کنید که `bcrypt==4.0.1` را pin کرده. |
| تب IP Limit خالی است | حداقل ۱۰ ثانیه صبر کنید تا اولین tick worker اجرا شود. سرویس‌ها فقط در صورتی نمایش می‌یابند که در Marzban وجود داشته باشند. |

### به‌روزرسانی

```bash
git pull
docker compose up -d --build
# مهاجرت‌ها به‌صورت خودکار در زمان start اجرا می‌شوند
```

### بکاپ

تنها چیزی که نیاز به بکاپ دارد دیتابیس است:

```bash
# SQLite (پیش‌فرض):
docker compose cp backend:/app/data/panel.db ./backup-panel.db

# PostgreSQL:
docker compose exec db pg_dump -U mdp mdp > backup.sql
```

---



It works **on top of the official Marzban API** and does **not** modify the
Marzban core. The only place a real-time data source is needed beyond the REST
API is the **node log WebSocket** (`/api/node/{id}/logs`), which Marzban already
exposes — so no agent or core patch is required.

> If a feature is missing on your installed Marzban version, the panel degrades
> gracefully: the feature flag turns off and the rest of the panel keeps working.

---

## Features

- **Overview**: total / active / disabled / limited / expired / on_hold users,
  unlimited vs volume-limited, real online (from Xray logs) vs offline, configured
  vs real-active connections, total usage, CPU / RAM / cores, live in/out bandwidth,
  Xray core version & status.
- **User tabs**: All, Real Online, Offline, Active, Disabled, Limited/Expired/On-Hold,
  Unlimited Volume, Volume Limited — each with a sortable, searchable, paginated table.
- **User table columns**: username, status, online_count, active IPs, protocols,
  inbounds, used/lifetime traffic, data limit, remaining, usage %, expire, days left,
  owner, IP-limit state — plus actions (reset, enable, disable, copy sub link, detail drawer).
- **Nodes**: status, xray version, usage coefficient, uplink/downlink, error alerts.
- **Traffic & System**: live bandwidth + CPU/RAM charts (Recharts).
- **Xray Logs**: real-time WebSocket stream with filters (service/email, IP, node)
  and **automatic masking** of tokens, UUIDs and subscription links.
- **IP Limit**: detects connected IPs per service from node logs, compares against the
  allowed count stored in each user's `note` JSON, and enforces a warn → block → unblock
  policy with configurable windows. Full manual admin controls + audit trail.
- **Telegram**: warning / block / unblock messages from editable Persian templates,
  test mode (channel only), and a Test button.
- **Security**: panel admin login, httpOnly session cookie (no tokens in localStorage),
  secrets encrypted at rest (Fernet), sudo-only sensitive actions, audit logs for everything.
- **Mock mode**: run the whole panel with generated demo data — no real Marzban needed.
- **i18n + RTL**: full Persian (RTL) and English (LTR), dark/light themes.

---

## Architecture

```
frontend/   Next.js 14 + TypeScript + Tailwind + TanStack Query + Recharts
backend/    FastAPI + SQLAlchemy (async) + Alembic
            ├─ services/marzban_client.py   official Marzban REST/WS client (graceful)
            ├─ services/mock_data.py        offline demo client
            ├─ services/log_parser.py       configurable regex log + note-JSON parser
            ├─ services/ip_limit_engine.py  pure decision state machine (warn/block/unblock)
            ├─ services/ip_limit_service.py orchestration + Marzban/Telegram side effects
            ├─ services/telegram_service.py Telegram bot + templates
            ├─ services/masking.py          token/UUID/sub-link masking
            └─ workers/manager.py           node-log listeners + IP-limit eval loop
```

The frontend proxies `/api/*` to the backend (`next.config.js` rewrites) so the
httpOnly session cookie stays same-origin.

### How IP detection works

1. The worker opens a WebSocket to each node's `/api/node/{id}/logs`.
2. Each access-log line is parsed: `from <ip>:<port> ... email: <id>.<name>`.
3. `name` is matched against the `name` field of the user's `note` JSON:
   `{"name": "hfZQWq", "id": <telegram_id>, "user": <allowed_ips>}`.
4. Unique **public** source IPs are kept in a rolling window (default 120s).
   Private IPs (10.x, 192.168.x, 127.x, 172.16–31.x) are ignored unless enabled.
5. If unique IPs > allowed, the state machine warns, then blocks (disable via Marzban
   API) for N minutes, then auto-unblocks restoring the **previous** status.

---

## Quick start (Docker)

```bash
cp .env.example .env
# edit .env: set SECRET_KEY, and either MOCK_MODE=true or your MARZBAN_* values
docker compose up --build
```

- Frontend: http://localhost:3000
- Backend API + docs: http://localhost:8000/docs
- Default admin: `admin` / `admin` (change `BOOTSTRAP_ADMIN_*` before first run).

PostgreSQL instead of SQLite:

```bash
# in .env:
DATABASE_URL=postgresql+asyncpg://mdp:mdp@db:5432/mdp
docker compose --profile postgres up --build
```

## Quick start (local dev)

**Backend**
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example .env          # or export env vars
MOCK_MODE=true alembic upgrade head
MOCK_MODE=true uvicorn app.main:app --reload --port 8000
```

**Frontend**
```bash
cd frontend
npm install
BACKEND_URL=http://localhost:8000 npm run dev
```

Open http://localhost:3000 and log in with `admin` / `admin`.

### Mock mode

Set `MOCK_MODE=true` to explore everything without a Marzban server. The mock
client generates users (with/without valid notes), nodes, system stats, and a
synthetic node-log stream that triggers IP-limit detection.

---

## Configuration

All settings live in `.env` (see `.env.example`). Runtime settings that can be
changed from the **Settings** tab are stored in the database:

- Marzban connection (validated before saving; password/token encrypted at rest).
- IP-limit policy (window, grace, block minutes, max violations, action, auto-unblock, test mode).
- Telegram (bot token, control channel, send-to-user/channel toggles, message templates).
- Log masking (tokens / UUIDs / subscription links) and custom parser regex.

---

## Tests

```bash
cd backend
source .venv/bin/activate
pytest
```

Covers: user categorization, usage calculations, IP-limit policy state machine,
log/note parsing, and Marzban API-client error handling (404 → feature-unavailable,
401 → auth error, pagination, WS URL building).

---

## Relationship to Marzban / License

This panel **does not change** the Marzban core. It only consumes the official
REST + WebSocket API. Blocking is done by setting a user's status to `disabled`
via the API and is fully reversible (the previous status is restored on unblock).

Because it integrates closely with Marzban (AGPL-3.0), this project is released
under **AGPL-3.0** for license compatibility. See `LICENSE`.
