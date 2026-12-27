from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
import secrets
from flask import current_app

from app.extensions import db
from app.models import Booking, BookingDraft, Hall, User
from app.services.hall_service import calculate_booking_amount, has_booking_conflict
from app.services.notification_service import create_notification


def create_draft(
    hall: Hall,
    event_type: str,
    event_date: date,
    start_time: time,
    end_time: time,
    guest_count: int,
    location_query: str | None = None,
    budget: float | None = None,
    contact_name: str | None = None,
    contact_phone: str | None = None,
    notes: str | None = None,
    user_id: int | None = None,
    voice_session_id: int | None = None,
    source: str = "web",
    facility_ids: list[int] | None = None,
) -> BookingDraft:
    if not hall.is_active:
        raise ValueError("Selected hall is not currently accepting bookings.")
    if guest_count > hall.capacity:
        raise ValueError(f"Guest count ({guest_count}) exceeds hall capacity ({hall.capacity}).")

    conflicts = has_booking_conflict(hall.id, event_date, start_time, end_time)
    if conflicts:
        raise RuntimeError("Selected hall is already booked for the requested time slot.")

    quote = calculate_booking_amount(hall, event_date, start_time, end_time, facility_ids=facility_ids)
    expires_at = datetime.now(timezone.utc) + timedelta(
        hours=current_app.config["BOOKING_DRAFT_EXPIRY_HOURS"]
    )

    draft = BookingDraft(
        draft_code=f"DRF-{secrets.token_hex(4).upper()}",
        user_id=user_id,
        voice_session_id=voice_session_id,
        hall_id=hall.id,
        event_type=event_type.strip(),
        location_query=location_query,
        event_date=event_date,
        start_time=start_time,
        end_time=end_time,
        guest_count=guest_count,
        budget=Decimal(str(budget)) if budget is not None else None,
        selected_facility_ids=list(facility_ids or[]),
        quoted_subtotal=Decimal(str(quote["subtotal_amount"])),
        quoted_tax=Decimal(str(quote["tax_amount"])),
        quoted_deposit=Decimal(str(quote["deposit_amount"])),
        quoted_total=Decimal(str(quote["total_amount"])),
        contact_name=contact_name,
        contact_phone=contact_phone,
        notes=notes,
        source=source,
        status="draft",
        expires_at=expires_at,
    )
    db.session.add(draft)
    db.session.commit()
    return draft


def create_booking_from_draft(user: User, draft: BookingDraft) -> Booking:
    
    if draft.status != "draft":
        raise ValueError(f"Draft cannot be converted (current status: {draft.status}).")

    if draft.user_id and draft.user_id != user.id:
        raise PermissionError("This booking draft belongs to another account.")

    # Reject expired drafts. Treat naive database timestamps as UTC.
    now = datetime.now(timezone.utc)
    expires_at = draft.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if expires_at <= now:
        draft.status = "expired"
        db.session.commit()
        raise ValueError("This booking draft has expired. Please create a new draft.")

    # Lock hall row inside transaction when supported (MySQL/Postgres).
    hall_query = db.session.query(Hall).filter(Hall.id == draft.hall_id)
    if db.engine.dialect.name != "sqlite":
        hall_query = hall_query.with_for_update()

    hall = hall_query.first()
    if not hall or not hall.is_active:
        raise ValueError("Hall is unavailable.")

    conflicts = has_booking_conflict(
        hall.id,
        draft.event_date,
        draft.start_time,
        draft.end_time,
    )
    if conflicts:
        db.session.rollback()
        raise RuntimeError(
            "This slot is no longer available due to a conflicting booking."
        )

    owner_status = "pending" if hall.requires_owner_approval else "not_required"
    expiry_minutes = int(current_app.config.get("BOOKING_PAYMENT_EXPIRY_MINUTES", 15))
    payment_deadline = now + timedelta(minutes=expiry_minutes)

    # Preserve the exact price quoted when the draft was created.
    booking = Booking(
        booking_code=f"BKG-{secrets.token_hex(4).upper()}",
        user_id=user.id,
        hall_id=hall.id,
        draft_id=draft.id,
        event_type=draft.event_type,
        event_date=draft.event_date,
        start_time=draft.start_time,
        end_time=draft.end_time,
        guest_count=draft.guest_count,
        subtotal_amount=Decimal(str(draft.quoted_subtotal)),
        tax_amount=Decimal(str(draft.quoted_tax)),
        deposit_amount=Decimal(str(draft.quoted_deposit)),
        total_amount=Decimal(str(draft.quoted_total)),
        owner_approval_status=owner_status,
        status="pending_verification",
        payment_deadline=payment_deadline,
    )

    draft.user_id = user.id
    draft.status = "converted"

    db.session.add(booking)

    create_notification(
        user_id=user.id,
        channel="in_app",
        category="booking",
        title="Booking initiated",
        message=(
            f"Booking {booking.booking_code} created from draft "
            f"{draft.draft_code}. Complete OTP verification to confirm."
        ),
    )

    if hall.owner and hall.owner.user_id:
        create_notification(
            user_id=hall.owner.user_id,
            channel="in_app",
            category="booking",
            title=f"New booking request: {booking.booking_code}",
            message=(
                f"{user.full_name} requested {hall.name} on {booking.event_date.isoformat()} "
                f"({booking.start_time.strftime('%H:%M')}-{booking.end_time.strftime('%H:%M')}) "
                f"for {booking.guest_count} guests."
            ),
        )

    db.session.commit()
    return booking




def try_confirm_booking(booking: Booking) -> Booking:
    """Confirm a booking inside a transaction ONLY when all required gates pass."""
    hall_query = db.session.query(Hall).filter(Hall.id == booking.hall_id)
    if db.engine.dialect.name != "sqlite":
        hall_query = hall_query.with_for_update()
    hall = hall_query.first()
    if not hall:
        raise ValueError("Hall not found.")

    if not booking.booking_otp_verified:
        raise PermissionError("Booking confirmation OTP must be verified before confirming.")
    if hall.requires_owner_approval and booking.owner_approval_status != "approved":
        booking.status = "pending_owner_approval"
        db.session.commit()
        return booking

    conflicts = has_booking_conflict(
        booking.hall_id,
        booking.event_date,
        booking.start_time,
        booking.end_time,
        exclude_booking_id=booking.id,
    )
    if conflicts:
        db.session.rollback()
        raise RuntimeError("Booking conflict detected; cannot confirm overlapping slot.")

    booking.status = "confirmed"
    booking.confirmed_at = datetime.now(timezone.utc)
    create_notification(
        user_id=booking.user_id,
        channel="in_app",
        category="booking",
        title="Booking confirmed",
        message=f"Your booking {booking.booking_code} for {hall.name} on {booking.event_date.isoformat()} is confirmed.",
    )
    if hall.owner and hall.owner.user_id:
        create_notification(
            user_id=hall.owner.user_id,
            channel="in_app",
            category="booking",
            title=f"Booking confirmed: {booking.booking_code}",
            message=f"Booking {booking.booking_code} for {hall.name} on {booking.event_date.isoformat()} is now confirmed.",
        )
    db.session.commit()
    return booking
