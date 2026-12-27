import os
from app import create_app
from app.models import Hall

app = create_app()

def check(name, response, expected):
    passed = response.status_code == expected
    print(f"{'PASSED' if passed else 'FAILED'}: {name} "
          f"(HTTP {response.status_code}, expected {expected})")
    if not passed:
        print("Response:", response.get_json())
    return passed

results = []

with app.test_client() as client:
    admin_login = client.post("/api/auth/login", json={
        "email": "admin@venuenest.example",
        "password": os.environ["VN_ADMIN_PASS"]
    })
    owner_login = client.post("/api/auth/login", json={
        "email": "demo-owner@venuenest.example",
        "password": os.environ["VN_OWNER_PASS"]
    })

    if admin_login.status_code != 200 or owner_login.status_code != 200:
        raise SystemExit("Login failed. No hall tests executed.")

    admin = {"Authorization": "Bearer " + admin_login.get_json()["access_token"]}
    owner = {"Authorization": "Bearer " + owner_login.get_json()["access_token"]}

    payload = {
        "name": "QA Temporary Venue",
        "city": "Bengaluru",
        "locality": "QA Test Area",
        "address": "Temporary QA Test Address",
        "capacity": 100,
        "hourly_rate": 2000,
        "full_day_rate": 15000,
        "facilities": ["Parking", "WiFi"]
    }

    created = client.post("/api/owner/halls", json=payload, headers=owner)
    results.append(check("Owner creates hall", created, 201))

    if created.status_code == 201:
        hall_id = created.get_json()["hall"]["id"]

        updated = client.put(
            f"/api/owner/halls/{hall_id}",
            json={"description": "Updated during QA"},
            headers=owner
        )
        results.append(check("Owner updates own hall", updated, 200))

        with app.app_context():
            other_hall = Hall.query.filter(Hall.id != hall_id).first()
            other_hall_id = other_hall.id if other_hall else None

        if other_hall_id is not None:
            blocked = client.put(
                f"/api/owner/halls/{other_hall_id}",
                json={"description": "Unauthorized QA update"},
                headers=owner
            )
            results.append(check("Owner blocked from another owner's hall", blocked, 403))
        else:
            print("SKIPPED: No other hall available for ownership test.")

        deactivate = client.post(
            f"/api/admin/halls/{hall_id}/approval",
            json={"is_active": False},
            headers=admin
        )
        results.append(check("Admin deactivates hall", deactivate, 200))

        activate = client.post(
            f"/api/admin/halls/{hall_id}/approval",
            json={"is_active": True},
            headers=admin
        )
        results.append(check("Admin approves/reactivates hall", activate, 200))

        with app.app_context():
            final_hall = Hall.query.get(hall_id)
            print("Temporary hall retained in database:",
                  bool(final_hall),
                  "| Active:", final_hall.is_active if final_hall else None)

print("\nHALL MANAGEMENT RESULT:",
      "ALL PASSED" if results and all(results) else "CHECK FAILURES")
