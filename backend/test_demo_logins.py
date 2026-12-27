import os
from app import create_app

app = create_app()

accounts = [
    ("admin@venuenest.example", "VN_ADMIN_PASS", "admin"),
    ("demo-owner@venuenest.example", "VN_OWNER_PASS", "owner"),
]

with app.test_client() as client:
    for email, env_key, expected_role in accounts:
        response = client.post(
            "/api/auth/login",
            json={"email": email, "password": os.environ[env_key]},
        )

        if response.status_code != 200:
            print(f"{expected_role} login FAILED: HTTP {response.status_code}")
            continue

        token = response.get_json()["access_token"]
        me = client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )

        actual_role = me.get_json()["user"]["role"] if me.status_code == 200 else None

        if me.status_code == 200 and actual_role == expected_role:
            print(f"{expected_role} login PASSED; /me verified.")
        else:
            print(f"{expected_role} verification FAILED.")

