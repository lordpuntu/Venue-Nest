import os
from app import create_app

app = create_app()

def login(client, email, password):
    response = client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
    )
    if response.status_code != 200:
        return None
    return response.get_json()["access_token"]

with app.test_client() as client:
    admin_token = login(
        client, "admin@venuenest.example", os.environ["VN_ADMIN_PASS"]
    )
    owner_token = login(
        client, "demo-owner@venuenest.example", os.environ["VN_OWNER_PASS"]
    )

    if not admin_token or not owner_token:
        raise SystemExit("Login failed. RBAC tests stopped.")

    admin = {"Authorization": f"Bearer {admin_token}"}
    owner = {"Authorization": f"Bearer {owner_token}"}

    tests = [
        ("Admin dashboard", client.get("/api/admin/dashboard", headers=admin), 200),
        ("Owner dashboard", client.get("/api/owner/dashboard", headers=owner), 200),
        ("Owner blocked from admin dashboard",
         client.get("/api/admin/dashboard", headers=owner), 403),
    ]

    failed = False
    for name, response, expected in tests:
        passed = response.status_code == expected
        print(f"{'PASSED' if passed else 'FAILED'}: {name} "
              f"(HTTP {response.status_code}, expected {expected})")
        if not passed:
            failed = True

    print("\nRBAC RESULT:", "ALL PASSED" if not failed else "CHECK FAILURES")
