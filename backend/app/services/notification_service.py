from app.extensions import db
from app.models import Notification


def create_notification(
    user_id: int,
    title: str,
    message: str,
    channel: str = "in_app",
    category: str = "booking",
) -> Notification:
    notification = Notification(
        user_id=user_id,
        channel=channel,
        title=title,
        message=message,
        category=category,
    )
    db.session.add(notification)
    return notification
