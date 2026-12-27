from flask import Blueprint, jsonify, request

from app.extensions import db
from app.models import ContactMessage
from app.schemas.validation import ValidationError, require_email
from app.services.auth_service import require_role

contact_bp = Blueprint("contact", __name__, url_prefix="/api/contact")


@contact_bp.post("")
def submit_contact():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    subject = (data.get("subject") or "").strip()
    message = (data.get("message") or "").strip()
    phone = (data.get("phone") or "").strip() or None
    try:
        if len(name) < 2:
            raise ValidationError("name must be at least 2 characters.", "name")
        email = require_email(data.get("email"))
        if len(subject) < 3:
            raise ValidationError("subject must be at least 3 characters.", "subject")
        if len(message) < 10:
            raise ValidationError("message must be at least 10 characters.", "message")
    except ValidationError as exc:
        return jsonify({"error": exc.message, "field": exc.field}), 400

    inquiry = ContactMessage(
        name=name,
        email=email,
        phone=phone,
        subject=subject,
        message=message,
    )
    db.session.add(inquiry)
    db.session.commit()
    return jsonify({"message": "Inquiry received.", "inquiry": inquiry.to_dict()}), 201


@contact_bp.get("")
@require_role("admin")
def list_contacts():
    items = ContactMessage.query.order_by(ContactMessage.created_at.desc()).all()
    return jsonify({"inquiries": [i.to_dict() for i in items]}), 200
