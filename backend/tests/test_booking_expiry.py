from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import json

from app.extensions import db
from app.models import Booking, Notification, Payment
from app.services.expiry_service import expire_unpaid_bookings
from app.services.payment_service import compute_payment_signature


def _create_pending_booking(client, headers, hall_id, event_date="2027-08-10", start_time="10:00", end_time="16:00"):
    dr = client.post(
        "/api/booking-drafts",
        headers=headers,
        json={
            "hall_id": hall_id,
            "event_type": "wedding",
            "event_date": event_date,
            "start_time": start_time,
            "end_time": end_time,
            "guest_count": 150,
        },
    )
    assert dr.status_code == 201
    draft_code = dr.get_json()["draft"]["draft_code"]
    bkg = client.post(f"/api/bookings/from-draft/{draft_code}", headers=headers)
    assert bkg.status_code == 201
    return bkg.get_json()["booking"]


def test_pending_booking_has_deadline_and_blocks_slot(client, customer_headers, hall_id):
    booking = _create_pending_booking(client, customer_headers, hall_id, "2027-08-11")
    assert booking["status"] == "pending_verification"
    assert booking["payment_deadline"] is not None

    # Another booking for the same overlapping slot MUST be rejected while pending
    avail = client.get(
        f"/api/halls/{hall_id}/availability?event_date=2027-08-11&start_time=12:00&end_time=18:00"
    )
    assert avail.status_code == 200
    assert avail.get_json()["available"] is False

    conflict_dr = client.post(
        "/api/booking-drafts",
        headers=customer_headers,
        json={
            "hall_id": hall_id,
            "event_type": "conference",
            "event_date": "2027-08-11",
            "start_time": "12:00",
            "end_time": "18:00",
            "guest_count": 100,
        },
    )
    assert conflict_dr.status_code == 409


def test_unpaid_booking_expires_releases_slot_and_notifies(client, customer_headers, hall_id, app):
    booking = _create_pending_booking(client, customer_headers, hall_id, "2027-08-12")
    booking_id = booking["id"]

    with app.app_context():
        b = db.session.get(Booking, booking_id)
        b.payment_deadline = datetime.now(timezone.utc) - timedelta(minutes=1)
        db.session.commit()

        expired = expire_unpaid_bookings()
        assert expired == 1

        refreshed = db.session.get(Booking, booking_id)
        assert refreshed.status == "expired"
        assert refreshed.expired_at is not None

        notifs = Notification.query.filter_by(user_id=refreshed.user_id, category="booking_expiry").all()
        assert len(notifs) == 1
        assert "has expired" in notifs[0].message

    # Slot is now released and can be booked again
    avail = client.get(
        f"/api/halls/{hall_id}/availability?event_date=2027-08-12&start_time=10:00&end_time=16:00"
    )
    assert avail.status_code == 200
    assert avail.get_json()["available"] is True

    rebook = _create_pending_booking(client, customer_headers, hall_id, "2027-08-12")
    assert rebook["status"] == "pending_verification"


def test_paid_booking_does_not_expire(client, customer_headers, hall_id, app):
    booking = _create_pending_booking(client, customer_headers, hall_id, "2027-08-13")
    booking_id = booking["id"]

    # Verify OTP without any online payment
    otp_req = client.post(
        "/api/otp/request",
        headers=customer_headers,
        json={"purpose": "booking_confirmation", "reference_type": "booking", "reference_id": booking_id},
    )
    otp_code = otp_req.get_json()["dev_preview_code"]
    ver = client.post(
        "/api/otp/verify",
        headers=customer_headers,
        json={
            "purpose": "booking_confirmation",
            "code": otp_code,
            "reference_type": "booking",
            "reference_id": booking_id,
            "booking_id": booking_id,
        },
    )
    assert ver.status_code == 200

    with app.app_context():
        b = db.session.get(Booking, booking_id)
        b.payment_deadline = datetime.now(timezone.utc) - timedelta(minutes=5)
        db.session.commit()

        assert expire_unpaid_bookings() == 0
        assert db.session.get(Booking, booking_id).status != "expired"


def test_late_payment_after_expiry_is_flagged_not_confirmed(client, customer_headers, hall_id, app):
    booking = _create_pending_booking(client, customer_headers, hall_id, "2027-08-14")
    booking_id = booking["id"]

    ord_res = client.post("/api/payments/create-order", headers=customer_headers, json={"booking_id": booking_id})
    payment = ord_res.get_json()["payment"]

    with app.app_context():
        b = db.session.get(Booking, booking_id)
        b.payment_deadline = datetime.now(timezone.utc) - timedelta(minutes=2)
        db.session.commit()
        assert expire_unpaid_bookings() == 1

    # Simulate late Razorpay webhook arriving after booking already expired
    body = json.dumps(
        {"provider_order_id": payment["provider_order_id"], "provider_payment_id": "pay_late_wh"}
    ).encode("utf-8")
    secret = app.config["RAZORPAY_WEBHOOK_SECRET"].encode("utf-8")
    sig = hmac.new(secret, body, hashlib.sha256).hexdigest()

    wh = client.post(
        "/api/payments/webhook",
        data=body,
        content_type="application/json",
        headers={"X-Razorpay-Signature": sig},
    )
    assert wh.status_code == 200
    assert wh.get_json()["status"] == "late_manual_review"

    with app.app_context():
        b = db.session.get(Booking, booking_id)
        assert b.status == "expired"
        assert b.payment_verified is False
        p = Payment.query.filter_by(provider_order_id=payment["provider_order_id"]).first()
        assert p.status == "late_manual_review"


def test_admin_dashboard_exposes_expiry_stats(client, customer_headers, admin_headers, hall_id):
    _create_pending_booking(client, customer_headers, hall_id, "2027-08-15")
    res = client.get("/api/admin/dashboard", headers=admin_headers)
    assert res.status_code == 200
    stats = res.get_json()["stats"]
    assert stats["pending_payment_bookings"] >= 1
    assert "expired_bookings" in stats
