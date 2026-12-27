from datetime import datetime, timezone
from flask import Blueprint, jsonify, request

from app.extensions import db
from app.models import FraudAlert
from app.services.auth_service import require_role

fraud_bp = Blueprint("fraud", __name__, url_prefix="/api/fraud-alerts")


@fraud_bp.get("")
@require_role("admin")
def list_fraud_alerts():
    status = request.args.get("status")
    query = FraudAlert.query
    if status:
        query = query.filter_by(status=status)
    alerts = query.order_by(FraudAlert.created_at.desc()).all()
    return jsonify({"fraud_alerts": [a.to_dict() for a in alerts]}), 200


@fraud_bp.post("/<int:alert_id>/resolve")
@require_role("admin")
def resolve_alert(alert_id: int):
    alert = db.session.get(FraudAlert, alert_id)
    if not alert:
        return jsonify({"error": "Fraud alert not found."}), 404
    alert.status = "resolved"
    alert.resolved_at = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify({"fraud_alert": alert.to_dict()}), 200
