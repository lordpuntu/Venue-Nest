def test_notifications_flow_unread_count_and_mark_read(client, customer_headers, owner_headers, hall_id):
    # Create draft & booking -> triggers customer + owner notifications
    dr = client.post(
        "/api/booking-drafts",
        headers=customer_headers,
        json={
            "hall_id": hall_id,
            "event_type": "wedding",
            "event_date": "2027-10-10",
            "start_time": "10:00",
            "end_time": "16:00",
            "guest_count": 100,
        },
    )
    draft_code = dr.get_json()["draft"]["draft_code"]
    bkg_res = client.post(f"/api/bookings/from-draft/{draft_code}", headers=customer_headers)
    assert bkg_res.status_code == 201
    booking = bkg_res.get_json()["booking"]
    assert booking["hall_location"] == "Indiranagar, Bengaluru"

    # Owner has unread notification for new booking request
    owner_notifs = client.get("/api/notifications", headers=owner_headers).get_json()
    assert owner_notifs["unread_count"] >= 1
    assert any(booking["booking_code"] in n["title"] for n in owner_notifs["notifications"])

    # Customer marks single notification read, then marks all read
    cust_notifs = client.get("/api/notifications", headers=customer_headers).get_json()
    assert cust_notifs["unread_count"] >= 1
    first_id = cust_notifs["notifications"][0]["id"]
    r1 = client.post(f"/api/notifications/{first_id}/read", headers=customer_headers)
    assert r1.status_code == 200
    assert r1.get_json()["notification"]["is_read"] is True

    r_all = client.post("/api/notifications/read-all", headers=customer_headers)
    assert r_all.status_code == 200
    after = client.get("/api/notifications", headers=customer_headers).get_json()
    assert after["unread_count"] == 0

    # Customer cancels booking -> owner receives cancellation notification
    cancel = client.post(f"/api/bookings/{booking['id']}/cancel", headers=customer_headers)
    assert cancel.status_code == 200
    owner_after = client.get("/api/notifications", headers=owner_headers).get_json()
    assert any("cancelled" in n["title"].lower() for n in owner_after["notifications"])
