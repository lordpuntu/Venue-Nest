from datetime import datetime, timezone
import hashlib
import hmac
import secrets
from decimal import Decimal
from flask import current_app

from app.extensions import db
from app.models import Booking, Payment, User
from app.services.fraud_service import log_fraud_alert
from app.services.notification_service import create_notification


def compute_payment_signature(order_id: str, payment_id: str, amount_paise: int) -> str:
    secret = current_app.config["PAYMENT_WEBHOOK_SECRET"].encode("utf-8")
    payload = f"{order_id}|{payment_id}|{amount_paise}".encode("utf-8")
    return hmac.new(secret, payload, hashlib.sha256).hexdigest()


def create_payment_order(user: User, booking: Booking) -> Payment:
    if booking.user_id != user.id:
        raise PermissionError("You do not own this booking.")

    # Never trust client-supplied amounts: always use server-computed booking.total_amount
    order_id = f"ord_{secrets.token_hex(12)}"
    payment = Payment(
        user_id=user.id,
        booking_id=booking.id,
        provider="hmac_gateway",
        provider_order_id=order_id,
        amount=Decimal(str(booking.total_amount)),
        currency=current_app.config["PAYMENT_CURRENCY"],
        status="created",
        signature_verified=False,
    )
    db.session.add(payment)
    db.session.commit()
    return payment


def verify_payment(
    user: User,
    order_id: str,
    payment_id: str,
    signature: str,
) -> Payment:
    payment = Payment.query.filter_by(provider_order_id=order_id).first()
    if not payment:
        raise LookupError("Payment order not found.")
    if payment.user_id != user.id:
        raise PermissionError("Payment order does not belong to this user.")
    if payment.signature_verified:
        return payment

    amount_paise = int(round(float(payment.amount) * 100))
    expected_sig = compute_payment_signature(order_id, payment_id, amount_paise)
    if not hmac.compare_digest(expected_sig, (signature or "").strip()):
        payment.status = "failed"
        db.session.commit()
        log_fraud_alert(
            rule_code="PAYMENT_SIGNATURE_MISMATCH",
            severity="critical",
            description=f"Invalid payment signature submitted for order {order_id}.",
            user_id=user.id,
            booking_id=payment.booking_id,
            metadata={"order_id": order_id, "payment_id": payment_id},
        )
        raise PermissionError("Payment signature verification failed.")

    now = datetime.now(timezone.utc)
    booking = db.session.query(Booking).filter(Booking.id == payment.booking_id)
    if db.engine.dialect.name != "sqlite":
        booking = booking.with_for_update()
    booking = booking.first()

    # Race-safety: if the booking already expired, do NOT auto-confirm it.
    if booking and booking.status == "expired":
        payment.provider_payment_id = payment_id
        payment.signature_verified = True
        payment.status = "late_manual_review"
        payment.verified_at = now
        create_notification(
            user_id=user.id,
            channel="in_app",
            category="payment",
            title=f"Late payment received for {booking.booking_code}",
            message=(
                f"Payment of {payment.currency} {float(payment.amount):.2f} was received after "
                f"booking {booking.booking_code} expired. It has NOT been auto-confirmed and is "
                "queued for manual review or refund."
            ),
        )
        db.session.commit()
        return payment

    payment.provider_payment_id = payment_id
    payment.signature_verified = True
    payment.status = "verified"
    payment.verified_at = now

    if booking:
        booking.payment_verified = True
        create_notification(
            user_id=user.id,
            channel="in_app",
            category="payment",
            title="Payment verified",
            message=f"Payment of {payment.currency} {float(payment.amount):.2f} verified for booking {booking.booking_code}.",
        )
    db.session.commit()
    return payment
