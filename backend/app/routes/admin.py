from flask import Blueprint, jsonify, request

from app.extensions import db
from app.models import Booking, FraudAlert, Hall, HallOwner, Payment, Review, User
from app.services.auth_service import require_role

admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")


@admin_bp.get("/dashboard")
@require_role("admin")
def admin_dashboard():
    users_count = User.query.count()
    owners_count = HallOwner.query.count()
    halls = Hall.query.all()
    bookings = Booking.query.order_by(Booking.created_at.desc()).all()
    payments = Payment.query.all()
    fraud_open = FraudAlert.query.filter_by(status="open").count()
    reviews = Review.query.order_by(Review.created_at.desc()).limit(20).all()

    verified_revenue = sum(float(p.amount) for p in payments if p.status == "verified")
    status_counts: dict[str, int] = {}
    for b in bookings:
        status_counts[b.status] = status_counts.get(b.status, 0) + 1

    pending_payment_bookings = [
        b.to_dict() for b in bookings if b.status in ("pending_verification", "pending_payment") and not b.payment_verified
    ]
    expired_bookings = [b.to_dict() for b in bookings if b.status == "expired"]

    return jsonify(
        {
            "stats": {
                "total_users": users_count,
                "total_owners": owners_count,
                "total_venues": len(halls),
                "pending_venue_approvals": sum(1 for h in halls if not h.is_active),
                "total_bookings": len(bookings),
                "pending_payment_bookings": len(pending_payment_bookings),
                "expired_bookings": len(expired_bookings),
                "verified_revenue": round(verified_revenue, 2),
                "open_fraud_alerts": fraud_open,
                "booking_status_breakdown": status_counts,
            },
            "recent_bookings": [b.to_dict() for b in bookings[:15]],
            "pending_payment_list": pending_payment_bookings[:10],
            "recently_expired_bookings": expired_bookings[:10],
            "recent_reviews": [r.to_dict() for r in reviews],
        }
    ), 200


@admin_bp.get("/users")
@require_role("admin")
def list_users():
    users = User.query.order_by(User.created_at.desc()).all()
    return jsonify({"users": [u.to_dict() for u in users]}), 200


@admin_bp.get("/halls")
@require_role("admin")
def list_halls():
    halls = Hall.query.order_by(Hall.created_at.desc()).all()
    return jsonify({"halls": [h.to_dict(include_details=True) for h in halls]}), 200


@admin_bp.post("/halls/<int:hall_id>/approval")
@require_role("admin")
def set_hall_approval(hall_id: int):
    hall = db.session.get(Hall, hall_id)
    if not hall:
        return jsonify({"error": "Venue not found."}), 404
    data = request.get_json(silent=True) or {}
    hall.is_active = bool(data.get("is_active", True))
    db.session.commit()
    return jsonify({"hall": hall.to_dict(include_details=True)}), 200
