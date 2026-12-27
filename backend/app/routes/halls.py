from flask import Blueprint, jsonify, request

from app.extensions import db
from app.models import Hall
from app.schemas.validation import (
    ValidationError,
    parse_date,
    parse_time,
    require_positive_int,
    validate_time_range,
)
from app.services.hall_service import (
    calculate_booking_amount as calc_amount,
    has_booking_conflict,
    search_halls as search_halls_service,
)

halls_bp = Blueprint("halls", __name__, url_prefix="/api/halls")


@halls_bp.get("")
@halls_bp.get("/search")
def search_halls():
    location = request.args.get("location")
    event_type = request.args.get("event_type")
    guest_count_raw = request.args.get("guest_count")
    budget_raw = request.args.get("budget")
    event_date_raw = request.args.get("event_date")
    start_time_raw = request.args.get("start_time")
    end_time_raw = request.args.get("end_time")
    lat_raw = request.args.get("lat")
    lng_raw = request.args.get("lng")
    radius_raw = request.args.get("radius_km")

    try:
        guest_count = require_positive_int(guest_count_raw, "guest_count") if guest_count_raw else None
        budget = float(budget_raw) if budget_raw else None
        if budget is not None and budget < 0:
            raise ValidationError("budget cannot be negative.", "budget")
        user_lat = float(lat_raw) if lat_raw not in (None, "") else None
        user_lng = float(lng_raw) if lng_raw not in (None, "") else None
        radius_km = float(radius_raw) if radius_raw not in (None, "") else 8.0
        event_date = parse_date(event_date_raw) if event_date_raw else None
        start_time = parse_time(start_time_raw, "start_time") if start_time_raw else None
        end_time = parse_time(end_time_raw, "end_time") if end_time_raw else None
        if start_time and end_time:
            validate_time_range(start_time, end_time)
    except (ValidationError, ValueError) as exc:
        return jsonify({"error": str(exc)}), 400

    results = search_halls_service(
        location=location,
        event_type=event_type,
        guest_count=guest_count,
        budget=budget,
        event_date=event_date,
        start_time=start_time,
        end_time=end_time,
        user_lat=user_lat,
        user_lng=user_lng,
        radius_km=radius_km,
    )
    return jsonify({"count": len(results), "halls": results}), 200


@halls_bp.post("/assistant-query")
def assistant_query():
    """Unified natural-language venue search with follow-up conversation context."""
    from app.services.location_service import extract_query_intent

    data = request.get_json(silent=True) or {}
    text = (data.get("query") or "").strip()
    if not text:
        return jsonify({"error": "query is required."}), 400

    prior_context = data.get("context") if isinstance(data.get("context"), dict) else {}
    all_halls = Hall.query.filter(Hall.is_active.is_(True)).all()
    known_names = [h.locality for h in all_halls if h.locality] + [
        h.city for h in all_halls if h.city
    ]

    extracted = extract_query_intent(text, known_names=known_names)
    merged_context = dict(prior_context)
    merged_context.update(extracted)

    user_lat = data.get("lat")
    user_lng = data.get("lng")
    location = merged_context.get("location")
    if extracted.get("near_me") and user_lat is not None and user_lng is not None:
        location = None
        merged_context.pop("location", None)

    event_date = None
    if merged_context.get("event_date"):
        try:
            event_date = parse_date(merged_context["event_date"])
        except ValidationError:
            event_date = None

    results = search_halls_service(
        location=location,
        event_type=merged_context.get("event_type"),
        guest_count=merged_context.get("guest_count"),
        budget=merged_context.get("budget"),
        event_date=event_date,
        user_lat=float(user_lat) if user_lat is not None else None,
        user_lng=float(user_lng) if user_lng is not None else None,
    )

    if not results:
        loc_note = f" in or near {location}" if location else ""
        reply = (
            f"No halls were found{loc_note} matching your requirements. "
            "Try adjusting the location, guest count, or event type."
        )
    else:
        summaries = []
        for h in results[:3]:
            dist = (
                f"{h['distance_km']} km away"
                if h.get("distance_km") is not None
                else "distance could not be verified"
            )
            summaries.append(
                f"{h['name']} ({h['locality']}, {h['city']}) — {dist}, "
                f"{h['capacity']} guests, ₹{h['full_day_rate']:,.0f}/day"
            )
        loc_label = f" near {location}" if location else ""
        reply = f"Found {len(results)} matching venue(s){loc_label}: " + "; ".join(summaries) + "."

    return jsonify(
        {
            "reply": reply,
            "count": len(results),
            "halls": results,
            "context": merged_context,
        }
    ), 200


@halls_bp.get("/<int:hall_id>")
def get_hall_details(hall_id: int):
    hall = db.session.get(Hall, hall_id)
    if not hall or not hall.is_active:
        return jsonify({"error": "Hall not found."}), 404
    return jsonify({"hall": hall.to_dict(include_details=True)}), 200


@halls_bp.get("/<int:hall_id>/availability")
def check_availability(hall_id: int):
    hall = db.session.get(Hall, hall_id)
    if not hall or not hall.is_active:
        return jsonify({"error": "Hall not found."}), 404

    try:
        event_date = parse_date(request.args.get("event_date"))
        start_time = parse_time(request.args.get("start_time"), "start_time")
        end_time = parse_time(request.args.get("end_time"), "end_time")
        validate_time_range(start_time, end_time)
    except ValidationError as exc:
        return jsonify({"error": exc.message, "field": exc.field}), 400

    conflicts = has_booking_conflict(hall.id, event_date, start_time, end_time)
    return jsonify(
        {
            "hall_id": hall.id,
            "hall_name": hall.name,
            "event_date": event_date.isoformat(),
            "start_time": start_time.strftime("%H:%M"),
            "end_time": end_time.strftime("%H:%M"),
            "available": len(conflicts) == 0,
            "conflict_count": len(conflicts),
            "conflicting_slots": [
                {
                    "start_time": b.start_time.strftime("%H:%M"),
                    "end_time": b.end_time.strftime("%H:%M"),
                }
                for b in conflicts
            ],
        }
    ), 200


@halls_bp.post("/<int:hall_id>/calculate-amount")
def calculate_booking_amount(hall_id: int):
    hall = db.session.get(Hall, hall_id)
    if not hall or not hall.is_active:
        return jsonify({"error": "Hall not found."}), 404

    data = request.get_json(silent=True) or {}
    try:
        event_date = parse_date(data.get("event_date"))
        start_time = parse_time(data.get("start_time"), "start_time")
        end_time = parse_time(data.get("end_time"), "end_time")
        validate_time_range(start_time, end_time)
        facility_ids = data.get("facility_ids") or []
        if not isinstance(facility_ids, list):
            raise ValidationError("facility_ids must be a list of integers.", "facility_ids")
        quote = calc_amount(hall, event_date, start_time, end_time, facility_ids=facility_ids)
    except (ValidationError, ValueError) as exc:
        return jsonify({"error": str(exc)}), 400

    return jsonify({"quote": quote}), 200
