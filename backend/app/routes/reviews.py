from flask import Blueprint, g, jsonify, request

from app.extensions import db
from app.models import Booking, Hall, Review
from app.services.auth_service import require_auth, require_role

reviews_bp = Blueprint("reviews", __name__, url_prefix="/api")


@reviews_bp.get("/halls/<int:hall_id>/reviews")
def list_hall_reviews(hall_id: int):
    hall = db.session.get(Hall, hall_id)
    if not hall:
        return jsonify({"error": "Hall not found."}), 404
    reviews = (
        Review.query.filter_by(hall_id=hall_id, moderation_status="approved")
        .order_by(Review.created_at.desc())
        .all()
    )
    return jsonify({"reviews": [r.to_dict() for r in reviews]}), 200


@reviews_bp.post("/reviews")
@require_auth
def submit_review():
    data = request.get_json(silent=True) or {}
    booking_id = data.get("booking_id")
    rating = data.get("rating")
    comment = (data.get("comment") or "").strip()

    if not booking_id or rating is None or len(comment) < 5:
        return jsonify({"error": "booking_id, rating (1-5), and comment (min 5 chars) are required."}), 400

    try:
        rating_val = int(rating)
    except (TypeError, ValueError):
        return jsonify({"error": "rating must be an integer between 1 and 5."}), 400
    if rating_val < 1 or rating_val > 5:
        return jsonify({"error": "rating must be between 1 and 5."}), 400

    booking = db.session.get(Booking, int(booking_id))
    if not booking or booking.user_id != g.current_user.id:
        return jsonify({"error": "Eligible booking not found for this user."}), 404
    if booking.status not in ("confirmed", "completed"):
        return jsonify({"error": "Only confirmed or completed bookings can be reviewed."}), 403

    if Review.query.filter_by(booking_id=booking.id).first():
        return jsonify({"error": "A review has already been submitted for this booking."}), 409

    review = Review(
        user_id=g.current_user.id,
        hall_id=booking.hall_id,
        booking_id=booking.id,
        rating=rating_val,
        comment=comment,
        moderation_status="approved",
    )
    db.session.add(review)
    db.session.commit()
    return jsonify({"review": review.to_dict()}), 201


@reviews_bp.post("/reviews/<int:review_id>/moderate")
@require_role("admin")
def moderate_review(review_id: int):
    review = db.session.get(Review, review_id)
    if not review:
        return jsonify({"error": "Review not found."}), 404
    data = request.get_json(silent=True) or {}
    decision = (data.get("status") or "").strip().lower()
    if decision not in ("approved", "rejected", "pending"):
        return jsonify({"error": "status must be approved, rejected, or pending."}), 400
    review.moderation_status = decision
    db.session.commit()
    return jsonify({"review": review.to_dict()}), 200
