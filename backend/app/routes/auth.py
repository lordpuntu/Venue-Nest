from flask import Blueprint, g, jsonify, request

from app.extensions import db
from app.models import HallOwner, User
from app.schemas.validation import ValidationError, require_email, require_phone
from app.services.auth_service import (
    create_access_token,
    hash_password,
    require_auth,
    verify_password,
)

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.post("/register")
def register():
    data = request.get_json(silent=True) or {}
    try:
        full_name = (data.get("full_name") or "").strip()
        if len(full_name) < 2:
            raise ValidationError("full_name must be at least 2 characters.", "full_name")
        email = require_email(data.get("email"))
        phone = require_phone(data.get("phone"))
        password = data.get("password") or ""
        if len(password) < 8:
            raise ValidationError("password must be at least 8 characters.", "password")
        role = (data.get("role") or "customer").strip().lower()
        if role not in ("customer", "owner"):
            raise ValidationError("role must be 'customer' or 'owner'.", "role")
    except ValidationError as exc:
        return jsonify({"error": exc.message, "field": exc.field}), 400

    if User.query.filter_by(email=email).first():
        return jsonify({"error": "An account with this email already exists.", "field": "email"}), 409
    if User.query.filter_by(phone=phone).first():
        return jsonify({"error": "An account with this phone number already exists.", "field": "phone"}), 409

    user = User(
        full_name=full_name,
        email=email,
        phone=phone,
        password_hash=hash_password(password),
        role=role,
    )
    db.session.add(user)
    db.session.flush()

    if role == "owner":
        business_name = (data.get("business_name") or f"{full_name} Venues").strip()
        db.session.add(HallOwner(user_id=user.id, business_name=business_name))

    db.session.commit()
    token = create_access_token(user)
    return jsonify({"user": user.to_dict(), "access_token": token}), 201


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    if not email or not password:
        return jsonify({"error": "Email and password are required."}), 400

    user = User.query.filter_by(email=email).first()
    if not user or not verify_password(user.password_hash, password):
        return jsonify({"error": "Invalid email or password."}), 401
    if not user.is_active:
        return jsonify({"error": "Account is deactivated."}), 403

    token = create_access_token(user)
    return jsonify({"user": user.to_dict(), "access_token": token}), 200


@auth_bp.get("/me")
@require_auth
def me():
    return jsonify({"user": g.current_user.to_dict()}), 200


@auth_bp.post("/logout")
@require_auth
def logout():
    return jsonify({"message": "Logged out. Discard the client access token."}), 200
