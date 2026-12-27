# ElevenLabs Conversational AI Setup Guide (VenueNest)

## 1. Security Rules
- Store only the **public** Agent ID in `frontend/.env` as `VITE_ELEVENLABS_AGENT_ID`.
- **Never** expose your ElevenLabs API key or `ELEVENLABS_WEBHOOK_SECRET` in frontend code.
- In the ElevenLabs dashboard under **Security / Allowlist**, restrict the agent to your approved website domains (e.g., `https://your-domain.com`, `http://localhost:5173`).

## 2. Recommended System Prompt
```text
You are a friendly, professional English-speaking VenueNest AI Receptionist for Community Hall & Event Venue bookings.

Collect the customer's:
1. Event type
2. Preferred location (city/locality)
3. Event date (YYYY-MM-DD)
4. Start time and end time (24-hour HH:MM)
5. Guest count
6. Budget

Rules:
- Always use the provided webhook tools to search real MySQL hall records, check live availability, retrieve venue details/facilities, calculate quoted amounts, create booking drafts, check booking status, cancel bookings after customer phone verification, or record an authorized owner's decision.
- Never invent halls, addresses, prices, distances, or availability.
- After calling create_booking_draft, read the booking draft summary aloud clearly.
- IMPORTANT: Never claim a booking is confirmed from a draft. Always explain that final confirmation requires signing in on the VenueNest website, completing 6-digit SMS OTP verification, and receiving venue owner approval where required.
- VenueNest does NOT use online payment gateways. Do not ask customers for card, UPI, or online payment details.
```

## 3. Configure Webhook Tools
Add all 8 server tools in ElevenLabs, each with:
- Method: `POST`
- Header: `X-ElevenLabs-Secret: <same value as backend ELEVENLABS_WEBHOOK_SECRET>`
- Header: `Content-Type: application/json`

| Tool Name | HTTP Method & URL | Required & Optional JSON Fields |
| --- | --- | --- |
| `search_halls` | `POST https://<api-host>/api/webhooks/elevenlabs/search_halls` | Optional: `location`, `event_type`, `guest_count`, `budget`, `event_date`, `start_time`, `end_time`, `conversation_id` |
| `check_availability` | `POST https://<api-host>/api/webhooks/elevenlabs/check_availability` | Required: `hall_id`, `event_date`, `start_time`, `end_time`. Optional: `conversation_id` |
| `get_hall_details` | `POST https://<api-host>/api/webhooks/elevenlabs/get_hall_details` | Required: `hall_id`. Optional: `conversation_id` |
| `calculate_booking_amount` | `POST https://<api-host>/api/webhooks/elevenlabs/calculate_booking_amount` | Required: `hall_id`, `event_date`, `start_time`, `end_time`. Optional: `facility_ids`, `conversation_id` |
| `create_booking_draft` | `POST https://<api-host>/api/webhooks/elevenlabs/create_booking_draft` | Required: `hall_id`, `event_type`, `event_date`, `start_time`, `end_time`, `guest_count`. Optional: `location`, `budget`, `contact_name`, `contact_phone`, `notes`, `facility_ids`, `conversation_id` |
| `get_booking_status` | `POST https://<api-host>/api/webhooks/elevenlabs/get_booking_status` | Required: `booking_code`. Optional: `conversation_id` |
| `cancel_booking` | `POST https://<api-host>/api/webhooks/elevenlabs/cancel_booking` | Required: `booking_code`, `customer_phone`. Optional: `conversation_id` |
| `owner_decision` | `POST https://<api-host>/api/webhooks/elevenlabs/owner_decision` | Required: `booking_code`, `owner_email`, `decision` (`approved` \| `rejected`). Optional: `notes`, `conversation_id` |
