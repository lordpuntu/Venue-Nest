from datetime import datetime, timezone
from flask import Blueprint, g, jsonify, request

from app.extensions import db
from app.models import Booking, BookingDraft, Hall, HallOwner
from app.schemas.validation import (
    ValidationError,
    parse_date,
    parse_time,
    require_positive_int,
    validate_time_range,
)
from app.services.auth_service import get_current_user_optional, require_auth, require_role
from app.services.booking_service import (
    create_booking_from_draft,
    create_draft,
    try_confirm_booking,
)
from app.services.fraud_service import log_fraud_alert
from app.services.notification_service import create_notification

bookings_bp = Blueprint("bookings", __name__, url_prefix="/api")


@bookings_bp.post("/booking-drafts")
def create_booking_draft():
    data = request.get_json(silent=True) or {}
    user = get_current_user_optional()
    try:
        hall_id = require_positive_int(data.get("hall_id"), "hall_id")
        event_type = (data.get("event_type") or "").strip()
        if not event_type:
            raise ValidationError("event_type is required.", "event_type")
        event_date = parse_date(data.get("event_date"))
        start_time = parse_time(data.get("start_time"), "start_time")
        end_time = parse_time(data.get("end_time"), "end_time")
        validate_time_range(start_time, end_time)
        guest_count = require_positive_int(data.get("guest_count"), "guest_count")
        budget = float(data["budget"]) if data.get("budget") not in (None, "") else None
    except (ValidationError, ValueError) as exc:
        return jsonify({"error": str(exc)}), 400

    hall = db.session.get(Hall, hall_id)
    if not hall or not hall.is_active:
        return jsonify({"error": "Hall not found."}), 404

    try:
        draft = create_draft(
            hall=hall,
            event_type=event_type,
            event_date=event_date,
            start_time=start_time,
            end_time=end_time,
            guest_count=guest_count,
            location_query=data.get("location"),
            budget=budget,
            contact_name=data.get("contact_name") or (user.full_name if user else None),
            contact_phone=data.get("contact_phone") or (user.phone if user else None),
            notes=data.get("notes"),
            user_id=user.id if user else None,
            source="web",
            facility_ids=data.get("facility_ids") or [],
        )
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 409
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    return jsonify({"draft": draft.to_dict()}), 201


@bookings_bp.get("/booking-drafts")
@require_auth
def list_my_drafts():
    drafts = (
        BookingDraft.query.filter_by(user_id=g.current_user.id)
        .order_by(BookingDraft.created_at.desc())
        .all()
    )
    return jsonify({"drafts": [d.to_dict() for d in drafts]}), 200


@bookings_bp.get("/booking-drafts/<string:draft_code>")
def get_draft_by_code(draft_code: str):
    draft = BookingDraft.query.filter_by(draft_code=draft_code.upper()).first()
    if not draft:
        return jsonify({"error": "Booking draft not found."}), 404
    return jsonify({"draft": draft.to_dict()}), 200


@bookings_bp.post("/bookings/from-draft/<string:draft_code>")
def convert_draft_to_booking(draft_code: str):
    # Strictly forbid anonymous booking creation/finalization
    user = get_current_user_optional()
    if not user:
        log_fraud_alert(
            rule_code="UNAUTHORIZED_BOOKING_FINALIZATION",
            severity="high",
            description=f"Anonymous attempt to convert draft {draft_code} into a booking.",
            metadata={"draft_code": draft_code, "ip": request.remote_addr},
        )
        return jsonify(
            {"error": "Authenticated customer session is required to initiate or finalize a booking."}
        ), 401

    draft = BookingDraft.query.filter_by(draft_code=draft_code.upper()).first()
    if not draft:
        return jsonify({"error": "Booking draft not found."}), 404

    try:
        booking = create_booking_from_draft(user, draft)
    except PermissionError as exc:
        return jsonify({"error": str(exc)}), 403
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 409
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    return jsonify({"booking": booking.to_dict()}), 201


@bookings_bp.get("/bookings")
@require_auth
def list_my_bookings():
    bookings = (
        Booking.query.filter_by(user_id=g.current_user.id)
        .order_by(Booking.created_at.desc())
        .all()
    )
    return jsonify({"bookings": [b.to_dict() for b in bookings]}), 200


@bookings_bp.get("/bookings/<int:booking_id>")
@require_auth
def get_booking(booking_id: int):
    booking = db.session.get(Booking, booking_id)
    if not booking:
        return jsonify({"error": "Booking not found."}), 404
    if booking.user_id != g.current_user.id and g.current_user.role not in ("admin", "owner"):
        return jsonify({"error": "Forbidden."}), 403
    return jsonify({"booking": booking.to_dict()}), 200


