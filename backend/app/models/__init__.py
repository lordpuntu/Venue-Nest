from datetime import datetime, timezone
from app.extensions import db


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(180), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(20), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="customer")  # customer, owner, admin
    mobile_verified = db.Column(db.Boolean, nullable=False, default=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    owner_profile = db.relationship("HallOwner", back_populates="user", uselist=False, cascade="all, delete-orphan")
    bookings = db.relationship("Booking", back_populates="user", lazy="dynamic")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "full_name": self.full_name,
            "email": self.email,
            "phone": self.phone,
            "role": self.role,
            "mobile_verified": self.mobile_verified,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class HallOwner(db.Model):
    __tablename__ = "hall_owners"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    business_name = db.Column(db.String(160), nullable=False)
    verification_status = db.Column(db.String(30), nullable=False, default="pending")  # pending, verified, suspended
    auto_approve_bookings = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    user = db.relationship("User", back_populates="owner_profile")
    halls = db.relationship("Hall", back_populates="owner", lazy="dynamic")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "business_name": self.business_name,
            "verification_status": self.verification_status,
            "auto_approve_bookings": self.auto_approve_bookings,
        }


class Hall(db.Model):
    __tablename__ = "halls"

    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(db.Integer, db.ForeignKey("hall_owners.id", ondelete="RESTRICT"), nullable=False, index=True)
    name = db.Column(db.String(160), nullable=False, index=True)
    slug = db.Column(db.String(180), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=False)
    city = db.Column(db.String(80), nullable=False, index=True)
    locality = db.Column(db.String(120), nullable=False, index=True)
    address = db.Column(db.String(255), nullable=False)
    event_types = db.Column(db.JSON, nullable=False)  # e.g. ["wedding", "reception", "conference"]
    capacity = db.Column(db.Integer, nullable=False, index=True)
    hourly_rate = db.Column(db.Numeric(10, 2), nullable=False)
    full_day_rate = db.Column(db.Numeric(10, 2), nullable=False)
    security_deposit = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    cleaning_fee = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    tax_rate_percent = db.Column(db.Numeric(5, 2), nullable=False, default=18)
    requires_owner_approval = db.Column(db.Boolean, nullable=False, default=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    is_demo = db.Column(db.Boolean, nullable=False, default=False, index=True)
    operating_hours = db.Column(db.String(120), nullable=False, default="07:00 - 23:00")
    rules_policies = db.Column(db.Text, nullable=True)
    image_url = db.Column(db.String(500), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    owner = db.relationship("HallOwner", back_populates="halls")
    facilities = db.relationship("HallFacility", back_populates="hall", cascade="all, delete-orphan")
    bookings = db.relationship("Booking", back_populates="hall", lazy="dynamic")
    reviews = db.relationship("Review", back_populates="hall", lazy="dynamic")

    def to_dict(self, include_details: bool = False) -> dict:
        approved_reviews = [r for r in self.reviews.all() if r.moderation_status == "approved"]
        avg_rating = (
            round(sum(r.rating for r in approved_reviews) / len(approved_reviews), 1)
            if approved_reviews
            else None
        )
        data = {
            "id": self.id,
            "owner_id": self.owner_id,
            "name": self.name,
            "slug": self.slug,
            "city": self.city,
            "locality": self.locality,
            "address": self.address,
            "event_types": self.event_types or [],
            "capacity": self.capacity,
            "hourly_rate": float(self.hourly_rate),
            "full_day_rate": float(self.full_day_rate),
            "security_deposit": float(self.security_deposit),
            "cleaning_fee": float(self.cleaning_fee),
            "tax_rate_percent": float(self.tax_rate_percent),
            "requires_owner_approval": self.requires_owner_approval,
            "is_active": self.is_active,
            "is_demo": self.is_demo,
            "operating_hours": self.operating_hours,
            "average_rating": avg_rating,
            "review_count": len(approved_reviews),
            "image_url": self.image_url,
            "facilities": [f.to_dict() for f in self.facilities if f.is_available],
        }
        if include_details:
            data["description"] = self.description
            data["rules_policies"] = self.rules_policies
            data["owner_business_name"] = self.owner.business_name if self.owner else None
        return data


class HallFacility(db.Model):
    __tablename__ = "hall_facilities"

    id = db.Column(db.Integer, primary_key=True)
    hall_id = db.Column(db.Integer, db.ForeignKey("halls.id", ondelete="CASCADE"), nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(60), nullable=False, default="general")
    extra_charge = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    is_available = db.Column(db.Boolean, nullable=False, default=True)

    hall = db.relationship("Hall", back_populates="facilities")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "category": self.category,
            "extra_charge": float(self.extra_charge),
            "is_available": self.is_available,
        }


class VoiceSession(db.Model):
    __tablename__ = "voice_sessions"

    id = db.Column(db.Integer, primary_key=True)
    external_session_id = db.Column(db.String(120), unique=True, nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    is_anonymous = db.Column(db.Boolean, nullable=False, default=True)
    origin = db.Column(db.String(255), nullable=True)
    channel = db.Column(db.String(30), nullable=False, default="elevenlabs_voice")  # elevenlabs_voice, text_fallback
    collected_context = db.Column(db.JSON, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    last_activity_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "external_session_id": self.external_session_id,
            "user_id": self.user_id,
            "is_anonymous": self.is_anonymous,
            "channel": self.channel,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class BookingDraft(db.Model):
    __tablename__ = "booking_drafts"

    id = db.Column(db.Integer, primary_key=True)
    draft_code = db.Column(db.String(32), unique=True, nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    voice_session_id = db.Column(db.Integer, db.ForeignKey("voice_sessions.id", ondelete="SET NULL"), nullable=True, index=True)
    hall_id = db.Column(db.Integer, db.ForeignKey("halls.id", ondelete="RESTRICT"), nullable=False, index=True)
    event_type = db.Column(db.String(80), nullable=False)
    location_query = db.Column(db.String(120), nullable=True)
    event_date = db.Column(db.Date, nullable=False, index=True)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    guest_count = db.Column(db.Integer, nullable=False)
    budget = db.Column(db.Numeric(10, 2), nullable=True)
    selected_facility_ids = db.Column(db.JSON, nullable=True)
    quoted_subtotal = db.Column(db.Numeric(10, 2), nullable=False)
    quoted_tax = db.Column(db.Numeric(10, 2), nullable=False)
    quoted_deposit = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    quoted_total = db.Column(db.Numeric(10, 2), nullable=False)
    contact_name = db.Column(db.String(120), nullable=True)
    contact_phone = db.Column(db.String(20), nullable=True)
    notes = db.Column(db.Text, nullable=True)
    source = db.Column(db.String(30), nullable=False, default="web")  # web, elevenlabs_voice
    status = db.Column(db.String(30), nullable=False, default="draft")  # draft, converted, expired, cancelled
    expires_at = db.Column(db.DateTime(timezone=True), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    hall = db.relationship("Hall")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "draft_code": self.draft_code,
            "user_id": self.user_id,
            "hall_id": self.hall_id,
            "hall_name": self.hall.name if self.hall else None,
            "event_type": self.event_type,
            "location_query": self.location_query,
            "event_date": self.event_date.isoformat(),
            "start_time": self.start_time.strftime("%H:%M"),
            "end_time": self.end_time.strftime("%H:%M"),
            "guest_count": self.guest_count,
            "budget": float(self.budget) if self.budget is not None else None,
            "quoted_subtotal": float(self.quoted_subtotal),
            "quoted_tax": float(self.quoted_tax),
            "quoted_deposit": float(self.quoted_deposit),
            "quoted_total": float(self.quoted_total),
            "contact_name": self.contact_name,
            "contact_phone": self.contact_phone,
            "notes": self.notes,
            "source": self.source,
            "status": self.status,
            "is_confirmed": False,
            "confirmation_notice": "This is a booking draft only and is NOT a confirmed booking.",
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Booking(db.Model):
    __tablename__ = "bookings"

    id = db.Column(db.Integer, primary_key=True)
    booking_code = db.Column(db.String(32), unique=True, nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    hall_id = db.Column(db.Integer, db.ForeignKey("halls.id", ondelete="RESTRICT"), nullable=False, index=True)
    draft_id = db.Column(db.Integer, db.ForeignKey("booking_drafts.id", ondelete="SET NULL"), unique=True, nullable=True)
    event_type = db.Column(db.String(80), nullable=False)
    event_date = db.Column(db.Date, nullable=False, index=True)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    guest_count = db.Column(db.Integer, nullable=False)
    subtotal_amount = db.Column(db.Numeric(10, 2), nullable=False)
    tax_amount = db.Column(db.Numeric(10, 2), nullable=False)
    deposit_amount = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    total_amount = db.Column(db.Numeric(10, 2), nullable=False)
    booking_otp_verified = db.Column(db.Boolean, nullable=False, default=False)
    document_otp_verified = db.Column(db.Boolean, nullable=False, default=False)
    payment_verified = db.Column(db.Boolean, nullable=False, default=False)
    owner_approval_status = db.Column(db.String(30), nullable=False, default="pending")  # not_required, pending, approved, rejected
    owner_decision_notes = db.Column(db.Text, nullable=True)
    status = db.Column(
        db.String(30),
        nullable=False,
        default="pending_verification",
        index=True,
    )  # pending_verification, pending_owner_approval, confirmed, rejected, cancelled, expired
    payment_deadline = db.Column(db.DateTime(timezone=True), nullable=True, index=True)
    expired_at = db.Column(db.DateTime(timezone=True), nullable=True, index=True)
    confirmed_at = db.Column(db.DateTime(timezone=True), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    user = db.relationship("User", back_populates="bookings")
    hall = db.relationship("Hall", back_populates="bookings")
    documents = db.relationship("Document", back_populates="booking", lazy="dynamic")
    payments = db.relationship("Payment", back_populates="booking", lazy="dynamic")

    __table_args__ = (
        db.Index("ix_bookings_hall_date_status", "hall_id", "event_date", "status"),
        db.Index("ix_bookings_status_payment_deadline", "status", "payment_deadline"),
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "booking_code": self.booking_code,
            "user_id": self.user_id,
            "customer_name": self.user.full_name if self.user else None,
            "customer_email": self.user.email if self.user else None,
            "customer_phone": self.user.phone if self.user else None,
            "hall_id": self.hall_id,
            "hall_name": self.hall.name if self.hall else None,
            "hall_location": f"{self.hall.locality}, {self.hall.city}" if self.hall else None,
            "hall_image_url": self.hall.image_url if self.hall else None,
            "draft_id": self.draft_id,
            "event_type": self.event_type,
            "event_date": self.event_date.isoformat(),
            "start_time": self.start_time.strftime("%H:%M"),
            "end_time": self.end_time.strftime("%H:%M"),
            "guest_count": self.guest_count,
            "subtotal_amount": float(self.subtotal_amount),
            "tax_amount": float(self.tax_amount),
            "deposit_amount": float(self.deposit_amount),
            "total_amount": float(self.total_amount),
            "booking_otp_verified": self.booking_otp_verified,
            "document_otp_verified": self.document_otp_verified,
            "payment_verified": self.payment_verified,
            "owner_approval_status": self.owner_approval_status,
            "owner_decision_notes": self.owner_decision_notes,
            "status": self.status,
            "payment_deadline": self.payment_deadline.isoformat() if self.payment_deadline else None,
            "expired_at": self.expired_at.isoformat() if self.expired_at else None,
            "confirmed_at": self.confirmed_at.isoformat() if self.confirmed_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class OtpRecord(db.Model):
    __tablename__ = "otp_records"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    phone = db.Column(db.String(20), nullable=False, index=True)
    purpose = db.Column(db.String(40), nullable=False, index=True)  # booking_confirmation, document_verification
    reference_type = db.Column(db.String(40), nullable=True)  # booking, draft, document
    reference_id = db.Column(db.Integer, nullable=True)
    otp_hash = db.Column(db.String(128), nullable=False)
    salt = db.Column(db.String(64), nullable=False)
    attempts = db.Column(db.Integer, nullable=False, default=0)
    max_attempts = db.Column(db.Integer, nullable=False, default=5)
    resend_available_at = db.Column(db.DateTime(timezone=True), nullable=False)
    expires_at = db.Column(db.DateTime(timezone=True), nullable=False)
    verified_at = db.Column(db.DateTime(timezone=True), nullable=True)
    consumed_at = db.Column(db.DateTime(timezone=True), nullable=True)
    is_invalidated = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "purpose": self.purpose,
            "phone": self.phone,
            "attempts": self.attempts,
            "max_attempts": self.max_attempts,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "resend_available_at": self.resend_available_at.isoformat() if self.resend_available_at else None,
            "verified_at": self.verified_at.isoformat() if self.verified_at else None,
        }


class Document(db.Model):
    __tablename__ = "documents"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    booking_id = db.Column(db.Integer, db.ForeignKey("bookings.id", ondelete="SET NULL"), nullable=True, index=True)
    document_type = db.Column(db.String(60), nullable=False)  # id_proof, event_permit, organization_letter
    original_filename = db.Column(db.String(255), nullable=False)
    stored_filename = db.Column(db.String(255), unique=True, nullable=False)
    mime_type = db.Column(db.String(100), nullable=False)
    file_size_bytes = db.Column(db.Integer, nullable=False)
    ocr_text = db.Column(db.Text, nullable=True)
    ocr_confidence = db.Column(db.Float, nullable=True)
    ocr_engine = db.Column(db.String(50), nullable=True)
    verification_status = db.Column(db.String(30), nullable=False, default="manual_review")  # verified, manual_review, rejected
    review_notes = db.Column(db.Text, nullable=True)
    reviewed_by_user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reviewed_at = db.Column(db.DateTime(timezone=True), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    booking = db.relationship("Booking", back_populates="documents")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "booking_id": self.booking_id,
            "document_type": self.document_type,
            "original_filename": self.original_filename,
            "mime_type": self.mime_type,
            "file_size_bytes": self.file_size_bytes,
            "ocr_confidence": self.ocr_confidence,
            "ocr_engine": self.ocr_engine,
            "verification_status": self.verification_status,
            "review_notes": self.review_notes,
            "reviewed_at": self.reviewed_at.isoformat() if self.reviewed_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Payment(db.Model):
    __tablename__ = "payments"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    booking_id = db.Column(db.Integer, db.ForeignKey("bookings.id", ondelete="RESTRICT"), nullable=False, index=True)
    provider = db.Column(db.String(40), nullable=False, default="hmac_gateway")
    provider_order_id = db.Column(db.String(120), unique=True, nullable=False, index=True)
    provider_payment_id = db.Column(db.String(120), unique=True, nullable=True)
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    currency = db.Column(db.String(10), nullable=False, default="INR")
    status = db.Column(db.String(30), nullable=False, default="created")  # created, verified, failed, refunded
    signature_verified = db.Column(db.Boolean, nullable=False, default=False)
    verified_at = db.Column(db.DateTime(timezone=True), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    booking = db.relationship("Booking", back_populates="payments")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "booking_id": self.booking_id,
            "provider": self.provider,
            "provider_order_id": self.provider_order_id,
            "provider_payment_id": self.provider_payment_id,
            "amount": float(self.amount),
            "currency": self.currency,
            "status": self.status,
            "signature_verified": self.signature_verified,
            "verified_at": self.verified_at.isoformat() if self.verified_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Notification(db.Model):
    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    channel = db.Column(db.String(20), nullable=False, default="in_app")  # in_app, sms, email
    title = db.Column(db.String(160), nullable=False)
    message = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(40), nullable=False, default="booking")
    is_read = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "channel": self.channel,
            "title": self.title,
            "message": self.message,
            "category": self.category,
            "is_read": self.is_read,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class FraudAlert(db.Model):
    __tablename__ = "fraud_alerts"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    booking_id = db.Column(db.Integer, db.ForeignKey("bookings.id", ondelete="SET NULL"), nullable=True)
    voice_session_id = db.Column(db.Integer, db.ForeignKey("voice_sessions.id", ondelete="SET NULL"), nullable=True)
    rule_code = db.Column(db.String(60), nullable=False, index=True)
    severity = db.Column(db.String(20), nullable=False, default="medium")  # low, medium, high, critical
    description = db.Column(db.Text, nullable=False)
    metadata_json = db.Column(db.JSON, nullable=True)
    status = db.Column(db.String(20), nullable=False, default="open")  # open, reviewing, resolved
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    resolved_at = db.Column(db.DateTime(timezone=True), nullable=True)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "booking_id": self.booking_id,
            "voice_session_id": self.voice_session_id,
            "rule_code": self.rule_code,
            "severity": self.severity,
            "description": self.description,
            "metadata": self.metadata_json or {},
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
        }


class Review(db.Model):
    __tablename__ = "reviews"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    hall_id = db.Column(db.Integer, db.ForeignKey("halls.id", ondelete="CASCADE"), nullable=False, index=True)
    booking_id = db.Column(db.Integer, db.ForeignKey("bookings.id", ondelete="CASCADE"), unique=True, nullable=False)
    rating = db.Column(db.Integer, nullable=False)  # 1-5
    comment = db.Column(db.Text, nullable=False)
    moderation_status = db.Column(db.String(20), nullable=False, default="approved")  # pending, approved, rejected
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    user = db.relationship("User")
    hall = db.relationship("Hall", back_populates="reviews")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "hall_id": self.hall_id,
            "booking_id": self.booking_id,
            "author_name": self.user.full_name if self.user else "Verified Customer",
            "rating": self.rating,
            "comment": self.comment,
            "moderation_status": self.moderation_status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class ContactMessage(db.Model):
    __tablename__ = "contact_messages"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(180), nullable=False)
    phone = db.Column(db.String(30), nullable=True)
    subject = db.Column(db.String(160), nullable=False)
    message = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="new")
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "phone": self.phone,
            "subject": self.subject,
            "message": self.message,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
