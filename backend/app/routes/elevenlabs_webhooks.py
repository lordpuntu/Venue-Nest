from functools import wraps
from flask import Blueprint, jsonify, request

from app.extensions import db
from app.models import Booking, Hall, HallOwner, User
from app.schemas.validation import (
    ValidationError,
    parse_date,
    parse_time,
    require_phone,
    require_positive_int,
    validate_time_range,
)
from app.services.booking_service import create_draft, try_confirm_booking
from app.services.elevenlabs_service import (
    get_or_create_voice_session,
    verify_elevenlabs_webhook_request,
)
from app.services.hall_service import (
    calculate_booking_amount as calc_amount,
    has_booking_conflict,
    search_halls as search_halls_service,
)
from app.services.notification_service import create_notification

elevenlabs_bp = Blueprint("elevenlabs", __name__, url_prefix="/api/webhooks/elevenlabs")


def require_elevenlabs_secret(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        ok, err = verify_elevenlabs_webhook_request()
        if not ok:
            return jsonify({"error": err}), 401
        return fn(*args, **kwargs)
    return wrapper


@elevenlabs_bp.post("/search_halls")
@require_elevenlabs_secret
def tool_search_halls():
    data = request.get_json(silent=True) or {}
    session = get_or_create_voice_session(data.get("conversation_id"), collected_context=data)

    try:
        guest_count = require_positive_int(data["guest_count"], "guest_count") if data.get("guest_count") else None
        budget = float(data["budget"]) if data.get("budget") not in (None, "") else None
        event_date = parse_date(data["event_date"]) if data.get("event_date") else None
        start_time = parse_time(data["start_time"], "start_time") if data.get("start_time") else None
        end_time = parse_time(data["end_time"], "end_time") if data.get("end_time") else None
        if start_time and end_time:
            validate_time_range(start_time, end_time)
    except (ValidationError, ValueError) as exc:
        return jsonify({"error": str(exc)}), 400

    halls = search_halls_service(
        location=data.get("location"),
        event_type=data.get("event_type"),
        guest_count=guest_count,
        budget=budget,
        event_date=event_date,
        start_time=start_time,
        end_time=end_time,
    )
    return jsonify(
        {
            "tool": "search_halls",
            "voice_session_id": session.id if session else None,
            "count": len(halls),
            "halls": halls,
        }
    ), 200


@elevenlabs_bp.post("/check_availability")
@require_elevenlabs_secret
def tool_check_availability():
    data = request.get_json(silent=True) or {}
    get_or_create_voice_session(data.get("conversation_id"), collected_context=data)
    try:
        hall_id = require_positive_int(data.get("hall_id"), "hall_id")
        event_date = parse_date(data.get("event_date"))
        start_time = parse_time(data.get("start_time"), "start_time")
        end_time = parse_time(data.get("end_time"), "end_time")
        validate_time_range(start_time, end_time)
    except ValidationError as exc:
        return jsonify({"error": exc.message, "field": exc.field}), 400

    hall = db.session.get(Hall, hall_id)
    if not hall or not hall.is_active:
        return jsonify({"error": "Hall not found."}), 404

    conflicts = has_booking_conflict(hall.id, event_date, start_time, end_time)
    return jsonify(
        {
            "tool": "check_availability",
            "hall_id": hall.id,
            "hall_name": hall.name,
            "event_date": event_date.isoformat(),
            "start_time": start_time.strftime("%H:%M"),
            "end_time": end_time.strftime("%H:%M"),
            "available": len(conflicts) == 0,
            "conflict_count": len(conflicts),
        }
    ), 200


@elevenlabs_bp.post("/get_hall_details")
@require_elevenlabs_secret
def tool_get_hall_details():
    data = request.get_json(silent=True) or {}
    get_or_create_voice_session(data.get("conversation_id"))
    try:
        hall_id = require_positive_int(data.get("hall_id"), "hall_id")
    except ValidationError as exc:
        return jsonify({"error": exc.message, "field": exc.field}), 400

    hall = db.session.get(Hall, hall_id)
    if not hall or not hall.is_active:
        return jsonify({"error": "Hall not found."}), 404
    return jsonify({"tool": "get_hall_details", "hall": hall.to_dict(include_details=True)}), 200


@elevenlabs_bp.post("/calculate_booking_amount")
@require_elevenlabs_secret
def tool_calculate_booking_amount():
    data = request.get_json(silent=True) or {}
    get_or_create_voice_session(data.get("conversation_id"))
    try:
        hall_id = require_positive_int(data.get("hall_id"), "hall_id")
        event_date = parse_date(data.get("event_date"))
        start_time = parse_time(data.get("start_time"), "start_time")
        end_time = parse_time(data.get("end_time"), "end_time")
        validate_time_range(start_time, end_time)
        facility_ids = data.get("facility_ids") or []
    except ValidationError as exc:
        return jsonify({"error": exc.message, "field": exc.field}), 400

    hall = db.session.get(Hall, hall_id)
    if not hall or not hall.is_active:
        return jsonify({"error": "Hall not found."}), 404

    quote = calc_amount(hall, event_date, start_time, end_time, facility_ids=facility_ids)
    return jsonify({"tool": "calculate_booking_amount", "quote": quote}), 200


@elevenlabs_bp.post("/create_booking_draft")
@require_elevenlabs_secret
def tool_create_booking_draft():
    """Creates a non-confirmed booking draft from voice assistant requirements."""
    data = request.get_json(silent=True) or {}
    session = get_or_create_voice_session(data.get("conversation_id"), collected_context=data)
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
            contact_name=data.get("contact_name"),
            contact_phone=data.get("contact_phone"),
            notes=data.get("notes"),
            user_id=None,
            voice_session_id=session.id if session else None,
            source="elevenlabs_voice",
            facility_ids=data.get("facility_ids") or [],
        )
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 409
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    summary = (
        f"I have created booking draft {draft.draft_code} for {hall.name} on "
        f"{draft.event_date.isoformat()} from {draft.start_time.strftime('%H:%M')} to "
        f"{draft.end_time.strftime('%H:%M')} for {draft.guest_count} guests. "
        f"Estimated total is INR {float(draft.quoted_total):.2f} including tax and deposit. "
        "Please note this is a draft only and is NOT a confirmed booking. "
        "Sign in on the website to complete OTP verification, document upload if required, "
        "payment verification, and owner approval."
    )
    return jsonify(
        {
            "tool": "create_booking_draft",
            "is_confirmed": False,
            "draft": draft.to_dict(),
            "spoken_summary": summary,
        }
    ), 201


