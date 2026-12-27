from datetime import date, datetime, time
from decimal import Decimal, ROUND_HALF_UP
import math
from sqlalchemy import and_

from app.models import Booking, Hall
from app.services.location_service import (
    REFERENCE_COORDS,
    correct_location_spelling,
    resolve_coordinates,
)

BLOCKING_BOOKING_STATUSES = (
    "pending_verification",
    "pending_payment",
    "pending_owner_approval",
    "confirmed",
)

# Backwards-compatible alias for existing imports
LOCALITY_COORDS = REFERENCE_COORDS

DEFAULT_NEARBY_RADIUS_KM = 8.0


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2) ** 2
    )
    return r * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _resolve_hall_coords(hall: Hall) -> tuple[float, float] | None:
    lat = getattr(hall, "latitude", None)
    lng = getattr(hall, "longitude", None)
    if lat is not None and lng is not None:
        return (float(lat), float(lng))
    return resolve_coordinates(hall.locality)


def _to_decimal(value) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def has_booking_conflict(
    hall_id: int,
    event_date: date,
    start_time: time,
    end_time: time,
    exclude_booking_id: int | None = None,
) -> list[Booking]:
    query = Booking.query.filter(
        Booking.hall_id == hall_id,
        Booking.event_date == event_date,
        Booking.status.in_(BLOCKING_BOOKING_STATUSES),
        and_(Booking.start_time < end_time, Booking.end_time > start_time),
    )
    if exclude_booking_id is not None:
        query = query.filter(Booking.id != exclude_booking_id)
    return query.all()


def search_halls(
    location: str | None = None,
    event_type: str | None = None,
    guest_count: int | None = None,
    budget: float | None = None,
    event_date: date | None = None,
    start_time: time | None = None,
    end_time: time | None = None,
    user_lat: float | None = None,
    user_lng: float | None = None,
    radius_km: float = DEFAULT_NEARBY_RADIUS_KM,
) -> list[dict]:
    query = Hall.query.filter(Hall.is_active.is_(True))

    if guest_count:
        query = query.filter(Hall.capacity >= guest_count)

    halls = query.order_by(Hall.full_day_rate.asc()).all()
    known_names = [h.locality for h in halls if h.locality] + [h.city for h in halls if h.city]
    results = []
    loc_lower = (
        correct_location_spelling(location, known_names=known_names) if location else None
    )
    event_lower = event_type.strip().lower() if event_type else None

    target_coords: tuple[float, float] | None = None
    if user_lat is not None and user_lng is not None:
        target_coords = (user_lat, user_lng)
    elif loc_lower:
        target_coords = resolve_coordinates(loc_lower, known_names=known_names)

    for hall in halls:
        if event_lower:
            supported = [e.lower() for e in (hall.event_types or [])]
            if event_lower not in supported:
                continue
        if budget is not None:
            min_cost = min(float(hall.full_day_rate), float(hall.hourly_rate) * 4)
            if min_cost > budget:
                continue

        distance_km: float | None = None
        match_type = "all"
        is_exact = bool(
            loc_lower
            and (loc_lower in hall.locality.lower() or loc_lower in hall.city.lower())
        )

        if target_coords is not None:
            hall_coords = _resolve_hall_coords(hall)
            if hall_coords is not None:
                distance_km = round(
                    _haversine_km(
                        target_coords[0], target_coords[1], hall_coords[0], hall_coords[1]
                    ),
                    1,
                )

        if loc_lower or (user_lat is not None and user_lng is not None):
            if is_exact:
                match_type = "exact_locality"
            elif distance_km is not None and distance_km <= radius_km:
                match_type = "nearby"
            elif distance_km is None and is_exact:
                match_type = "distance_unverified"
            else:
                # Exclude distant or unrelated venues
                continue

        item = hall.to_dict()
        item["distance_km"] = distance_km
        item["match_type"] = match_type
        item["distance_verified"] = distance_km is not None
        if event_date and start_time and end_time:
            conflicts = has_booking_conflict(hall.id, event_date, start_time, end_time)
            item["available_for_slot"] = len(conflicts) == 0
        results.append(item)

    # Sort: exact locality first, then nearest distance, then price
    if loc_lower or target_coords is not None:
        results.sort(
            key=lambda x: (
                0 if x.get("match_type") == "exact_locality" else 1,
                x.get("distance_km") if x.get("distance_km") is not None else 9999.0,
                x.get("full_day_rate", 0),
            )
        )

    return results


def calculate_booking_amount(
    hall: Hall,
    event_date: date,
    start_time: time,
    end_time: time,
    facility_ids: list[int] | None = None,
) -> dict:
    dt_start = datetime.combine(event_date, start_time)
    dt_end = datetime.combine(event_date, end_time)
    duration_hours = Decimal(str((dt_end - dt_start).total_seconds() / 3600))
    if duration_hours <= 0:
        raise ValueError("Duration must be greater than zero.")

    # Full-day pricing automatically applies when booking >= 8 hours or cheaper than hourly sum
    hourly_total = _to_decimal(hall.hourly_rate) * duration_hours
    full_day_total = _to_decimal(hall.full_day_rate)
    if duration_hours >= Decimal("8") or hourly_total > full_day_total:
        base_charge = full_day_total
        pricing_mode = "full_day"
    else:
        base_charge = _to_decimal(hourly_total)
        pricing_mode = "hourly"

    facility_total = Decimal("0.00")
    selected_facilities = []
    if facility_ids:
        wanted = set(facility_ids)
        for fac in hall.facilities:
            if fac.id in wanted and fac.is_available:
                charge = _to_decimal(fac.extra_charge)
                facility_total += charge
                selected_facilities.append({"id": fac.id, "name": fac.name, "extra_charge": float(charge)})

    cleaning_fee = _to_decimal(hall.cleaning_fee)
    subtotal = _to_decimal(base_charge + facility_total + cleaning_fee)
    tax_rate = _to_decimal(hall.tax_rate_percent)
    tax_amount = _to_decimal(subtotal * tax_rate / Decimal("100"))
    deposit_amount = _to_decimal(hall.security_deposit)
    total_amount = _to_decimal(subtotal + tax_amount + deposit_amount)

    return {
        "hall_id": hall.id,
        "hall_name": hall.name,
        "pricing_mode": pricing_mode,
        "duration_hours": float(duration_hours.quantize(Decimal("0.01"))),
        "base_charge": float(base_charge),
        "facility_total": float(facility_total),
        "selected_facilities": selected_facilities,
        "cleaning_fee": float(cleaning_fee),
        "subtotal_amount": float(subtotal),
        "tax_rate_percent": float(tax_rate),
        "tax_amount": float(tax_amount),
        "deposit_amount": float(deposit_amount),
        "total_amount": float(total_amount),
    }
