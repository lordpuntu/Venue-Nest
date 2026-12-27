import hmac
from flask import current_app, request

from app.extensions import db
from app.models import VoiceSession
from app.services.fraud_service import log_fraud_alert


def verify_elevenlabs_webhook_request() -> tuple[bool, str | None]:
    expected_secret = current_app.config.get("ELEVENLABS_WEBHOOK_SECRET", "")
    if not expected_secret:
        return False, "Webhook secret is not configured on the server."

    provided = (
        request.headers.get("X-ElevenLabs-Secret")
        or request.headers.get("X-Webhook-Secret")
        or ""
    ).strip()

    if not provided or not hmac.compare_digest(provided, expected_secret):
        log_fraud_alert(
            rule_code="ELEVENLABS_INVALID_WEBHOOK_SECRET",
            severity="high",
            description="Rejected ElevenLabs webhook call with missing or invalid secret.",
            metadata={"path": request.path, "origin": request.headers.get("Origin")},
        )
        return False, "Invalid webhook secret."

    if current_app.config.get("ELEVENLABS_REQUIRE_ORIGIN", False):
        origin = (request.headers.get("Origin") or "").strip().rstrip("/")
        allowed = [o.rstrip("/") for o in current_app.config.get("ELEVENLABS_ALLOWED_ORIGINS", [])]
        if not origin or origin not in allowed:
            return False, "Origin not allowed."

    return True, None


def get_or_create_voice_session(
    external_session_id: str | None,
    channel: str = "elevenlabs_voice",
    collected_context: dict | None = None,
) -> VoiceSession | None:
    if not external_session_id:
        return None
    session = VoiceSession.query.filter_by(external_session_id=external_session_id).first()
    if not session:
        session = VoiceSession(
            external_session_id=external_session_id[:120],
            is_anonymous=True,
            origin=request.headers.get("Origin"),
            channel=channel,
            collected_context=collected_context or {},
        )
        db.session.add(session)
        db.session.commit()
    elif collected_context:
        merged = dict(session.collected_context or {})
        merged.update(collected_context)
        session.collected_context = merged
        db.session.commit()
    return session
