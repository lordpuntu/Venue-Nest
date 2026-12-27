-- Migration 003: Preserve selected facilities in booking drafts.
-- Additive change; existing booking drafts remain unchanged.

ALTER TABLE booking_drafts
    ADD COLUMN selected_facility_ids JSON NULL;
