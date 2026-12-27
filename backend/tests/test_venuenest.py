import hashlib
import hmac
import json
import pytest
from app.extensions import db
from app.models import Booking, Payment


def test_contact_submission_and_admin_listing(client, admin_headers, customer_headers):
    bad = client.post("/api/contact", json={"name": "A", "email": "bad", "subject": "Hi", "message": "Short"})
    assert bad.status_code == 400

    ok = client.post(
        "/api/contact",
        json={
            "name": "Priya Rao",
            "email": "priya@example.com",
            "phone": "+919876543210",
            "subject": "Venue Inquiry",
            "message": "I would like more details about wedding packages.",
        },
    )
    assert ok.status_code == 201

    assert client.get("/api/contact", headers=customer_headers).status_code == 403
    admin_list = client.get("/api/contact", headers=admin_headers)
    assert admin_list.status_code == 200
    assert len(admin_list.get_json()["inquiries"]) == 1


def test_owner_and_admin_dashboards_and_rbac(client, customer_headers, owner_headers, admin_headers):
    # Customer blocked from owner & admin dashboards
    assert client.get("/api/owner/dashboard", headers=customer_headers).status_code == 403
    assert client.get("/api/admin/dashboard", headers=customer_headers).status_code == 403
    assert client.get("/api/admin/dashboard", headers=owner_headers).status_code == 403

    # Owner creates a new real venue
    create_res = client.post(
        "/api/owner/halls",
        headers=owner_headers,
        json={
            "name": "Horizon Event Pavilion",
            "city": "Bengaluru",
            "locality": "Hebbal",
            "address": "10 Lake Road, Hebbal",
            "description": "Modern hall.",
            "capacity": 320,
            "full_day_rate": 38000,
            "facilities": ["Air Conditioning", "Parking"],
        },
    )
    assert create_res.status_code == 201
    new_hall_id = create_res.get_json()["hall"]["id"]
    assert create_res.get_json()["hall"]["is_demo"] is False

    owner_dash = client.get("/api/owner/dashboard", headers=owner_headers)
    assert owner_dash.status_code == 200
    assert owner_dash.get_json()["stats"]["total_venues"] == 2

    admin_dash = client.get("/api/admin/dashboard", headers=admin_headers)
    assert admin_dash.status_code == 200
    assert admin_dash.get_json()["stats"]["total_venues"] == 2

    # Admin toggles venue approval
    toggled = client.post(
        f"/api/admin/halls/{new_hall_id}/approval",
        headers=admin_headers,
        json={"is_active": False},
    )
    assert toggled.status_code == 200
    assert toggled.get_json()["hall"]["is_active"] is False


def test_razorpay_webhook_signature_idempotency_and_review_flow(
    client, customer_headers, owner_headers, hall_id, app
):
    dr = client.post(
        "/api/booking-drafts",
        headers=customer_headers,
        json={
            "hall_id": hall_id,
            "event_type": "wedding",
            "event_date": "2027-06-15",
            "start_time": "10:00",
            "end_time": "18:00",
            "guest_count": 200,
        },
    )
    draft_code = dr.get_json()["draft"]["draft_code"]
    bkg = client.post(f"/api/bookings/from-draft/{draft_code}", headers=customer_headers).get_json()["booking"]
    booking_id = bkg["id"]

    # Review blocked before confirmation
    blocked_rev = client.post(
        "/api/reviews",
        headers=customer_headers,
        json={"booking_id": booking_id, "rating": 5, "comment": "Too early review."},
    )
    assert blocked_rev.status_code == 403

    # Create payment order
    pay_res = client.post("/api/payments/create-order", headers=customer_headers, json={"booking_id": booking_id})
    assert pay_res.status_code == 201
    order_id = pay_res.get_json()["payment"]["provider_order_id"]

    # Reject invalid webhook signature
    bad_wh = client.post(
        "/api/payments/webhook",
        data=json.dumps({"provider_order_id": order_id, "provider_payment_id": "pay_wh_1"}),
        content_type="application/json",
        headers={"X-Razorpay-Signature": "invalid"},
    )
    assert bad_wh.status_code == 401

    # Accept valid webhook signature & verify idempotency
    body = json.dumps({"provider_order_id": order_id, "provider_payment_id": "pay_wh_1"}).encode("utf-8")
    secret = app.config["RAZORPAY_WEBHOOK_SECRET"].encode("utf-8")
    sig = hmac.new(secret, body, hashlib.sha256).hexdigest()

    wh1 = client.post("/api/payments/webhook", data=body, content_type="application/json", headers={"X-Razorpay-Signature": sig})
    assert wh1.status_code == 200
    assert wh1.get_json()["status"] == "processed"

    wh2 = client.post("/api/payments/webhook", data=body, content_type="application/json", headers={"X-Razorpay-Signature": sig})
    assert wh2.status_code == 200
    assert wh2.get_json()["status"] == "already_processed"

    # Mark booking confirmed and post review
    with app.app_context():
        b = db.session.get(Booking, booking_id)
        b.status = "confirmed"
        db.session.commit()

    rev_ok = client.post(
        "/api/reviews",
        headers=customer_headers,
        json={"booking_id": booking_id, "rating": 5, "comment": "Wonderful venue and smooth service."},
    )
    assert rev_ok.status_code == 201

    # Duplicate review rejected
    rev_dup = client.post(
        "/api/reviews",
        headers=customer_headers,
        json={"booking_id": booking_id, "rating": 4, "comment": "Second attempt should fail."},
    )
    assert rev_dup.status_code == 409

    # Refund endpoint works for owner
    with app.app_context():
        pay_id = Payment.query.filter_by(provider_order_id=order_id).first().id
    refund = client.post(f"/api/payments/{pay_id}/refund", headers=owner_headers)
    assert refund.status_code == 200
    assert refund.get_json()["payment"]["status"] == "refunded"

