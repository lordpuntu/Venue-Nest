# Environment Variables Reference

## Backend (`backend/.env`)

Never commit `.env` files to source control. Copy `backend/.env.example` to `backend/.env`.

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `FLASK_ENV` | No | `development` | Runtime environment (`development` / `production`). |
| `FLASK_DEBUG` | No | `0` | Keep `0` in production. |
| `SECRET_KEY` | Yes | dev placeholder | Flask secret key (use a long random string). |
| `JWT_SECRET_KEY` | Yes | `SECRET_KEY` | Secret used to sign customer/owner/admin JWTs. |
| `JWT_EXPIRES_MINUTES` | No | `60` | Access token expiration time in minutes. |
| `DATABASE_URL` | Yes (prod) | local SQLite | SQLAlchemy URI, e.g. `mysql+pymysql://user:pass@localhost:3306/community_hall_booking?charset=utf8mb4`. |
| `ALLOWED_ORIGINS` | Yes (prod) | `http://localhost:5173,...` | Comma-separated approved CORS origins. |
| `ELEVENLABS_WEBHOOK_SECRET` | Yes | `""` | Shared secret verified via `X-ElevenLabs-Secret` header on all ElevenLabs webhook routes. Never expose in frontend. |
| `ELEVENLABS_ALLOWED_ORIGINS` | No | `https://elevenlabs.io,...` | Approved origins for webhook calls. |
| `ELEVENLABS_REQUIRE_ORIGIN` | No | `false` | When `true`, rejects webhook calls missing an approved `Origin` header. |
| `OTP_HASH_SECRET` | Yes | `SECRET_KEY` | HMAC-SHA256 secret used to hash 6-digit SMS OTP codes. |
| `OTP_EXPIRY_MINUTES` | No | `5` | OTP expiry duration in minutes. |
| `OTP_MAX_ATTEMPTS` | No | `5` | Maximum failed verification attempts before lockout and fraud alert. |
| `OTP_RESEND_COOLDOWN_SECONDS` | No | `60` | Minimum wait between OTP requests for the same user and purpose. |
| `SMS_PROVIDER` | No | `console` | `console` logs OTPs for dev/testing; configure provider integration in production. |
| `UPLOAD_FOLDER` | No | `uploads` | Directory for uploaded documents (stored under UUID filenames). |
| `MAX_UPLOAD_SIZE_MB` | No | `5` | Maximum allowed upload size in megabytes. |
| `OCR_MIN_CONFIDENCE` | No | `65` | Minimum average Tesseract confidence required to avoid manual review. |
| `PAYMENT_WEBHOOK_SECRET` | Yes | dev placeholder | HMAC-SHA256 secret used to verify backend payment signatures. |
| `PAYMENT_CURRENCY` | No | `INR` | Default payment currency code. |
| `BOOKING_DRAFT_EXPIRY_HOURS` | No | `24` | Lifetime of unconfirmed booking drafts. |

## Frontend (`frontend/.env`)

Only public configuration belongs in `frontend/.env`. **Never place API keys or webhook secrets in `VITE_*` variables.**

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `VITE_API_BASE_URL` | No | `/api` | Base URL for Flask REST API (e.g. `http://localhost:5000/api`). |
| `VITE_ELEVENLABS_AGENT_ID` | Yes (for voice) | none | Public ElevenLabs Conversational AI Agent ID passed to `<elevenlabs-convai>`. |
