import uuid

from app import create_app
from app.extensions import db
from app.models import User, Hall, HallOwner
from app.services.auth_service import hash_password

app = create_app()
suffix = uuid.uuid4().hex[:10]
second_email = f"qa-owner-{suffix}@venuenest.example"
second_phone = f"+9198{suffix[:8]}"
second_slug = f"qa-owner-hall-{suffix}"

results = []

def check(name, response, expected):
    passed = response.status_code == expected
    print(
        f"{'PASSED' if passed else 'FAILED'}: {name} "
        f"(HTTP {response.status_code}, expected {expected})"
    )
    if not passed:
        print("Response:", response.get_json())
    results.append(passed)

with app.test_client() as client:
    try:
        # Login as the existing demo owner.
        login = client.post("/api/auth/login", json={
            "email": "demo-owner@venuenest.example",
            "password": __import__("os").environ["VN_OWNER_PASS"]
        })

        if login.status_code != 200:
            raise RuntimeError("Demo owner login failed.")

        owner_headers = {
            "Authorization": "Bearer " + login.get_json()["access_token"]
        }

        # Create a genuinely separate owner and hall.
        with app.app_context():
            second_user = User(
                full_name="Temporary QA Owner",
                email=second_email,
                phone=second_phone,
                password_hash=hash_password(uuid.uuid4().hex),
                role="owner",
                mobile_verified=True,
                is_active=True,
            )
            db.session.add(second_user)
            db.session.flush()

            second_profile = HallOwner(
                user_id=second_user.id,
                business_name="Temporary QA Business",
                verification_status="verified",
            )
            db.session.add(second_profile)
            db.session.flush()

            second_hall = Hall(
                owner_id=second_profile.id,
                name="Temporary Second Owner Hall",
                slug=second_slug,
                description="Temporary ownership security test.",
                city="Bengaluru",
                locality="QA Test Area",
                address="Temporary QA Address",
                event_types=["wedding"],
                capacity=100,
                hourly_rate=1000,
                full_day_rate=8000,
            )
            db.session.add(second_hall)
            db.session.commit()
            second_hall_id = second_hall.id

        # Attempt to modify the second owner's hall as the demo owner.
        response = client.put(
            f"/api/owner/halls/{second_hall_id}",
            json={"description": "Unauthorized modification attempt"},
            headers=owner_headers,
        )
        check("Owner blocked from editing another owner's hall", response, 403)

        # Confirm that the second owner's hall description was unchanged.
        with app.app_context():
            saved_hall = db.session.get(Hall, second_hall_id)
            unchanged = (
                saved_hall is not None
                and saved_hall.description == "Temporary ownership security test."
            )
            print(
                f"{'PASSED' if unchanged else 'FAILED'}: "
                "Other owner's hall data remains unchanged"
            )
            results.append(unchanged)

    finally:
        # Remove only records created by this test.
        with app.app_context():
            temporary_hall = Hall.query.filter_by(slug=second_slug).first()
            if temporary_hall:
                db.session.delete(temporary_hall)

            temporary_user = User.query.filter_by(email=second_email).first()
            if temporary_user:
                db.session.delete(temporary_user)

            db.session.commit()
            print("Temporary second-owner test records cleaned up.")

print(
    "\nOWNER ISOLATION RESULT:",
    "ALL PASSED" if results and all(results) else "CHECK FAILURES"
)
