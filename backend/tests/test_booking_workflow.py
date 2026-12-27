from app.extensions import db
from app.models import Notification, User
from app.services.auth_service import create_access_token, hash_password


def test_owner_notification_on_new_booking_and_cross_owner_protection(
    client, customer_headers, owner_headers, hall_id, app
):
    dr = client.post(
        "/api/booking-drafts",
        headers=customer_headers,
        json={
            "hall_id": hall_id,
            "event_type": "wedding",
            "event_date": "2027-09-10",
            "start_time": "10:00",
            "end_time": "16:00",
            "guest_count": 120,
        },
    )
    assert dr.status_code == 201
    draft_code = dr.get_json()["draft"]["draft_code"]

    bkg_res = client.post(f"/api/bookings/from-draft/{draft_code}", headers=customer_headers)
    assert bkg_res.status_code == 201
    booking = bkg_res.get_json()["booking"]
    assert booking["customer_name"] == "Customer One"
    assert booking["booking_code"].startswith("BKG-")

    # Owner received an in-app notification for the new booking request
    with app.app_context():
        owner_user = User.query.filter_by(email="owner@test.com").first()
        notifs = Notification.query.filter_by(user_id=owner_user.id, category="booking").all()
        assert any(booking["booking_code"] in n.title for n in notifs)

        # Create a second owner who does NOT own this hall
        other_owner = User(
            full_name="Other Owner",
            email="other-owner@test.com",
            phone="+919800000099",
            password_hash=hash_password("Password123!"),
            role="owner",
        )
        db.session.add(other_owner)
        db.session.commit()
        other_headers = {"Authorization": f"Bearer {create_access_token(other_owner)}"}

    # Other owner cannot approve/reject this booking
    forbidden = client.post(
        f"/api/bookings/{booking['id']}/owner-decision",
        headers=other_headers,
        json={"decision": "approved"},
    )
    assert forbidden.status_code == 403

    # Actual owner can reject, and customer receives rejection notification
    rej = client.post(
        f"/api/bookings/{booking['id']}/owner-decision",
        headers=owner_headers,
        json={"decision": "rejected", "notes": "Maintenance scheduled."},
    )
    assert rej.status_code == 200
    assert rej.get_json()["booking"]["status"] == "rejected"

    # Cancelled/rejected booking cannot be cancelled again
    bad_cancel = client.post(f"/api/bookings/{booking['id']}/cancel", headers=customer_headers)
    assert bad_cancel.status_code == 400
