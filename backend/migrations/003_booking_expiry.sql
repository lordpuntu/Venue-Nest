-- Migration 003: Automatic Booking Expiry Automation
-- Adds payment_deadline and expired_at columns + efficient expiry indexes to bookings.
-- Safe additive migration preserving all existing booking records.

ALTER TABLE bookings
    ADD COLUMN payment_deadline DATETIME(6) NULL,
    ADD COLUMN expired_at DATETIME(6) NULL,
    ADD INDEX ix_bookings_payment_deadline (payment_deadline),
    ADD INDEX ix_bookings_expired_at (expired_at),
    ADD INDEX ix_bookings_status_payment_deadline (status, payment_deadline);
