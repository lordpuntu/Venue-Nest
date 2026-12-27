from decimal import Decimal
import pytest

from app import create_app
from app.config import TestingConfig
from app.extensions import db
from app.models import Hall, HallFacility, HallOwner, User
from app.services.auth_service import create_access_token, hash_password


@pytest.fixture()
def app(tmp_path):
    class TestCfg(TestingConfig):
        UPLOAD_FOLDER = str(tmp_path / "uploads")

    application = create_app(TestCfg)
    with application.app_context():
        db.create_all()

        owner_user = User(
            full_name="Owner One",
            email="owner@test.com",
            phone="+919800000010",
            password_hash=hash_password("Password123!"),
            role="owner",
            mobile_verified=True,
        )
        customer_user = User(
            full_name="Customer One",
            email="customer@test.com",
            phone="+919800000020",
            password_hash=hash_password("Password123!"),
            role="customer",
        )
        admin_user = User(
            full_name="Admin One",
            email="admin@test.com",
            phone="+919800000030",
            password_hash=hash_password("Password123!"),
            role="admin",
        )
        db.session.add_all([owner_user, customer_user, admin_user])
        db.session.flush()

        owner = HallOwner(
            user_id=owner_user.id,
            business_name="Test Venues Ltd",
            verification_status="verified",
        )
        db.session.add(owner)
        db.session.flush()

        hall = Hall(
            owner_id=owner.id,
            name="Grand Civic Hall",
            slug="grand-civic-hall",
            description="Large hall for weddings and conferences.",
            city="Bengaluru",
            locality="Indiranagar",
            address="12 Main Road",
            event_types=["wedding", "conference", "reception"],
            capacity=300,
            hourly_rate=Decimal("5000.00"),
            full_day_rate=Decimal("35000.00"),
            security_deposit=Decimal("8000.00"),
            cleaning_fee=Decimal("2000.00"),
            tax_rate_percent=Decimal("18.00"),
            requires_owner_approval=True,
        )
        db.session.add(hall)
        db.session.flush()
        db.session.add(
            HallFacility(hall_id=hall.id, name="Sound System", category="av", extra_charge=Decimal("2500.00"))
        )
        db.session.commit()

        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def customer_headers(app):
    with app.app_context():
        user = User.query.filter_by(email="customer@test.com").first()
        token = create_access_token(user)
        return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def owner_headers(app):
    with app.app_context():
        user = User.query.filter_by(email="owner@test.com").first()
        token = create_access_token(user)
        return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def admin_headers(app):
    with app.app_context():
        user = User.query.filter_by(email="admin@test.com").first()
        token = create_access_token(user)
        return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def hall_id(app):
    with app.app_context():
        return Hall.query.first().id