def _safe_booking_summary(booking: Booking) -> dict:
    """Return booking status without exposing private customer email, phone, or OTPs."""
    return {
        "booking_id": booking.id,
        "booking_code": booking.booking_code,
        "hall_id": booking.hall_id,
        "hall_name": booking.hall.name if booking.hall else None,
        "hall_location": f"{booking.hall.locality}, {booking.hall.city}" if booking.hall else None,
        "event_type": booking.event_type,
        "event_date": booking.event_date.isoformat(),
        "start_time": booking.start_time.strftime("%H:%M"),
        "end_time": booking.end_time.strftime("%H:%M"),
        "guest_count": booking.guest_count,
        "total_amount": float(booking.total_amount),
        "status": booking.status,
        "booking_otp_verified": booking.booking_otp_verified,
        "owner_approval_status": booking.owner_approval_status,
        "is_confirmed": booking.status == "confirmed",
    }


@elevenlabs_bp.post("/get_booking_status")
@require_elevenlabs_secret
def tool_get_booking_status():
    """Check an existing booking status by booking_code (safe summary, no PII/OTPs)."""
    data = request.get_json(silent=True) or {}
    get_or_create_voice_session(data.get("conversation_id"))
    booking_code = (data.get("booking_code") or "").strip().upper()
    if not booking_code:
        return jsonify({"error": "booking_code is required.", "field": "booking_code"}), 400

    booking = Booking.query.filter_by(booking_code=booking_code).first()
    if not booking:
        return jsonify({"error": "Booking not found."}), 404

    return jsonify({"tool": "get_booking_status", "booking": _safe_booking_summary(booking)}), 200


