import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _parse_csv(value: str, default: list[str]) -> list[str]:
    if not value:
        return default
    return [item.strip() for item in value.split(",") if item.strip()]


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-insecure-secret-change-in-production")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", SECRET_KEY)
    JWT_EXPIRES_MINUTES = int(os.getenv("JWT_EXPIRES_MINUTES", "60"))

    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        f"sqlite:///{(BASE_DIR / 'dev_community_halls.db').as_posix()}",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
    }

    ALLOWED_ORIGINS = _parse_csv(
        os.getenv("ALLOWED_ORIGINS", ""),
        ["http://localhost:5173", "http://127.0.0.1:5173"],
    )

    # ElevenLabs webhook configuration (server-side secret only)
    ELEVENLABS_WEBHOOK_SECRET = os.getenv("ELEVENLABS_WEBHOOK_SECRET", "")
    ELEVENLABS_ALLOWED_ORIGINS = _parse_csv(
        os.getenv("ELEVENLABS_ALLOWED_ORIGINS", ""),
        ["https://elevenlabs.io", "http://localhost:5173"],
    )
    ELEVENLABS_REQUIRE_ORIGIN = os.getenv("ELEVENLABS_REQUIRE_ORIGIN", "false").lower() == "true"

    # OTP settings
    OTP_HASH_SECRET = os.getenv("OTP_HASH_SECRET", SECRET_KEY)
    OTP_EXPIRY_MINUTES = int(os.getenv("OTP_EXPIRY_MINUTES", "5"))
    OTP_MAX_ATTEMPTS = int(os.getenv("OTP_MAX_ATTEMPTS", "5"))
    OTP_RESEND_COOLDOWN_SECONDS = int(os.getenv("OTP_RESEND_COOLDOWN_SECONDS", "60"))
    SMS_PROVIDER = os.getenv("SMS_PROVIDER", "console")

    # Document uploads & OCR
    UPLOAD_FOLDER = str((BASE_DIR / os.getenv("UPLOAD_FOLDER", "uploads")).resolve())
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_UPLOAD_SIZE_MB", "5")) * 1024 * 1024
    ALLOWED_DOCUMENT_EXTENSIONS = {"png", "jpg", "jpeg", "pdf", "webp"}
    OCR_MIN_CONFIDENCE = float(os.getenv("OCR_MIN_CONFIDENCE", "65"))

    # Payment verification (Razorpay test-mode ready)
    PAYMENT_WEBHOOK_SECRET = os.getenv("PAYMENT_WEBHOOK_SECRET", "dev-payment-secret-change-me")
    PAYMENT_CURRENCY = os.getenv("PAYMENT_CURRENCY", "INR")
    RAZORPAY_KEY_ID = os.getenv("RAZORPAY_KEY_ID", "")
    RAZORPAY_KEY_SECRET = os.getenv("RAZORPAY_KEY_SECRET", "")
    RAZORPAY_WEBHOOK_SECRET = os.getenv("RAZORPAY_WEBHOOK_SECRET", PAYMENT_WEBHOOK_SECRET)

    # Booking draft lifetime & automatic booking expiry
    BOOKING_DRAFT_EXPIRY_HOURS = int(os.getenv("BOOKING_DRAFT_EXPIRY_HOURS", "24"))
    BOOKING_PAYMENT_EXPIRY_MINUTES = int(os.getenv("BOOKING_PAYMENT_EXPIRY_MINUTES", "15"))
    EXPIRY_SCHEDULER_ENABLED = os.getenv("EXPIRY_SCHEDULER_ENABLED", "true").lower() == "true"
    EXPIRY_SCHEDULER_INTERVAL_SECONDS = int(os.getenv("EXPIRY_SCHEDULER_INTERVAL_SECONDS", "60"))


class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SECRET_KEY = "test-secret-key"
    JWT_SECRET_KEY = "test-jwt-secret-key"
    OTP_HASH_SECRET = "test-otp-hash-secret"
    ELEVENLABS_WEBHOOK_SECRET = "test-elevenlabs-webhook-secret"
    PAYMENT_WEBHOOK_SECRET = "test-payment-webhook-secret"
    OTP_RESEND_COOLDOWN_SECONDS = 60
    OTP_MAX_ATTEMPTS = 3
    OTP_EXPIRY_MINUTES = 5
    BOOKING_PAYMENT_EXPIRY_MINUTES = 15
    EXPIRY_SCHEDULER_ENABLED = False
    SQLALCHEMY_ENGINE_OPTIONS = {}