@bookings_bp.post("/bookings/<int:booking_id>/confirm")
@require_auth
def confirm_booking(booking_id: int):
    booking = db.session.get(Booking, booking_id)
    if not booking:
        return jsonify({"error": "Booking not found."}), 404
    if booking.user_id != g.current_user.id:
        return jsonify({"error": "Forbidden."}), 403

    try:
        updated = try_confirm_booking(booking)
    except PermissionError as exc:
        return jsonify({"error": str(exc)}), 403
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 409
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    return jsonify({"booking": updated.to_dict()}), 200


@bookings_bp.post("/bookings/<int:booking_id>/owner-decision")
@require_role("owner", "admin")
def owner_decision(booking_id: int):
    booking = db.session.get(Booking, booking_id)
    if not booking:
        return jsonify({"error": "Booking not found."}), 404

    if g.current_user.role == "owner":
        owner = HallOwner.query.filter_by(user_id=g.current_user.id).first()
        if not owner or booking.hall.owner_id != owner.id:
            return jsonify({"error": "You are not the owner of this hall."}), 403

    data = request.get_json(silent=True) or {}
    decision = (data.get("decision") or "").strip().lower()
    notes = (data.get("notes") or "").strip() or None
    if decision not in ("approved", "rejected"):
        return jsonify({"error": "decision must be 'approved' or 'rejected'."}), 400
    if booking.status in ("cancelled", "expired", "completed", "rejected"):
        return jsonify({"error": f"Cannot change owner decision for a {booking.status} booking."}), 400

    booking.owner_approval_status = decision
    booking.owner_decision_notes = notes

    if decision == "rejected":
        booking.status = "rejected"
        create_notification(
            user_id=booking.user_id,
            title="Booking rejected by owner",
            message=f"Booking {booking.booking_code} was rejected. {notes or ''}".strip(),
        )
        db.session.commit()
        return jsonify({"booking": booking.to_dict()}), 200

    db.session.commit()
    # Attempt confirmation if OTP is already verified
    if booking.booking_otp_verified:
        try:
            booking = try_confirm_booking(booking)
        except RuntimeError as exc:
            return jsonify({"error": str(exc)}), 409
    else:
        create_notification(
            user_id=booking.user_id,
            title="Booking approved by owner",
            message=f"Owner approved {booking.booking_code}. Complete pending OTP verification to confirm.",
        )
        db.session.commit()

    return jsonify({"booking": booking.to_dict()}), 200


@bookings_bp.post("/bookings/<int:booking_id>/cancel")
@require_auth
def cancel_booking(booking_id: int):
    booking = db.session.get(Booking, booking_id)
    if not booking:
        return jsonify({"error": "Booking not found."}), 404
    if booking.user_id != g.current_user.id and g.current_user.role != "admin":
        return jsonify({"error": "Forbidden."}), 403
    if booking.status in ("cancelled", "rejected", "expired", "completed"):
        return jsonify({"error": f"Booking cannot be cancelled (current status: {booking.status})."}), 400

    booking.status = "cancelled"
    create_notification(
        user_id=booking.user_id,
        title="Booking cancelled",
        message=f"Booking {booking.booking_code} has been cancelled.",
    )
    if booking.hall and booking.hall.owner and booking.hall.owner.user_id:
        create_notification(
            user_id=booking.hall.owner.user_id,
            title=f"Booking cancelled: {booking.booking_code}",
            message=f"Customer cancelled booking {booking.booking_code} for {booking.hall.name} on {booking.event_date.isoformat()}.",
        )
    db.session.commit()
    return jsonify({"booking": booking.to_dict()}), 200


@bookings_bp.post("/bookings/<int:booking_id>/complete")
@require_role("owner", "admin")
def complete_booking(booking_id: int):
    booking = db.session.get(Booking, booking_id)
    if not booking:
        return jsonify({"error": "Booking not found."}), 404
    if g.current_user.role == "owner":
        owner = HallOwner.query.filter_by(user_id=g.current_user.id).first()
        if not owner or booking.hall.owner_id != owner.id:
            return jsonify({"error": "You are not the owner of this hall."}), 403
    if booking.status != "confirmed":
        return jsonify({"error": "Only confirmed bookings can be marked completed."}), 400
    booking.status = "completed"
    db.session.commit()
    return jsonify({"booking": booking.to_dict()}), 200
