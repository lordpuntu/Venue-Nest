# REST API Reference

Base URL: `/api`

## Health
- `GET /api/health` — Returns `{ "status": "ok" }`.

## Authentication
- `POST /api/auth/register` — Register `customer` or `owner`. Body: `{ full_name, email, phone, password, role?, business_name? }`.
- `POST /api/auth/login` — Body: `{ email, password }`. Returns `{ user, access_token }`.
- `GET /api/auth/me` *(Auth)* — Returns current authenticated user.
- `POST /api/auth/logout` *(Auth)* — Instructs client to discard JWT.

## Halls
- `GET /api/halls/search` — Query params: `location`, `event_type`, `guest_count`, `budget`, `event_date`, `start_time`, `end_time`.
- `GET /api/halls/<hall_id>` — Full hall details, pricing, and normalized facilities.
- `GET /api/halls/<hall_id>/availability` — Required query params: `event_date`, `start_time`, `end_time`.
- `POST /api/halls/<hall_id>/calculate-amount` — Body: `{ event_date, start_time, end_time, facility_ids? }`. Returns exact breakdown (`base_charge`, `facility_total`, `cleaning_fee`, `tax_amount`, `deposit_amount`, `total_amount`).

## Booking Drafts & Bookings
- `POST /api/booking-drafts` — Creates a **non-confirmed** booking draft (`is_confirmed: false`).
- `GET /api/booking-drafts` *(Auth)* — Lists drafts owned by current user.
- `GET /api/booking-drafts/<draft_code>` — Fetch a specific draft by code.
- `POST /api/bookings/from-draft/<draft_code>` *(Auth required)* — Converts a draft into a pending booking inside a database transaction (`WITH FOR UPDATE` on MySQL). Anonymous requests return `401` and create a `UNAUTHORIZED_BOOKING_FINALIZATION` fraud alert.
- `GET /api/bookings` *(Auth)* — List user's bookings.
- `GET /api/bookings/<booking_id>` *(Auth)* — Get booking details.
- `POST /api/bookings/<booking_id>/confirm` *(Auth)* — Confirms booking only if OTP verified, payment verified on backend, no slot conflict, and owner approval satisfied.
- `POST /api/bookings/<booking_id>/owner-decision` *(Owner/Admin)* — Body: `{ decision: "approved"|"rejected", notes? }`.

## OTP Verification
> OTP verifies **mobile ownership only**, never document authenticity.
- `POST /api/otp/request` *(Auth)* — Body: `{ purpose: "booking_confirmation"|"document_verification", reference_type?, reference_id? }`. Enforces resend cooldown (`429`) and 5-minute expiry.
- `POST /api/otp/verify` *(Auth)* — Body: `{ purpose, code, reference_type?, reference_id?, booking_id? }`. Enforces max attempts (`403` + fraud alert) and expiry (`410`).

## Documents & OCR
- `POST /api/documents/upload` *(Auth, multipart/form-data)* — Fields: `file` (`png`, `jpg`, `jpeg`, `pdf`, `webp`), `document_type` (`id_proof`, `event_permit`, `organization_letter`, `address_proof`), `booking_id?`. Low-confidence OCR or PDF routes automatically to `manual_review`.
- `GET /api/documents` *(Auth)* — Lists user documents (or all documents for admin).
- `POST /api/documents/<document_id>/review` *(Admin/Owner)* — Body: `{ decision: "verified"|"rejected"|"manual_review", notes? }`.

## Payments
- `POST /api/payments/create-order` *(Auth)* — Body: `{ booking_id }`. Amount is always derived server-side from `booking.total_amount`.
- `POST /api/payments/verify` *(Auth)* — Body: `{ provider_order_id, provider_payment_id, signature }`. Verifies HMAC-SHA256 signature; mismatches log a `critical` fraud alert.

## Notifications
- `GET /api/notifications` *(Auth)* — Lists user notifications.
- `POST /api/notifications/<notification_id>/read` *(Auth)* — Marks notification read.

## Fraud Alerts
- `GET /api/fraud-alerts` *(Admin)* — Optional query param `status`.
- `POST /api/fraud-alerts/<alert_id>/resolve` *(Admin)* — Marks alert resolved.

## ElevenLabs Webhook Tools
All routes require header `X-ElevenLabs-Secret: <ELEVENLABS_WEBHOOK_SECRET>` (or `X-Webhook-Secret`).
- `POST /api/webhooks/elevenlabs/search_halls`
- `POST /api/webhooks/elevenlabs/check_availability`
- `POST /api/webhooks/elevenlabs/get_hall_details`
- `POST /api/webhooks/elevenlabs/calculate_booking_amount`
- `POST /api/webhooks/elevenlabs/create_booking_draft`
