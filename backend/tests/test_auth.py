from app.models import User


def test_customer_registration_and_duplicate_checks(client, app):
    # Invalid inputs rejected
    bad_email = client.post(
        "/api/auth/register",
        json={"full_name": "Asha", "email": "not-an-email", "phone": "+919900112233", "password": "Password123!"},
    )
    assert bad_email.status_code == 400

    short_pw = client.post(
        "/api/auth/register",
        json={"full_name": "Asha", "email": "asha@test.com", "phone": "+919900112233", "password": "short"},
    )
    assert short_pw.status_code == 400

    # Self-registering as admin is rejected
    bad_role = client.post(
        "/api/auth/register",
        json={
            "full_name": "Hacker",
            "email": "hack@test.com",
            "phone": "+919900112299",
            "password": "Password123!",
            "role": "admin",
        },
    )
    assert bad_role.status_code == 400

    # Valid customer registration succeeds and hashes password
    ok = client.post(
        "/api/auth/register",
        json={
            "full_name": "Asha Verma",
            "email": "Asha@Test.com",
            "phone": "+91 99001 12233",
            "password": "Password123!",
        },
    )
    assert ok.status_code == 201
    data = ok.get_json()
    assert data["user"]["role"] == "customer"
    assert data["user"]["email"] == "asha@test.com"
    assert "password_hash" not in data["user"]
    assert data["access_token"]

    with app.app_context():
        stored = User.query.filter_by(email="asha@test.com").first()
        assert stored is not None
        assert stored.password_hash != "Password123!"

    # Duplicate email rejected with 409
    dup_email = client.post(
        "/api/auth/register",
        json={
            "full_name": "Asha Two",
            "email": "asha@test.com",
            "phone": "+919900112244",
            "password": "Password123!",
        },
    )
    assert dup_email.status_code == 409
    assert dup_email.get_json()["field"] == "email"

    # Duplicate phone rejected with 409
    dup_phone = client.post(
        "/api/auth/register",
        json={
            "full_name": "Asha Three",
            "email": "asha3@test.com",
            "phone": "+919900112233",
            "password": "Password123!",
        },
    )
    assert dup_phone.status_code == 409
    assert dup_phone.get_json()["field"] == "phone"


def test_login_all_roles_and_incorrect_password(client):
    # Customer login
    c_res = client.post("/api/auth/login", json={"email": "customer@test.com", "password": "Password123!"})
    assert c_res.status_code == 200
    assert c_res.get_json()["user"]["role"] == "customer"

    # Owner login
    o_res = client.post("/api/auth/login", json={"email": "owner@test.com", "password": "Password123!"})
    assert o_res.status_code == 200
    assert o_res.get_json()["user"]["role"] == "owner"

    # Admin login
    a_res = client.post("/api/auth/login", json={"email": "admin@test.com", "password": "Password123!"})
    assert a_res.status_code == 200
    assert a_res.get_json()["user"]["role"] == "admin"

    # Wrong password rejected
    bad_pw = client.post("/api/auth/login", json={"email": "customer@test.com", "password": "WrongPassword!"})
    assert bad_pw.status_code == 401
    assert "Invalid email or password" in bad_pw.get_json()["error"]


def test_protected_routes_logout_and_rbac(client, customer_headers, owner_headers, admin_headers):
    # Unauthenticated access rejected
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/bookings").status_code == 401
    assert client.get("/api/owner/dashboard").status_code == 401
    assert client.get("/api/admin/dashboard").status_code == 401

    # Invalid bearer token rejected
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer invalid.jwt.token"}).status_code == 401

    # Role-based access enforcement on backend
    assert client.get("/api/owner/dashboard", headers=customer_headers).status_code == 403
    assert client.get("/api/admin/dashboard", headers=customer_headers).status_code == 403
    assert client.get("/api/admin/dashboard", headers=owner_headers).status_code == 403
    assert client.get("/api/owner/dashboard", headers=owner_headers).status_code == 200
    assert client.get("/api/admin/dashboard", headers=admin_headers).status_code == 200

    # Authenticated /me and /logout work
    assert client.get("/api/auth/me", headers=customer_headers).status_code == 200
    assert client.post("/api/auth/logout", headers=customer_headers).status_code == 200
