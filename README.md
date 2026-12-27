# VenueNest — Community Hall & Event Venue Booking Platform

*Find Your Perfect Space. Make Every Moment Special.*

Full-stack venue discovery and booking platform built with **React + TypeScript + Tailwind CSS**, **Python Flask REST API**, **SQLAlchemy / MySQL 8**, **Razorpay test-mode readiness**, and **ElevenLabs Conversational AI**.

## Core Features
- **VenueNest Brand Identity**: Deep Navy (`#14243A`), Warm Ivory (`#FAF8F3`), Champagne Gold (`#C6A46A`), Playfair Display headings & Inter body typography.
- **Public Pages**: Home (Hero + Search, Trust Indicators, 6 Featured Venues, 8 Venue Categories, How It Works), Explore Venues (filters, sorting, grid/list toggle, pagination), Venue Details (gallery, facilities, rules, map link, reviews, availability & pricing panel), About Us, Contact Us (persistent inquiry form + FAQs), and Legal policies.
- **Role-Based Dashboards**:
  - **Customer Dashboard**: Saved drafts, booking history, 6-digit SMS OTP verification, document upload, payment history + receipt download, cancellation, and verified reviews.
  - **Owner Dashboard**: Add/manage venues, accept/reject booking requests, track earnings.
  - **Admin Dashboard**: Platform metrics, booking status breakdown chart, user management, venue approvals, fraud alerts.
- **AI Booking Assistant**: Floating ElevenLabs ConvAI widget (`VITE_ELEVENLABS_AGENT_ID`) plus clearly labelled live-API text fallback. Never confirms bookings anonymously.
- **Demo Data**: `backend/seed.py` seeds 6 clearly labelled fictional Bengaluru venues (`is_demo=True`), separate from real user/owner listings.

## Quick Start (Backend)
```powershell
cd backend
copy .env.example .env
pip install -r requirements.txt
# Apply backend/migrations/001_initial_mysql_schema.sql and 002_venuenest_extensions.sql on MySQL 8 (or use SQLite locally)
python seed.py
python run.py
```

## Run Backend Tests
```powershell
python -m pytest -c backend/pytest.ini backend/tests -v
```

## Quick Start (Frontend)
Requires Node.js 18+:
```powershell
cd frontend
copy .env.example .env
npm install
npm run typecheck
npm run build
npm run dev
```

## Documentation
- [API Reference](docs/API_REFERENCE.md)
- [Environment Variables](docs/ENVIRONMENT_VARIABLES.md)
- [ElevenLabs Setup](docs/ELEVENLABS_SETUP.md)
