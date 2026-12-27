from datetime import datetime, timedelta, timezone
import io

from app.extensions import db
from app.models import Booking, FraudAlert, OtpRecord
from app.services.payment_service import compute_payment_signature


ELEVENLABS_HEADERS = {"X-ElevenLabs-Secret": "test-elevenlabs-webhook-secret"}


def test_elevenlabs_webhook_rejects_missing_or_invalid_secret(client, app):
    res_missing = client.post("/api/webhooks/elevenlabs/search_halls", json={"location": "Bengaluru"})
    assert res_missing.status_code == 401

    res_wrong = client.post(
        "/api/webhooks/elevenlabs/search_halls",
        headers={"X-ElevenLabs-Secret": "wrong-secret"},
        json={"location": "Bengaluru"},
    )
    assert res_wrong.status_code == 401

    with app.app_context():
        alerts = FraudAlert.query.filter_by(rule_code="ELEVENLABS_INVALID_WEBHOOK_SECRET").all()
        assert len(alerts) == 2


def test_elevenlabs_webhook_tools_and_draft_creation(client, hall_id):
    s_res = client.post(
        "/api/webhooks/elevenlabs/search_halls",
        headers=ELEVENLABS_HEADERS,
        json={"location": "Bengaluru", "event_type": "wedding", "guest_count": 200, "conversation_id": "conv_1"},
    )
    assert s_res.status_code == 200
    assert s_res.get_json()["count"] == 1

    d_res = client.post(
        "/api/webhooks/elevenlabs/get_hall_details",
        headers=ELEVENLABS_HEADERS,
        json={"hall_id": hall_id, "conversation_id": "conv_1"},
    )
    assert d_res.status_code == 200
    assert d_res.get_json()["hall"]["name"] == "Grand Civic Hall"

    a_res = client.post(
        "/api/webhooks/elevenlabs/check_availability",
        headers=ELEVENLABS_HEADERS,
        json={"hall_id": hall_id, "event_date": "2027-02-15", "start_time": "10:00", "end_time": "16:00"},
    )
    assert a_res.status_code == 200
    assert a_res.get_json()["available"] is True

    q_res = client.post(
        "/api/webhooks/elevenlabs/calculate_booking_amount",
        headers=ELEVENLABS_HEADERS,
        json={"hall_id": hall_id, "event_date": "2027-02-15", "start_time": "10:00", "end_time": "16:00"},
    )
    assert q_res.status_code == 200
    assert q_res.get_json()["quote"]["total_amount"] > 0

    dr_res = client.post(
        "/api/webhooks/elevenlabs/create_booking_draft",
        headers=ELEVENLABS_HEADERS,
        json={
            "conversation_id": "conv_1",
            "hall_id": hall_id,
            "event_type": "wedding",
            "event_date": "2027-02-15",
            "start_time": "10:00",
            "end_time": "16:00",
            "guest_count": 200,
            "budget": 60000,
            "contact_name": "Voice Caller",
        },
    )
    assert dr_res.status_code == 201
    payload = dr_res.get_json()
    assert payload["is_confirmed"] is False
    assert payload["draft"]["status"] == "draft"
    assert "NOT a confirmed booking" in payload["spoken_summary"]


def test_hall_search_filters(client):
    res = client.get("/api/halls/search?location=Indiranagar&event_type=conference&guest_count=100&budget=50000")
    assert res.status_code == 200
    assert res.get_json()["count"] == 1

    res_none = client.get("/api/halls/search?guest_count=999")
    assert res_none.status_code == 200
    assert res_none.get_json()["count"] == 0


def test_unauthorized_booking_finalization_blocked(client, hall_id, app):
    dr_res = client.post(
        "/api/booking-drafts",
        json={
            "hall_id": hall_id,
            "event_type": "wedding",
            "event_date": "2027-03-10",
            "start_time": "09:00",
            "end_time": "15:00",
            "guest_count": 150,
        },
    )
    assert dr_res.status_code == 201
    code = dr_res.get_json()["draft"]["draft_code"]

    conv_res = client.post(f"/api/bookings/from-draft/{code}")
    assert conv_res.status_code == 401
    with app.app_context():
        assert FraudAlert.query.filter_by(rule_code="UNAUTHORIZED_BOOKING_FINALIZATION").count() == 1


