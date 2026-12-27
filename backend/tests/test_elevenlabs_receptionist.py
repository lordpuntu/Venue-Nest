from app.extensions import db
from app.models import Booking, User
from app.services.auth_service import hash_password

ELEVENLABS_HEADERS = {"X-ElevenLabs-Secret": "test-elevenlabs-webhook-secret"}


def test_elevenlabs_booking_status_cancel_and_owner_decision(client, customer_headers, hall_id, app):
    # Create draft & booking as authenticated customer
    dr = client.post(
        "/api/booking-drafts",
        headers=customer_headers,
        json={
            "hall_id": hall_id,
            "event_type": "wedding",
            "event_date": "2027-11-10",
            "start_time": "10:00",
            "end_time": "16:00",
            "guest_count": 120,
        },
    )
    draft_code = dr.get_json()["draft"]["draft_code"]
    bkg = client.post(f"/api/bookings/from-draft/{draft_code}", headers=customer_headers).get_json()["booking"]
    code = bkg["booking_code"]

    # 1. Check booking status (requires secret, hides PII/OTPs)
    assert client.post("/api/webhooks/elevenlabs/get_booking_status", json={"booking_code": code}).status_code == 401
    st = client.post(
        "/api/webhooks/elevenlabs/get_booking_status",
        headers=ELEVENLABS_HEADERS,
        json={"booking_code": code},
    )
    assert st.status_code == 200
    b_data = st.get_json()["booking"]
    assert b_data["booking_code"] == code
    assert "customer_email" not in b_data
    assert "customer_phone" not in b_data

    # 2. Unauthorized owner rejected
    with app.app_context():
        other = User(
            full_name="Other Owner",
            email="other-ai-owner@test.com",
            phone="+919800000199",
            password_hash=hash_password("Password123!"),
            role="owner",
        )
        db.session.add(other)
        db.session.commit()

    bad_owner = client.post(
        "/api/webhooks/elevenlabs/owner_decision",
        headers=ELEVENLABS_HEADERS,
        json={"booking_code": code, "owner_email": "other-ai-owner@test.com", "decision": "approved"},
    )
    assert bad_owner.status_code == 403

    # 3. Authorized owner approves
    ok_owner = client.post(
        "/api/webhooks/elevenlabs/owner_decision",
        headers=ELEVENLABS_HEADERS,
        json={"booking_code": code, "owner_email": "owner@test.com", "decision": "approved"},
    )
    assert ok_owner.status_code == 200
    assert ok_owner.get_json()["booking"]["owner_approval_status"] == "approved"

    # 4. Cancel booking with wrong phone rejected, right phone succeeds
    bad_cancel = client.post(
        "/api/webhooks/elevenlabs/cancel_booking",
        headers=ELEVENLABS_HEADERS,
        json={"booking_code": code, "customer_phone": "+919999999999"},
    )
    assert bad_cancel.status_code == 403

    ok_cancel = client.post(
        "/api/webhooks/elevenlabs/cancel_booking",
        headers=ELEVENLABS_HEADERS,
        json={"booking_code": code, "customer_phone": "+919800000020"},
    )
    assert ok_cancel.status_code == 200
    assert ok_cancel.get_json()["booking"]["status"] == "cancelled"