@elevenlabs_bp.post("/cancel_booking")
@require_elevenlabs_secret
def tool_cancel_booking():
    """Cancel a booking after verifying the customer's registered phone number."""
    data = request.get_json(silent=True) or {}
    get_or_create_voice_session(data.get("conversation_id"))
    booking_code = (data.get("booking_code") or "").strip().upper()
    if not booking_code:
        return jsonify({"error": "booking_code is required.", "field": "booking_code"}), 400

    try:
        phone = require_phone(data.get("customer_phone"))
    except ValidationError as exc:
        return jsonify({"error": exc.message, "field": exc.field}), 400

    booking = Booking.query.filter_by(booking_code=booking_code).first()
    if not booking or not booking.user or booking.user.phone != phone:
        return jsonify({"error": "Booking not found or customer verification failed."}), 403

    if booking.status in ("cancelled", "rejected", "expired", "completed"):
        return jsonify({"error": f"Booking cannot be cancelled (current status: {booking.status})."}), 400

    booking.status = "cancelled"
    create_notification(
        user_id=booking.user_id,
        title="Booking cancelled",
        message=f"Booking {booking.booking_code} was cancelled via AI receptionist.",
    )
    if booking.hall and booking.hall.owner and booking.hall.owner.user_id:
        create_notification(
            user_id=booking.hall.owner.user_id,
            title=f"Booking cancelled: {booking.booking_code}",
            message=f"Customer cancelled booking {booking.booking_code} for {booking.hall.name}.",
        )
    db.session.commit()
    return jsonify({"tool": "cancel_booking", "booking": _safe_booking_summary(booking)}), 200


@elevenlabs_bp.post("/owner_decision")
@require_elevenlabs_secret
def tool_owner_decision():
    """Accept or reject a booking request after verifying hall owner identity & slot availability."""
    data = request.get_json(silent=True) or {}
    get_or_create_voice_session(data.get("conversation_id"))
    booking_code = (data.get("booking_code") or "").strip().upper()
    owner_email = (data.get("owner_email") or "").strip().lower()
    decision = (data.get("decision") or "").strip().lower()
    notes = (data.get("notes") or "").strip() or None

    if not booking_code or not owner_email or decision not in ("approved", "rejected"):
        return jsonify({"error": "booking_code, owner_email, and decision ('approved'|'rejected') are required."}), 400

    owner_user = User.query.filter_by(email=owner_email, role="owner", is_active=True).first()
    if not owner_user:
        return jsonify({"error": "Authorized venue owner not found."}), 403

    owner_profile = HallOwner.query.filter_by(user_id=owner_user.id).first()
    booking = Booking.query.filter_by(booking_code=booking_code).first()
    if not booking or not owner_profile or booking.hall.owner_id != owner_profile.id:
        return jsonify({"error": "Booking not found for this venue owner."}), 403

    if booking.status in ("cancelled", "expired", "completed", "rejected"):
        return jsonify({"error": f"Cannot change owner decision for a {booking.status} booking."}), 400

    # Check availability immediately before owner acceptance
    if decision == "approved":
        conflicts = has_booking_conflict(
            booking.hall_id,
            booking.event_date,
            booking.start_time,
            booking.end_time,
            exclude_booking_id=booking.id,
        )
        if conflicts:
            return jsonify({"error": "Slot is no longer available due to a conflicting booking."}), 409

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
        return jsonify({"tool": "owner_decision", "booking": _safe_booking_summary(booking)}), 200

    db.session.commit()
    if booking.booking_otp_verified:
        try:
            booking = try_confirm_booking(booking)
        except RuntimeError as exc:
            return jsonify({"error": str(exc)}), 409
    else:
        create_notification(
            user_id=booking.user_id,
            title="Booking approved by owner",
            message=f"Owner approved {booking.booking_code}. Complete OTP verification to confirm.",
        )
        db.session.commit()

    return jsonify({"tool": "owner_decision", "booking": _safe_booking_summary(booking)}), 200
