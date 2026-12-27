from datetime import datetime, timezone
import os
from pathlib import Path
import uuid
from flask import current_app
from werkzeug.utils import secure_filename

from app.extensions import db
from app.models import Document, User

ALLOWED_DOC_TYPES = {"id_proof", "event_permit", "organization_letter", "address_proof"}


def _run_ocr(file_path: str, ext: str) -> tuple[str | None, float | None, str]:
    """Run OCR with pytesseract when available; otherwise fall back cleanly to manual review."""
    if ext == "pdf":
        return None, None, "manual_pdf_fallback"
    try:
        from PIL import Image
        import pytesseract

        image = Image.open(file_path)
        data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
        words = []
        confidences = []
        for txt, conf in zip(data.get("text", []), data.get("conf", [])):
            cleaned = (txt or "").strip()
            try:
                conf_val = float(conf)
            except (TypeError, ValueError):
                conf_val = -1.0
            if cleaned and conf_val >= 0:
                words.append(cleaned)
                confidences.append(conf_val)
        text = " ".join(words).strip() if words else None
        avg_conf = round(sum(confidences) / len(confidences), 2) if confidences else None
        return text, avg_conf, "tesseract"
    except Exception:
        return None, None, "unavailable_manual_review"


def save_and_process_document(
    user: User,
    file_storage,
    document_type: str,
    booking_id: int | None = None,
) -> Document:
    if document_type not in ALLOWED_DOC_TYPES:
        raise ValueError(f"Invalid document_type. Allowed: {', '.join(sorted(ALLOWED_DOC_TYPES))}.")

    if not file_storage or not file_storage.filename:
        raise ValueError("A document file is required.")

    original_name = secure_filename(file_storage.filename)
    if "." not in original_name:
        raise ValueError("Uploaded file must have a valid extension.")

    ext = original_name.rsplit(".", 1)[1].lower()
    allowed = current_app.config["ALLOWED_DOCUMENT_EXTENSIONS"]
    if ext not in allowed:
        raise ValueError(f"Unsupported file type '.{ext}'. Allowed: {', '.join(sorted(allowed))}.")

    upload_dir = Path(current_app.config["UPLOAD_FOLDER"])
    upload_dir.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}.{ext}"
    destination = upload_dir / stored_name
    file_storage.save(str(destination))
    file_size = os.path.getsize(destination)

    ocr_text, ocr_confidence, ocr_engine = _run_ocr(str(destination), ext)
    min_conf = current_app.config["OCR_MIN_CONFIDENCE"]

    # Uncertain OCR or unavailable engine MUST route to manual review.
    if ocr_text and ocr_confidence is not None and ocr_confidence >= min_conf:
        verification_status = "verified"
        review_notes = "OCR confidence met threshold; eligible for automated pass."
    else:
        verification_status = "manual_review"
        review_notes = "Queued for manual review due to low OCR confidence or unsupported format."

    doc = Document(
        user_id=user.id,
        booking_id=booking_id,
        document_type=document_type,
        original_filename=original_name,
        stored_filename=stored_name,
        mime_type=file_storage.mimetype or "application/octet-stream",
        file_size_bytes=file_size,
        ocr_text=ocr_text,
        ocr_confidence=ocr_confidence,
        ocr_engine=ocr_engine,
        verification_status=verification_status,
        review_notes=review_notes,
    )
    db.session.add(doc)
    db.session.commit()
    return doc


def review_document(
    document: Document,
    reviewer: User,
    decision: str,
    notes: str | None = None,
) -> Document:
    if decision not in ("verified", "rejected", "manual_review"):
        raise ValueError("Decision must be verified, rejected, or manual_review.")
    document.verification_status = decision
    document.review_notes = notes or document.review_notes
    document.reviewed_by_user_id = reviewer.id
    document.reviewed_at = datetime.now(timezone.utc)
    db.session.commit()
    return document
