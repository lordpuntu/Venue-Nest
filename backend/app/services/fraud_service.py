from app.extensions import db
from app.models import FraudAlert


def log_fraud_alert(
    rule_code: str,
    description: str,
    severity: str = "medium",
    user_id: int | None = None,
    booking_id: int | None = None,
    voice_session_id: int | None = None,
    metadata: dict | None = None,
) -> FraudAlert:
    alert = FraudAlert(
        user_id=user_id,
        booking_id=booking_id,
        voice_session_id=voice_session_id,
        rule_code=rule_code,
        severity=severity,
        description=description,
        metadata_json=metadata or {},
    )
    db.session.add(alert)
    db.session.commit()
    return alert
