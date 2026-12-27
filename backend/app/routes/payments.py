from datetime import datetime, timezone
import hashlib
import hmac
from flask import Blueprint, current_app, g, jsonify, request

from app.extensions import db
from app.models import Booking, HallOwner, Payment
from app.services.auth_service import require_auth, require_role
from app.services.payment_service import create_payment_order, verify_payment

payments_bp = Blueprint("payments", __name__, url_prefix="/api/payments")


@payments_bp.get("")
@require_auth
def list_my_payments():
    if g.current_user.role == "admin":
        items = Payment.query.order_by(Payment.created_at.desc()).all()
    else:
        items = (
            Payment.query.filter_by(user_id=g.current_user.id)
            .order_by(Payment.created_at.desc())
            .all()
        )
    return jsonify({"payments": [p.to_dict() for p in items]}), 200


@payments_bp.post("/create-order")
@require_auth
def create_order():
    data = request.get_json(silent=True) or {}
    booking_id = data.get("booking_id")
    if not booking_id:
        return jsonify({"error": "booking_id is required."}), 400

    try:
        booking_id_int = int(booking_id)
    except (TypeError, ValueError):
        return jsonify({"error": "booking_id must be an integer."}), 400

    booking = db.session.get(Booking, booking_id_int)
    if not booking:
        return jsonify({"error": "Booking not found."}), 404

    try:
        payment = create_payment_order(g.current_user, booking)
    except PermissionError as exc:
        return jsonify({"error": str(exc)}), 403

    return jsonify(
        {
            "payment": payment.to_dict(),
            "gateway": {
                "provider": "razorpay" if current_app.config.get("RAZORPAY_KEY_ID") else "hmac_test_gateway",
                "razorpay_key_id": current_app.config.get("RAZORPAY_KEY_ID") or None,
                "mode": "test",
            },
        }
    ), 201


@payments_bp.post("/verify")
@require_auth
def verify():
    data = request.get_json(silent=True) or {}
    order_id = (data.get("provider_order_id") or "").strip()
    payment_id = (data.get("provider_payment_id") or "").strip()
    signature = (data.get("signature") or "").strip()
    if not order_id or not payment_id or not signature:
        return jsonify({"error": "provider_order_id, provider_payment_id, and signature are required."}), 400

    try:
        payment = verify_payment(g.current_user, order_id, payment_id, signature)
    except LookupError as exc:
        return jsonify({"error": str(exc)}), 404
    except PermissionError as exc:
        return jsonify({"error": str(exc)}), 403

    return jsonify({"payment": payment.to_dict(), "verified": True}), 200


@payments_bp.post("/webhook")
def razorpay_webhook():
    """Razorpay / HMAC webhook receiver with signature verification and idempotency."""
    raw_body = request.get_data()
    provided_sig = (request.headers.get("X-Razorpay-Signature") or "").strip()
    secret_str = (current_app.config.get("RAZORPAY_WEBHOOK_SECRET") or "").strip()
    if not secret_str:
        return jsonify({"error": "Webhook secret is not configured."}), 503
    secret = secret_str.encode("utf-8")
    expected_sig = hmac.new(secret, raw_body, hashlib.sha256).hexdigest()

    if not provided_sig or not hmac.compare_digest(provided_sig, expected_sig):
        return jsonify({"error": "Invalid webhook signature."}), 401

    payload = request.get_json(silent=True) or {}
    order_id = payload.get("provider_order_id") or ""
    payment_id = payload.get("provider_payment_id") or ""
    if not order_id:
        return jsonify({"error": "Missing provider_order_id."}), 400

    payment = Payment.query.filter_by(provider_order_id=order_id).first()
    if not payment:
        return jsonify({"error": "Payment record not found."}), 404
    if payment.signature_verified:
        return jsonify({"status": "already_processed"}), 200

    booking_query = db.session.query(Booking).filter(Booking.id == payment.booking_id)
    if db.engine.dialect.name != "sqlite":
        booking_query = booking_query.with_for_update()
    booking = booking_query.first()

    now = datetime.now(timezone.utc)
    if booking and booking.status == "expired":
        payment.provider_payment_id = payment_id or payment.provider_payment_id
        payment.status = "late_manual_review"
        payment.signature_verified = True
        payment.verified_at = now
        db.session.commit()
        return jsonify({"status": "late_manual_review", "payment": payment.to_dict()}), 200

    payment.provider_payment_id = payment_id or payment.provider_payment_id
    payment.status = "verified"
    payment.signature_verified = True
    payment.verified_at = now
    if booking:
        booking.payment_verified = True
    db.session.commit()
    return jsonify({"status": "processed", "payment": payment.to_dict()}), 200


@payments_bp.post("/<int:payment_id>/refund")
@require_role("owner", "admin")
def refund_payment(payment_id: int):
    payment = db.session.get(Payment, payment_id)
    if not payment:
        return jsonify({"error": "Payment not found."}), 404
    if g.current_user.role == "owner":
        owner = HallOwner.query.filter_by(user_id=g.current_user.id).first()
        if not owner or not payment.booking or payment.booking.hall.owner_id != owner.id:
            return jsonify({"error": "You are not authorized to refund this booking's payment."}), 403
    if payment.status != "verified":
        return jsonify({"error": "Only verified payments can be refunded."}), 400
    payment.status = "refunded"
    db.session.commit()
    return jsonify({"payment": payment.to_dict()}), 200
