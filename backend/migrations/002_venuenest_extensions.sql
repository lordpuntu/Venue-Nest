-- Migration 002: VenueNest additive schema extensions
-- Adds demo venue metadata, reviews, and contact inquiries without altering existing data.

ALTER TABLE halls
    ADD COLUMN is_demo TINYINT(1) NOT NULL DEFAULT 0,
    ADD COLUMN operating_hours VARCHAR(120) NOT NULL DEFAULT '07:00 - 23:00',
    ADD COLUMN rules_policies TEXT NULL;

CREATE TABLE IF NOT EXISTS reviews (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    hall_id INT NOT NULL,
    booking_id INT NOT NULL UNIQUE,
    rating INT NOT NULL,
    comment TEXT NOT NULL,
    moderation_status VARCHAR(20) NOT NULL DEFAULT 'approved',
    created_at DATETIME(6) NOT NULL,
    INDEX ix_reviews_hall (hall_id),
    CONSTRAINT fk_reviews_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_reviews_hall FOREIGN KEY (hall_id) REFERENCES halls(id) ON DELETE CASCADE,
    CONSTRAINT fk_reviews_booking FOREIGN KEY (booking_id) REFERENCES bookings(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS contact_messages (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    email VARCHAR(180) NOT NULL,
    phone VARCHAR(30) NULL,
    subject VARCHAR(160) NOT NULL,
    message TEXT NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'new',
    created_at DATETIME(6) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