def test_otp_expiry_attempts_cooldown_and_purposes(client, customer_headers, app, hall_id):
    # Create a real booking for booking-confirmation OTP testing.
    draft_response = client.post(
        "/api/booking-drafts",
        headers=customer_headers,
        json={
            "hall_id": hall_id,
            "event_type": "wedding",
            "event_date": "2027-08-21",
            "start_time": "10:00",
            "end_time": "15:00",
            "guest_count": 100,
        },
    )
    assert draft_response.status_code == 201
    draft_code = draft_response.get_json()["draft"]["draft_code"]

    booking_response = client.post(
        f"/api/bookings/from-draft/{draft_code}",
        headers=customer_headers,
    )
    assert booking_response.status_code == 201
    booking_id = booking_response.get_json()["booking"]["id"]

    booking_reference = {
        "reference_type": "booking",
        "reference_id": booking_id,
    }

    # Issue booking-confirmation OTP for this booking.
    r1 = client.post(
        "/api/otp/request",
        headers=customer_headers,
        json={"purpose": "booking_confirmation", **booking_reference},
    )
    assert r1.status_code == 201
    code1 = r1.get_json()["dev_preview_code"]

    # Resend cooldown enforced for the same booking.
    r_cool = client.post(
        "/api/otp/request",
        headers=customer_headers,
        json={"purpose": "booking_confirmation", **booking_reference},
    )
    assert r_cool.status_code == 429

    # Separate purpose (document_verification) allowed independently.
    r_doc = client.post(
        "/api/otp/request",
        headers=customer_headers,
        json={"purpose": "document_verification"},
    )
    assert r_doc.status_code == 201
    doc_code = r_doc.get_json()["dev_preview_code"]

    # Wrong OTP decrements attempts and locks out at max_attempts (3).
    for _ in range(3):
        bad = client.post(
            "/api/otp/verify",
            headers=customer_headers,
            json={
                "purpose": "booking_confirmation",
                "code": "000000",
                **booking_reference,
                "booking_id": booking_id,
            },
        )
        assert bad.status_code == 403

    # Correct code rejected after lockout.
    locked = client.post(
        "/api/otp/verify",
        headers=customer_headers,
        json={
            "purpose": "booking_confirmation",
            "code": code1,
            **booking_reference,
            "booking_id": booking_id,
        },
    )
    assert locked.status_code == 404

    # Expire document_verification OTP and verify 410 Gone.
    with app.app_context():
        rec = OtpRecord.query.filter_by(purpose="document_verification").first()
        rec.expires_at = datetime.now(timezone.utc) - timedelta(seconds=10)
        db.session.commit()

    exp = client.post(
        "/api/otp/verify",
        headers=customer_headers,
        json={"purpose": "document_verification", "code": doc_code},
    )
    assert exp.status_code == 410

def test_document_upload_manual_review_and_admin_approval(client, customer_headers, admin_headers):
    bad_ext = client.post(
        "/api/documents/upload",
        headers=customer_headers,
        data={
            "document_type": "id_proof",
            "file": (io.BytesIO(b"hello"), "script.exe"),
        },
        content_type="multipart/form-data",
    )
    assert bad_ext.status_code == 400

    ok = client.post(
        "/api/documents/upload",
        headers=customer_headers,
        data={
            "document_type": "id_proof",
            "file": (io.BytesIO(b"%PDF-1.4 mock pdf content"), "id_card.pdf"),
        },
        content_type="multipart/form-data",
    )
    assert ok.status_code == 201
    doc = ok.get_json()["document"]
    assert doc["verification_status"] == "manual_review"

    review = client.post(
        f"/api/documents/{doc['id']}/review",
        headers=admin_headers,
        json={"decision": "verified", "notes": "Checked manually by admin."},
    )
    assert review.status_code == 200
    assert review.get_json()["document"]["verification_status"] == "verified"


