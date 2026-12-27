from flask import Blueprint, current_app, g, jsonify, request

from app.extensions import db
from app.models import Booking
from app.services.auth_service import require_auth
from app.services.otp_service import issue_otp, verify_otp

otp_bp = Blueprint("otp", __name__, url_prefix="/api/otp")


@otp_bp.post("/request")
@require_auth
def request_otp():
    data = request.get_json(silent=True) or {}
    purpose = (data.get("purpose") or "").strip()
    reference_type = data.get("reference_type")
    reference_id = data.get("reference_id")

    try:
        if reference_id is not None:
            reference_id = int(reference_id)

        if reference_type == "booking" or purpose == "booking_confirmation":
            if purpose == "booking_confirmation":
                if reference_type != "booking" or reference_id is None:
                    return jsonify({"error": "Booking confirmation OTP requires a booking reference."}), 400

            if reference_type == "booking":
                booking = db.session.get(Booking, reference_id)
                if not booking:
                    return jsonify({"error": "Booking not found."}), 404
                if booking.user_id != g.current_user.id:
                    return jsonify({"error": "You cannot request an OTP for another customer's booking."}), 403

        record, otp_code = issue_otp(
            user=g.current_user,
            purpose=purpose,
            reference_type=reference_type,
            reference_id=reference_id,
        )
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid OTP reference ID."}), 400
    except PermissionError as exc:
        return jsonify({"error": str(exc)}), 429

    payload = {
        "otp": record.to_dict(),
        "notice": "OTP verifies mobile ownership only, not document authenticity.",
    }
    if current_app.config.get("TESTING") or current_app.config.get("SMS_PROVIDER") == "console":
        payload["dev_preview_code"] = otp_code

    return jsonify(payload), 201


@otp_bp.post("/verify")
@require_auth
def verify_otp_route():
    data = request.get_json(silent=True) or {}
    purpose = (data.get("purpose") or "").strip()
    code = (data.get("code") or "").strip()
    reference_type = data.get("reference_type")
    reference_id = data.get("reference_id")
    booking_id = data.get("booking_id")

    booking = None
    try:
        if purpose == "booking_confirmation":
            if reference_type != "booking" or reference_id is None or booking_id is None:
                return jsonify({"error": "Booking confirmation OTP requires matching booking references."}), 400

            reference_id = int(reference_id)
            booking_id = int(booking_id)

            if reference_id != booking_id:
                return jsonify({"error": "OTP reference does not match the booking."}), 400

            booking = db.session.get(Booking, booking_id)
            if not booking:
                return jsonify({"error": "Booking not found."}), 404
            if booking.user_id != g.current_user.id:
                return jsonify({"error": "You cannot verify another customer's booking."}), 403

        elif booking_id is not None:
            return jsonify({"error": "A booking ID is only valid for booking confirmation OTPs."}), 400

        elif reference_id is not None:
            reference_id = int(reference_id)

        record = verify_otp(
            user=g.current_user,
            purpose=purpose,
            otp_code=code,
            reference_type=reference_type,
            reference_id=reference_id,
        )
    except (TypeError, ValueError) as exc:
        return jsonify({"error": str(exc) or "Invalid OTP reference ID."}), 400
    except LookupError as exc:
        return jsonify({"error": str(exc)}), 404
    except TimeoutError as exc:
        return jsonify({"error": str(exc)}), 410
    except PermissionError as exc:
        return jsonify({"error": str(exc)}), 403

    if booking is not None:
        booking.booking_otp_verified = True
        db.session.commit()

    return jsonify(
        {
            "verified": True,
            "purpose": purpose,
            "mobile_verified": True,
            "otp": record.to_dict(),
            "notice": "Mobile ownership verified. Document authenticity is verified separately via OCR/manual review.",
        }
    ), 200
