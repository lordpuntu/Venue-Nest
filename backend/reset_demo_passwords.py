from getpass import getpass
from app import create_app
from app.extensions import db
from app.models import User
from app.services.auth_service import hash_password

app = create_app()

accounts = [
    ("admin@venuenest.example", "admin"),
    ("demo-owner@venuenest.example", "owner"),
]

with app.app_context():
    users = []

    for email, role in accounts:
        user = User.query.filter_by(email=email).first()
        if not user or user.role != role:
            raise SystemExit(f"Account check failed: {email}")
        users.append(user)

    passwords = []

    for role in ["admin", "owner"]:
        password = getpass(f"Enter new {role} password: ")
        confirm = getpass(f"Confirm {role} password: ")

        if len(password) < 8 or password != confirm:
            raise SystemExit("Invalid or mismatched password. Nothing saved.")

        passwords.append(password)

    for user, password in zip(users, passwords):
        user.password_hash = hash_password(password)

    db.session.commit()
    print("Both demo account passwords updated successfully.")
