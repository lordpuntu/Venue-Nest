from datetime import datetime, timezone
from app.extensions import db
from app.models import Booking
from app.services.notification_service import create_notification

EXPIRABLE_STATUSES = ("pending_verification", "pending_payment")
EXPIRY_NOTIFICATION_MESSAGE = (
    "Your VenueNest booking has expired because verification was not completed within the "
    "allowed time. The reserved hall slot is now available again. You can create a new booking."
)


def _utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def expire_unpaid_bookings(now: datetime | None = None) -> int:
    """Safely expire overdue bookings that have NOT completed OTP verification.

    Bookings that have completed OTP verification (even without online payment)
    must NOT expire. Uses row locking on MySQL/Postgres for race safety.
    """
    current_time = now or datetime.now(timezone.utc)
    candidates = Booking.query.filter(
        Booking.status.in_(EXPIRABLE_STATUSES),
        Booking.booking_otp_verified.is_(False),
        Booking.payment_deadline.isnot(None),
        Booking.payment_deadline <= current_time,
    ).all()

    expired_count = 0
    for candidate in candidates:
        try:
            query = db.session.query(Booking).filter(Booking.id == candidate.id)
            if db.engine.dialect.name != "sqlite":
                query = query.with_for_update()
            booking = query.first()
            if not booking:
                continue
            if booking.status not in EXPIRABLE_STATUSES or booking.booking_otp_verified:
                continue
            deadline = _utc(booking.payment_deadline)
            if deadline is None or deadline > current_time:
                continue

            booking.status = "expired"
            booking.expired_at = current_time

            create_notification(
                user_id=booking.user_id,
                channel="in_app",
                category="booking_expiry",
                title=f"Booking {booking.booking_code} expired",
                message=EXPIRY_NOTIFICATION_MESSAGE,
            )
            db.session.commit()
            expired_count += 1
        except Exception:
            db.session.rollback()
            raise

    return expired_count
