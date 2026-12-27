from decimal import Decimal
import re
from flask import Blueprint, g, jsonify, request

from app.extensions import db
from app.models import Booking, Hall, HallFacility, HallOwner
from app.services.auth_service import require_role

owner_bp = Blueprint("owner", __name__, url_prefix="/api/owner")


def _get_or_create_owner_profile(user):
    owner = HallOwner.query.filter_by(user_id=user.id).first()
    if not owner and user.role == "admin":
        return None
    if not owner:
        owner = HallOwner(user_id=user.id, business_name=f"{user.full_name} Venues")
        db.session.add(owner)
        db.session.commit()
    return owner


@owner_bp.get("/dashboard")
@require_role("owner", "admin")
def owner_dashboard():
    owner = _get_or_create_owner_profile(g.current_user)
    if owner:
        halls = Hall.query.filter_by(owner_id=owner.id).all()
    else:
        halls = Hall.query.all()
    hall_ids = [h.id for h in halls]
    bookings = (
        Booking.query.filter(Booking.hall_id.in_(hall_ids))
        .order_by(Booking.created_at.desc())
        .all()
        if hall_ids
        else []
    )
    total_earnings = sum(float(b.total_amount) for b in bookings if b.status == "confirmed")
    return jsonify(
        {
            "owner": owner.to_dict() if owner else None,
            "stats": {
                "total_venues": len(halls),
                "total_bookings": len(bookings),
                "pending_approvals": sum(1 for b in bookings if b.status == "pending_owner_approval"),
                "confirmed_earnings": round(total_earnings, 2),
            },
            "halls": [h.to_dict(include_details=True) for h in halls],
            "bookings": [b.to_dict() for b in bookings],
        }
    ), 200


@owner_bp.post("/halls")
@require_role("owner", "admin")
def create_hall():
    owner = _get_or_create_owner_profile(g.current_user)
    if not owner:
        return jsonify({"error": "Owner profile required to create a venue."}), 400

    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    city = (data.get("city") or "").strip()
    locality = (data.get("locality") or "").strip()
    address = (data.get("address") or "").strip()
    description = (data.get("description") or "Community event venue.").strip()
    if not name or not city or not locality or not address:
        return jsonify({"error": "name, city, locality, and address are required."}), 400

    slug_base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    slug = slug_base
    suffix = 1
    while Hall.query.filter_by(slug=slug).first():
        suffix += 1
        slug = f"{slug_base}-{suffix}"

    hall = Hall(
        owner_id=owner.id,
        name=name,
        slug=slug,
        description=description,
        city=city,
        locality=locality,
        address=address,
        event_types=data.get("event_types") or ["community", "wedding"],
        capacity=int(data.get("capacity") or 200),
        hourly_rate=Decimal(str(data.get("hourly_rate") or 3000)),
        full_day_rate=Decimal(str(data.get("full_day_rate") or 25000)),
        security_deposit=Decimal(str(data.get("security_deposit") or 5000)),
        cleaning_fee=Decimal(str(data.get("cleaning_fee") or 1500)),
        tax_rate_percent=Decimal(str(data.get("tax_rate_percent") or 18)),
        requires_owner_approval=bool(data.get("requires_owner_approval", True)),
        operating_hours=(data.get("operating_hours") or "07:00 - 23:00").strip(),
        rules_policies=(data.get("rules_policies") or "").strip() or None,
        image_url=(data.get("image_url") or "").strip() or None,
        is_demo=False,
    )
    db.session.add(hall)
    db.session.flush()

    for fac_name in data.get("facilities") or []:
        if isinstance(fac_name, str) and fac_name.strip():
            db.session.add(HallFacility(hall_id=hall.id, name=fac_name.strip(), category="general"))

    db.session.commit()
    return jsonify({"hall": hall.to_dict(include_details=True)}), 201


@owner_bp.put("/halls/<int:hall_id>")
@require_role("owner", "admin")
def update_hall(hall_id: int):
    hall = db.session.get(Hall, hall_id)
    if not hall:
        return jsonify({"error": "Venue not found."}), 404
    if g.current_user.role == "owner":
        owner = HallOwner.query.filter_by(user_id=g.current_user.id).first()
        if not owner or hall.owner_id != owner.id:
            return jsonify({"error": "You do not own this venue."}), 403

    data = request.get_json(silent=True) or {}
    for field in ("name", "description", "city", "locality", "address", "operating_hours", "rules_policies", "image_url"):
        if field in data and data[field] is not None:
            setattr(hall, field, str(data[field]).strip())
    if "capacity" in data:
        hall.capacity = int(data["capacity"])
    if "full_day_rate" in data:
        hall.full_day_rate = Decimal(str(data["full_day_rate"]))
    if "hourly_rate" in data:
        hall.hourly_rate = Decimal(str(data["hourly_rate"]))
    if "is_active" in data:
        hall.is_active = bool(data["is_active"])

    db.session.commit()
    return jsonify({"hall": hall.to_dict(include_details=True)}), 200
