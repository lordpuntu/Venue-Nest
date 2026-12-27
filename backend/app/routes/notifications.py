from flask import Blueprint, g, jsonify

from app.extensions import db
from app.models import Notification
from app.services.auth_service import require_auth

notifications_bp = Blueprint("notifications", __name__, url_prefix="/api/notifications")


@notifications_bp.get("")
@require_auth
def list_notifications():
    items = (
        Notification.query.filter_by(user_id=g.current_user.id)
        .order_by(Notification.created_at.desc())
        .all()
    )
    unread_count = sum(1 for n in items if not n.is_read)
    return jsonify({"notifications": [n.to_dict() for n in items], "unread_count": unread_count}), 200


@notifications_bp.post("/<int:notification_id>/read")
@require_auth
def mark_read(notification_id: int):
    item = db.session.get(Notification, notification_id)
    if not item or item.user_id != g.current_user.id:
        return jsonify({"error": "Notification not found."}), 404
    item.is_read = True
    db.session.commit()
    return jsonify({"notification": item.to_dict()}), 200


@notifications_bp.post("/read-all")
@require_auth
def mark_all_read():
    Notification.query.filter_by(user_id=g.current_user.id, is_read=False).update({"is_read": True})
    db.session.commit()
    return jsonify({"message": "All notifications marked as read."}), 200
