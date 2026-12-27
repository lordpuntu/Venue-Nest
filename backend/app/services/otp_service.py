from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import secrets
from flask import current_app

from app.extensions import db
from app.models import OtpRecord, User
from app.services.fraud_service import log_fraud_alert
from app.services.notification_service import create_notification

ALLOWED_OTP_PURPOSES = ("booking_confirmation", "document_verification")


def _utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _hash_otp(otp_code: str, salt: str) -> str:
    secret = current_app.config["OTP_HASH_SECRET"].encode("utf-8")
    msg = f"{salt}:{otp_code}".encode("utf-8")
    return hmac.new(secret, msg, hashlib.sha256).hexdigest()


def _deliver_sms(phone: str, message: str) -> None:
    provider = current_app.config.get("SMS_PROVIDER", "console")
    if provider == "console":
        if current_app.config.get("TESTING"):
            current_app.logger.info("SMS_CONSOLE to=%s msg=%s", phone, message)
        else:
            current_app.logger.info("SMS_CONSOLE to=%s msg=[REDACTED_OTP_MESSAGE]", phone)
    else:
        # Production SMS provider integration hook (e.g. Twilio / AWS SNS)
        current_app.logger.info("SMS_DISPATCH provider=%s to=%s", provider, phone)


def issue_otp(
    user: User,
    purpose: str,
    reference_type: str | None = None,
    reference_id: int | None = None,
) -> tuple[OtpRecord, str]:
    if purpose not in ALLOWED_OTP_PURPOSES:
        raise ValueError(f"Invalid OTP purpose. Must be one of: {', '.join(ALLOWED_OTP_PURPOSES)}.")

    now = datetime.now(timezone.utc)
    latest = (
        OtpRecord.query.filter_by(
            user_id=user.id,
            purpose=purpose,
            reference_type=reference_type,
            reference_id=reference_id,
            is_invalidated=False,
        )
        .order_by(OtpRecord.created_at.desc())
        .first()
    )
    if latest and _utc(latest.resend_available_at) > now:
        remaining = int((_utc(latest.resend_available_at) - now).total_seconds()) + 1
        raise PermissionError(f"Please wait {remaining} seconds before requesting a new OTP.")

    # Invalidate older active OTPs for the same user+purpose
    OtpRecord.query.filter_by(
        user_id=user.id,
        purpose=purpose,
        reference_type=reference_type,
        reference_id=reference_id,
        is_invalidated=False,
        consumed_at=None,
    ).update({"is_invalidated": True})

    otp_code = f"{secrets.randbelow(1_000_000):06d}"
    salt = secrets.token_hex(16)
    otp_hash = _hash_otp(otp_code, salt)
    expiry_minutes = current_app.config["OTP_EXPIRY_MINUTES"]
    cooldown_seconds = current_app.config["OTP_RESEND_COOLDOWN_SECONDS"]

    record = OtpRecord(
        user_id=user.id,
        phone=user.phone,
        purpose=purpose,
        reference_type=reference_type,
        reference_id=reference_id,
        otp_hash=otp_hash,
        salt=salt,
        max_attempts=current_app.config["OTP_MAX_ATTEMPTS"],
        resend_available_at=now + timedelta(seconds=cooldown_seconds),
        expires_at=now + timedelta(minutes=expiry_minutes),
    )
    db.session.add(record)
    create_notification(
        user_id=user.id,
        channel="sms",
        category="otp",
        title=f"OTP for {purpose.replace('_', ' ')}",
        message=f"A 6-digit verification code was sent to {user.phone} (expires in {expiry_minutes} minutes).",
    )
    db.session.commit()

    _deliver_sms(
        user.phone,
        f"Your {purpose.replace('_', ' ')} OTP is {otp_code}. Valid for {expiry_minutes} minutes.",
    )
    return record, otp_code


def verify_otp(
    user: User,
    purpose: str,
    otp_code: str,
    reference_type: str | None = None,
    reference_id: int | None = None,
) -> OtpRecord:
    if purpose not in ALLOWED_OTP_PURPOSES:
        raise ValueError(f"Invalid OTP purpose. Must be one of: {', '.join(ALLOWED_OTP_PURPOSES)}.")

    code = (otp_code or "").strip()
    if len(code) != 6 or not code.isdigit():
        raise ValueError("OTP must be a 6-digit numeric code.")

    query = OtpRecord.query.filter_by(
        user_id=user.id,
        purpose=purpose,
        is_invalidated=False,
        consumed_at=None,
    )
    if reference_type is not None:
        query = query.filter_by(reference_type=reference_type)
    if reference_id is not None:
        query = query.filter_by(reference_id=reference_id)

    record = query.order_by(OtpRecord.created_at.desc()).first()
    if not record:
        raise LookupError("No active OTP found for this purpose.")

    now = datetime.now(timezone.utc)
    if _utc(record.expires_at) < now:
        record.is_invalidated = True
        db.session.commit()
        raise TimeoutError("OTP has expired. Please request a new code.")

    if record.attempts >= record.max_attempts:
        record.is_invalidated = True
        db.session.commit()
        log_fraud_alert(
            rule_code="OTP_MAX_ATTEMPTS_EXCEEDED",
            severity="high",
            description=f"User {user.id} exceeded OTP attempts for {purpose}.",
            user_id=user.id,
            metadata={"purpose": purpose, "otp_record_id": record.id},
        )
        raise PermissionError("Maximum OTP attempts exceeded. Please request a new OTP.")

    expected = _hash_otp(code, record.salt)
    if not hmac.compare_digest(expected, record.otp_hash):
        record.attempts += 1
        db.session.commit()
        if record.attempts >= record.max_attempts:
            record.is_invalidated = True
            db.session.commit()
            log_fraud_alert(
                rule_code="OTP_MAX_ATTEMPTS_EXCEEDED",
                severity="high",
                description=f"User {user.id} exhausted OTP attempts for {purpose}.",
                user_id=user.id,
                metadata={"purpose": purpose, "otp_record_id": record.id},
            )
            raise PermissionError("Maximum OTP attempts exceeded. Please request a new OTP.")
        remaining = record.max_attempts - record.attempts
        raise PermissionError(f"Invalid OTP. {remaining} attempts remaining.")

    record.verified_at = now
    record.consumed_at = now
    user.mobile_verified = True
    # IMPORTANT: OTP verifies mobile ownership ONLY — never document authenticity.
    db.session.commit()
    return record