def test_full_booking_flow_payment_verification_and_conflict_prevention(
    client, customer_headers, owner_headers, hall_id, app
):
    # 1. Create draft
    dr = client.post(
        "/api/booking-drafts",
        headers=customer_headers,
        json={
            "hall_id": hall_id,
            "event_type": "reception",
            "event_date": "2027-04-20",
            "start_time": "12:00",
            "end_time": "18:00",
            "guest_count": 200,
        },
    )
    assert dr.status_code == 201
    draft_code = dr.get_json()["draft"]["draft_code"]

    # 2. Convert draft to booking
    bkg_res = client.post(f"/api/bookings/from-draft/{draft_code}", headers=customer_headers)
    assert bkg_res.status_code == 201
    booking_id = bkg_res.get_json()["booking"]["id"]

    # 3. Verify booking confirmation OTP
    otp_req = client.post(
        "/api/otp/request",
        headers=customer_headers,
        json={"purpose": "booking_confirmation", "reference_type": "booking", "reference_id": booking_id},
    )
    otp_code = otp_req.get_json()["dev_preview_code"]
    otp_ver = client.post(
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
    assert otp_ver.status_code == 200

    # 4. Create payment order and test bad signature rejection
    ord_res = client.post(
        "/api/payments/create-order",
        headers=customer_headers,
        json={"booking_id": booking_id},
    )
    assert ord_res.status_code == 201
    payment = ord_res.get_json()["payment"]

    bad_pay = client.post(
        "/api/payments/verify",
        headers=customer_headers,
        json={
            "provider_order_id": payment["provider_order_id"],
            "provider_payment_id": "pay_fake_001",
            "signature": "bad_sig",
        },
    )
    assert bad_pay.status_code == 403

    # 5. Valid HMAC payment verification
    with app.app_context():
        amount_paise = int(round(payment["amount"] * 100))
        valid_sig = compute_payment_signature(payment["provider_order_id"], "pay_real_001", amount_paise)

    good_pay = client.post(
        "/api/payments/verify",
        headers=customer_headers,
        json={
            "provider_order_id": payment["provider_order_id"],
            "provider_payment_id": "pay_real_001",
            "signature": valid_sig,
        },
    )
    assert good_pay.status_code == 200

    # 6. Attempt confirm before owner approval -> pending_owner_approval
    c1 = client.post(f"/api/bookings/{booking_id}/confirm", headers=customer_headers)
    assert c1.status_code == 200
    assert c1.get_json()["booking"]["status"] == "pending_owner_approval"

    # 7. Overlapping availability must now return False
    avail = client.get(
        f"/api/halls/{hall_id}/availability?event_date=2027-04-20&start_time=14:00&end_time=20:00"
    )
    assert avail.status_code == 200
    assert avail.get_json()["available"] is False

    # 8. Owner approves -> booking becomes confirmed
    appr = client.post(
        f"/api/bookings/{booking_id}/owner-decision",
        headers=owner_headers,
        json={"decision": "approved", "notes": "Looks good."},
    )
    assert appr.status_code == 200
    assert appr.get_json()["booking"]["status"] == "confirmed"

    # 9. Conflicting draft for overlapping slot is rejected with 409
    dr_conflict = client.post(
        "/api/booking-drafts",
        headers=customer_headers,
        json={
            "hall_id": hall_id,
            "event_type": "conference",
            "event_date": "2027-04-20",
            "start_time": "16:00",
            "end_time": "20:00",
            "guest_count": 50,
        },
    )
    assert dr_conflict.status_code == 409

    with app.app_context():
        assert Booking.query.filter_by(status="confirmed").count() == 1

def test_booking_otp_cannot_be_reused_across_bookings(
    client, customer_headers, owner_headers, hall_id
):
    def create_customer_booking(event_date):
        draft = client.post(
            "/api/booking-drafts",
            headers=customer_headers,
            json={
                "hall_id": hall_id,
                "event_type": "wedding",
                "event_date": event_date,
                "start_time": "10:00",
                "end_time": "15:00",
                "guest_count": 100,
            },
        )
        assert draft.status_code == 201

        draft_code = draft.get_json()["draft"]["draft_code"]
        booking_response = client.post(
            f"/api/bookings/from-draft/{draft_code}",
            headers=customer_headers,
        )
        assert booking_response.status_code == 201
        return booking_response.get_json()["booking"]["id"]

    booking_a = create_customer_booking("2027-09-10")
    booking_b = create_customer_booking("2027-09-11")

    # A booking OTP request without a booking reference must be rejected.
    missing_reference = client.post(
        "/api/otp/request",
        headers=customer_headers,
        json={"purpose": "booking_confirmation"},
    )
    assert missing_reference.status_code == 400

    # Another account cannot request an OTP for this customer's booking.
    other_customer_request = client.post(
        "/api/otp/request",
        headers=owner_headers,
        json={
            "purpose": "booking_confirmation",
            "reference_type": "booking",
            "reference_id": booking_a,
        },
    )
    assert other_customer_request.status_code == 403

    # Issue OTP specifically for booking A.
    issued = client.post(
        "/api/otp/request",
        headers=customer_headers,
        json={
            "purpose": "booking_confirmation",
            "reference_type": "booking",
            "reference_id": booking_a,
        },
    )
    assert issued.status_code == 201
    otp_code = issued.get_json()["dev_preview_code"]

    # Attempt to use booking A's OTP as if it belonged to booking B.
    cross_booking = client.post(
        "/api/otp/verify",
        headers=customer_headers,
        json={
            "purpose": "booking_confirmation",
            "code": otp_code,
            "reference_type": "booking",
            "reference_id": booking_b,
            "booking_id": booking_b,
        },
    )
    assert cross_booking.status_code == 404

    # A mismatched booking_id must be rejected before OTP consumption.
    mismatched_id = client.post(
        "/api/otp/verify",
        headers=customer_headers,
        json={
            "purpose": "booking_confirmation",
            "code": otp_code,
            "reference_type": "booking",
            "reference_id": booking_a,
            "booking_id": booking_b,
        },
    )
    assert mismatched_id.status_code == 400

    # The original OTP must still work for booking A.
    valid = client.post(
        "/api/otp/verify",
        headers=customer_headers,
        json={
            "purpose": "booking_confirmation",
            "code": otp_code,
            "reference_type": "booking",
            "reference_id": booking_a,
            "booking_id": booking_a,
        },
    )
    assert valid.status_code == 200

    with client.application.app_context():
        booking_record_a = db.session.get(Booking, booking_a)
        booking_record_b = db.session.get(Booking, booking_b)
        assert booking_record_a.booking_otp_verified is True
        assert booking_record_b.booking_otp_verified is False

def test_complete_customer_owner_booking_confirmation(
    client, customer_headers, owner_headers, hall_id
):
    # 1. Customer creates a booking draft.
    draft_response = client.post(
        "/api/booking-drafts",
        headers=customer_headers,
        json={
            "hall_id": hall_id,
            "event_type": "wedding",
            "event_date": "2027-10-15",
            "start_time": "10:00",
            "end_time": "16:00",
            "guest_count": 150,
        },
    )
    assert draft_response.status_code == 201
    draft_code = draft_response.get_json()["draft"]["draft_code"]

    # 2. Customer converts the draft into a booking.
    booking_response = client.post(
        f"/api/bookings/from-draft/{draft_code}",
        headers=customer_headers,
    )
    assert booking_response.status_code == 201
    booking_id = booking_response.get_json()["booking"]["id"]

    # 3. Confirmation must be blocked before OTP and payment.
    early_confirmation = client.post(
        f"/api/bookings/{booking_id}/confirm",
        headers=customer_headers,
    )
    assert early_confirmation.status_code == 403

    # 4. Owner approves the booking.
    approval = client.post(
        f"/api/bookings/{booking_id}/owner-decision",
        headers=owner_headers,
        json={"decision": "approved", "notes": "QA approval"},
    )
    assert approval.status_code == 200
    assert approval.get_json()["booking"]["owner_approval_status"] == "approved"

    # 5. Customer requests and verifies the booking OTP.
    otp_response = client.post(
        "/api/otp/request",
        headers=customer_headers,
        json={
            "purpose": "booking_confirmation",
            "reference_type": "booking",
            "reference_id": booking_id,
        },
    )
    assert otp_response.status_code == 201
    otp_code = otp_response.get_json()["dev_preview_code"]

    otp_verification = client.post(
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
    assert otp_verification.status_code == 200

    # 6. Customer creates a payment order.
    order_response = client.post(
        "/api/payments/create-order",
        headers=customer_headers,
        json={"booking_id": booking_id},
    )
    assert order_response.status_code == 201
    payment_data = order_response.get_json()["payment"]
    order_id = payment_data["provider_order_id"]

    # 7. Generate a valid test-gateway payment signature.
    payment_id = "pay_e2e_booking_001"
    amount_paise = int(round(float(payment_data["amount"]) * 100))
    signature = compute_payment_signature(
        order_id, payment_id, amount_paise
    )

    payment_verification = client.post(
        "/api/payments/verify",
        headers=customer_headers,
        json={
            "provider_order_id": order_id,
            "provider_payment_id": payment_id,
            "signature": signature,
        },
    )
    assert payment_verification.status_code == 200
    assert payment_verification.get_json()["verified"] is True

    # 8. Customer requests final booking confirmation.
    final_confirmation = client.post(
        f"/api/bookings/{booking_id}/confirm",
        headers=customer_headers,
    )
    assert final_confirmation.status_code == 200
    assert final_confirmation.get_json()["booking"]["status"] == "confirmed"

    # 9. Verify the final state in the database.
    with client.application.app_context():
        booking = db.session.get(Booking, booking_id)
        assert booking.booking_otp_verified is True
        assert booking.payment_verified is True
        assert booking.owner_approval_status == "approved"
        assert booking.status == "confirmed"
        assert booking.confirmed_at is not None

