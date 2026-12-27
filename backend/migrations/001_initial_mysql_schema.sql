-- Migration 001: Initial normalized MySQL 8.0 schema for Community Hall Booking Services
-- Apply on a fresh database or via migration planning; never run blindly against existing prod tables.

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(180) NOT NULL UNIQUE,
    phone VARCHAR(20) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'customer',
    mobile_verified TINYINT(1) NOT NULL DEFAULT 0,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    created_at DATETIME(6) NOT NULL,
    updated_at DATETIME(6) NOT NULL,
    INDEX ix_users_email (email),
    INDEX ix_users_phone (phone)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS hall_owners (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    business_name VARCHAR(160) NOT NULL,
    verification_status VARCHAR(30) NOT NULL DEFAULT 'pending',
    auto_approve_bookings TINYINT(1) NOT NULL DEFAULT 0,
    created_at DATETIME(6) NOT NULL,
    CONSTRAINT fk_hall_owners_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS halls (
    id INT AUTO_INCREMENT PRIMARY KEY,
    owner_id INT NOT NULL,
    name VARCHAR(160) NOT NULL,
    slug VARCHAR(180) NOT NULL UNIQUE,
    description TEXT NOT NULL,
    city VARCHAR(80) NOT NULL,
    locality VARCHAR(120) NOT NULL,
    address VARCHAR(255) NOT NULL,
    event_types JSON NOT NULL,
    capacity INT NOT NULL,
    hourly_rate DECIMAL(10, 2) NOT NULL,
    full_day_rate DECIMAL(10, 2) NOT NULL,
    security_deposit DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    cleaning_fee DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    tax_rate_percent DECIMAL(5, 2) NOT NULL DEFAULT 18.00,
    requires_owner_approval TINYINT(1) NOT NULL DEFAULT 1,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    image_url VARCHAR(500) NULL,
    created_at DATETIME(6) NOT NULL,
    updated_at DATETIME(6) NOT NULL,
    INDEX ix_halls_owner (owner_id),
    INDEX ix_halls_city_active (city, is_active),
    INDEX ix_halls_capacity (capacity),
    CONSTRAINT fk_halls_owner FOREIGN KEY (owner_id) REFERENCES hall_owners(id) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS hall_facilities (
    id INT AUTO_INCREMENT PRIMARY KEY,
    hall_id INT NOT NULL,
    name VARCHAR(100) NOT NULL,
    category VARCHAR(60) NOT NULL DEFAULT 'general',
    extra_charge DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    is_available TINYINT(1) NOT NULL DEFAULT 1,
    INDEX ix_hall_facilities_hall (hall_id),
    CONSTRAINT fk_hall_facilities_hall FOREIGN KEY (hall_id) REFERENCES halls(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS voice_sessions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    external_session_id VARCHAR(120) NOT NULL UNIQUE,
    user_id INT NULL,
    is_anonymous TINYINT(1) NOT NULL DEFAULT 1,
    origin VARCHAR(255) NULL,
    channel VARCHAR(30) NOT NULL DEFAULT 'elevenlabs_voice',
    collected_context JSON NULL,
    created_at DATETIME(6) NOT NULL,
    last_activity_at DATETIME(6) NOT NULL,
    INDEX ix_voice_sessions_user (user_id),
    CONSTRAINT fk_voice_sessions_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS booking_drafts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    draft_code VARCHAR(32) NOT NULL UNIQUE,
    user_id INT NULL,
    voice_session_id INT NULL,
    hall_id INT NOT NULL,
    event_type VARCHAR(80) NOT NULL,
    location_query VARCHAR(120) NULL,
    event_date DATE NOT NULL,
    start_time TIME NOT NULL,
    end_time TIME NOT NULL,
    guest_count INT NOT NULL,
    budget DECIMAL(10, 2) NULL,
    quoted_subtotal DECIMAL(10, 2) NOT NULL,
    quoted_tax DECIMAL(10, 2) NOT NULL,
    quoted_deposit DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    quoted_total DECIMAL(10, 2) NOT NULL,
    contact_name VARCHAR(120) NULL,
    contact_phone VARCHAR(20) NULL,
    notes TEXT NULL,
    source VARCHAR(30) NOT NULL DEFAULT 'web',
    status VARCHAR(30) NOT NULL DEFAULT 'draft',
    expires_at DATETIME(6) NOT NULL,
    created_at DATETIME(6) NOT NULL,
    INDEX ix_booking_drafts_hall_date (hall_id, event_date),
    CONSTRAINT fk_booking_drafts_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
    CONSTRAINT fk_booking_drafts_voice_session FOREIGN KEY (voice_session_id) REFERENCES voice_sessions(id) ON DELETE SET NULL,
    CONSTRAINT fk_booking_drafts_hall FOREIGN KEY (hall_id) REFERENCES halls(id) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS bookings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    booking_code VARCHAR(32) NOT NULL UNIQUE,
    user_id INT NOT NULL,
    hall_id INT NOT NULL,
    draft_id INT NULL UNIQUE,
    event_type VARCHAR(80) NOT NULL,
    event_date DATE NOT NULL,
    start_time TIME NOT NULL,
    end_time TIME NOT NULL,
    guest_count INT NOT NULL,
    subtotal_amount DECIMAL(10, 2) NOT NULL,
    tax_amount DECIMAL(10, 2) NOT NULL,
    deposit_amount DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    total_amount DECIMAL(10, 2) NOT NULL,
    booking_otp_verified TINYINT(1) NOT NULL DEFAULT 0,
    document_otp_verified TINYINT(1) NOT NULL DEFAULT 0,
    payment_verified TINYINT(1) NOT NULL DEFAULT 0,
    owner_approval_status VARCHAR(30) NOT NULL DEFAULT 'pending',
    owner_decision_notes TEXT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'pending_verification',
    confirmed_at DATETIME(6) NULL,
    created_at DATETIME(6) NOT NULL,
    updated_at DATETIME(6) NOT NULL,
    INDEX ix_bookings_hall_date_status (hall_id, event_date, status),
    INDEX ix_bookings_user (user_id),
    CONSTRAINT fk_bookings_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE RESTRICT,
    CONSTRAINT fk_bookings_hall FOREIGN KEY (hall_id) REFERENCES halls(id) ON DELETE RESTRICT,
    CONSTRAINT fk_bookings_draft FOREIGN KEY (draft_id) REFERENCES booking_drafts(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS otp_records (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    phone VARCHAR(20) NOT NULL,
    purpose VARCHAR(40) NOT NULL,
    reference_type VARCHAR(40) NULL,
    reference_id INT NULL,
    otp_hash VARCHAR(128) NOT NULL,
    salt VARCHAR(64) NOT NULL,
    attempts INT NOT NULL DEFAULT 0,
    max_attempts INT NOT NULL DEFAULT 5,
    resend_available_at DATETIME(6) NOT NULL,
    expires_at DATETIME(6) NOT NULL,
    verified_at DATETIME(6) NULL,
    consumed_at DATETIME(6) NULL,
    is_invalidated TINYINT(1) NOT NULL DEFAULT 0,
    created_at DATETIME(6) NOT NULL,
    INDEX ix_otp_user_purpose (user_id, purpose),
    CONSTRAINT fk_otp_records_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS documents (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    booking_id INT NULL,
    document_type VARCHAR(60) NOT NULL,
    original_filename VARCHAR(255) NOT NULL,
    stored_filename VARCHAR(255) NOT NULL UNIQUE,
    mime_type VARCHAR(100) NOT NULL,
    file_size_bytes INT NOT NULL,
    ocr_text TEXT NULL,
    ocr_confidence FLOAT NULL,
    ocr_engine VARCHAR(50) NULL,
    verification_status VARCHAR(30) NOT NULL DEFAULT 'manual_review',
    review_notes TEXT NULL,
    reviewed_by_user_id INT NULL,
    reviewed_at DATETIME(6) NULL,
    created_at DATETIME(6) NOT NULL,
    INDEX ix_documents_user (user_id),
    INDEX ix_documents_booking (booking_id),
    CONSTRAINT fk_documents_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_documents_booking FOREIGN KEY (booking_id) REFERENCES bookings(id) ON DELETE SET NULL,
    CONSTRAINT fk_documents_reviewer FOREIGN KEY (reviewed_by_user_id) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS payments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    booking_id INT NOT NULL,
    provider VARCHAR(40) NOT NULL DEFAULT 'hmac_gateway',
    provider_order_id VARCHAR(120) NOT NULL UNIQUE,
    provider_payment_id VARCHAR(120) NULL UNIQUE,
    amount DECIMAL(10, 2) NOT NULL,
    currency VARCHAR(10) NOT NULL DEFAULT 'INR',
    status VARCHAR(30) NOT NULL DEFAULT 'created',
    signature_verified TINYINT(1) NOT NULL DEFAULT 0,
    verified_at DATETIME(6) NULL,
    created_at DATETIME(6) NOT NULL,
    INDEX ix_payments_booking (booking_id),
    CONSTRAINT fk_payments_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE RESTRICT,
    CONSTRAINT fk_payments_booking FOREIGN KEY (booking_id) REFERENCES bookings(id) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS notifications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    channel VARCHAR(20) NOT NULL DEFAULT 'in_app',
    title VARCHAR(160) NOT NULL,
    message TEXT NOT NULL,
    category VARCHAR(40) NOT NULL DEFAULT 'booking',
    is_read TINYINT(1) NOT NULL DEFAULT 0,
    created_at DATETIME(6) NOT NULL,
    INDEX ix_notifications_user (user_id),
    CONSTRAINT fk_notifications_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS fraud_alerts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NULL,
    booking_id INT NULL,
    voice_session_id INT NULL,
    rule_code VARCHAR(60) NOT NULL,
    severity VARCHAR(20) NOT NULL DEFAULT 'medium',
    description TEXT NOT NULL,
    metadata_json JSON NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'open',
    created_at DATETIME(6) NOT NULL,
    resolved_at DATETIME(6) NULL,
    INDEX ix_fraud_alerts_rule_status (rule_code, status),
    CONSTRAINT fk_fraud_alerts_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
    CONSTRAINT fk_fraud_alerts_booking FOREIGN KEY (booking_id) REFERENCES bookings(id) ON DELETE SET NULL,
    CONSTRAINT fk_fraud_alerts_voice_session FOREIGN KEY (voice_session_id) REFERENCES voice_sessions(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
