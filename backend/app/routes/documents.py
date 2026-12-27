from flask import Blueprint, g, jsonify, request

from app.extensions import db
from app.models import Booking, Document
from app.services.auth_service import require_auth, require_role
from app.services.document_service import review_document, save_and_process_document

documents_bp = Blueprint("documents", __name__, url_prefix="/api/documents")


@documents_bp.post("/upload")
@require_auth
def upload_document():
    if "file" not in request.files:
        return jsonify({"error": "Multipart file field 'file' is required."}), 400

    file_storage = request.files["file"]
    document_type = (request.form.get("document_type") or "").strip()
    booking_id_raw = request.form.get("booking_id")
    booking_id = None
    if booking_id_raw:
        try:
            booking_id = int(booking_id_raw)
        except ValueError:
            return jsonify({"error": "booking_id must be an integer."}), 400
        booking = db.session.get(Booking, booking_id)
        if not booking or booking.user_id != g.current_user.id:
            return jsonify({"error": "Referenced booking not found for this user."}), 404

    try:
        doc = save_and_process_document(
            user=g.current_user,
            file_storage=file_storage,
            document_type=document_type,
            booking_id=booking_id,
        )
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    return jsonify({"document": doc.to_dict()}), 201


@documents_bp.get("")
@require_auth
def list_documents():
    if g.current_user.role == "admin":
        docs = Document.query.order_by(Document.created_at.desc()).all()
    else:
        docs = (
            Document.query.filter_by(user_id=g.current_user.id)
            .order_by(Document.created_at.desc())
            .all()
        )
    return jsonify({"documents": [d.to_dict() for d in docs]}), 200


@documents_bp.post("/<int:document_id>/review")
@require_role("admin", "owner")
def review_document_route(document_id: int):
    doc = db.session.get(Document, document_id)
    if not doc:
        return jsonify({"error": "Document not found."}), 404

    data = request.get_json(silent=True) or {}
    decision = (data.get("decision") or "").strip().lower()
    notes = (data.get("notes") or "").strip() or None
    try:
        updated = review_document(doc, g.current_user, decision, notes=notes)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    return jsonify({"document": updated.to_dict()}), 200