from datetime import datetime, timedelta, timezone

from app.models import BookingDraft, HallFacility


def test_booking_draft_preserves_selected_facilities_and_quote(
    client, customer_headers, hall_id, app
):
    with app.app_context():
        facility = HallFacility.query.filter_by(hall_id=hall_id).first()
        assert facility is not None
        facility_id = facility.id

    response = client.post(
        "/api/booking-drafts",
        headers=customer_headers,
        json={
            "hall_id": hall_id,
            "event_type": "wedding",
            "event_date": "2027-07-20",
            "start_time": "10:00",
            "end_time": "14:00",
            "guest_count": 100,
            "facility_ids": [facility_id],
        },
    )
    assert response.status_code == 201

    draft_data = response.get_json()["draft"]
    draft_code = draft_data["draft_code"]
    quoted_total = draft_data["quoted_total"]

    with app.app_context():
        draft = BookingDraft.query.filter_by(draft_code=draft_code).first()
        assert draft is not None
        assert draft.selected_facility_ids == [facility_id]

    converted = client.post(
        f"/api/bookings/from-draft/{draft_code}",
        headers=customer_headers,
    )
    assert converted.status_code == 201

    with app.app_context():
        booking = Booking.query.filter_by(
            user_id=BookingDraft.query.filter_by(draft_code=draft_code).first().user_id
        ).order_by(Booking.id.desc()).first()

        assert booking is not None
        assert float(booking.total_amount) == pytest.approx(float(quoted_total))


def test_expired_booking_draft_cannot_be_converted(
    client, customer_headers, hall_id, app
):
    response = client.post(
        "/api/booking-drafts",
        headers=customer_headers,
        json={
            "hall_id": hall_id,
            "event_type": "birthday",
            "event_date": "2027-07-21",
            "start_time": "10:00",
            "end_time": "14:00",
            "guest_count": 80,
        },
    )
    assert response.status_code == 201

    draft_code = response.get_json()["draft"]["draft_code"]

    with app.app_context():
        draft = BookingDraft.query.filter_by(draft_code=draft_code).first()
        assert draft is not None
        draft.expires_at = datetime.now(timezone.utc) - timedelta(minutes=5)
        db.session.commit()

    converted = client.post(
        f"/api/bookings/from-draft/{draft_code}",
        headers=customer_headers,
    )
    assert converted.status_code == 400
    assert "expired" in converted.get_json()["error"].lower()

    with app.app_context():
        draft = BookingDraft.query.filter_by(draft_code=draft_code).first()
        assert draft.status == "expired"



def test_refund_rejects_customer_and_different_owner(
    client, app, customer_headers, owner_headers
):
    from datetime import datetime
    from decimal import Decimal
    from app.models import User, HallOwner, Hall, Booking, Payment
    from app.services.auth_service import hash_password

    with app.app_context():
        other_user = User(
            full_name="Other Owner",
            email="other-owner-refund@test.com",
            phone="+919800000099",
            password_hash=hash_password("TemporaryTest123!"),
            role="owner",
            mobile_verified=True,
        )
        db.session.add(other_user)
        db.session.flush()

        other_owner = HallOwner(
            user_id=other_user.id,
            business_name="Other Test Venue",
            verification_status="verified",
        )
        db.session.add(other_owner)
        db.session.flush()

        other_hall = Hall(
            owner_id=other_owner.id,
            name="Other Owner Test Hall",
            slug="other-owner-test-hall",
            description="Temporary test hall.",
            city="Bengaluru",
            locality="Test Locality",
            address="Test Address",
            event_types=["wedding"],
            capacity=100,
            hourly_rate=Decimal("1000.00"),
            full_day_rate=Decimal("10000.00"),
            security_deposit=Decimal("1000.00"),
            cleaning_fee=Decimal("500.00"),
            tax_rate_percent=Decimal("18.00"),
            requires_owner_approval=False,
        )
        db.session.add(other_hall)
        db.session.flush()

        booking = Booking(
            booking_code="QA-REFUND-OTHER-OWNER",
            user_id=User.query.filter_by(email="customer@test.com").first().id,
            hall_id=other_hall.id,
            event_type="wedding",
            event_date=datetime(2027, 10, 15).date(),
            start_time=datetime.strptime("10:00", "%H:%M").time(),
            end_time=datetime.strptime("16:00", "%H:%M").time(),
            guest_count=50,
            subtotal_amount=Decimal("6000.00"),
            tax_amount=Decimal("1080.00"),
            deposit_amount=Decimal("1000.00"),
            total_amount=Decimal("8080.00"),
            payment_verified=True,
        )
        db.session.add(booking)
        db.session.flush()

        payment = Payment(
            user_id=booking.user_id,
            booking_id=booking.id,
            provider="hmac_gateway",
            provider_order_id="qa_refund_other_owner_order",
            provider_payment_id="qa_refund_other_owner_payment",
            amount=Decimal("8080.00"),
            status="verified",
            signature_verified=True,
        )
        db.session.add(payment)
        db.session.commit()
        payment_id = payment.id

    owner_attempt = client.post(
        f"/api/payments/{payment_id}/refund",
        headers=owner_headers,
    )
    assert owner_attempt.status_code == 403

    customer_attempt = client.post(
        f"/api/payments/{payment_id}/refund",
        headers=customer_headers,
    )
    assert customer_attempt.status_code == 403

    with app.app_context():
        unchanged_payment = db.session.get(Payment, payment_id)
        assert unchanged_payment.status == "verified"

