"""Development & Demonstration seed script for VenueNest.
Creates clearly labelled fictional demonstration venue listings in Bengaluru (is_demo=True).
Never imported by API routes and strictly separate from production customer/owner data.
"""
from decimal import Decimal
from app import create_app
from app.extensions import db
from app.models import Hall, HallFacility, HallOwner, User
from app.services.auth_service import hash_password


def seed():
    app = create_app()
    with app.app_context():
        db.create_all()

        owner_user = User.query.filter_by(email="demo-owner@venuenest.example").first()
        if not owner_user:
            owner_user = User(
                full_name="Demo Venue Partner",
                email="demo-owner@venuenest.example",
                phone="+919800000101",
                password_hash=hash_password("DemoOwner123!"),
                role="owner",
                mobile_verified=True,
            )
            db.session.add(owner_user)
            db.session.flush()

        owner = HallOwner.query.filter_by(user_id=owner_user.id).first()
        if not owner:
            owner = HallOwner(
                user_id=owner_user.id,
                business_name="VenueNest Demo Venues (Fictional)",
                verification_status="verified",
                auto_approve_bookings=False,
            )
            db.session.add(owner)
            db.session.flush()

        admin_user = User.query.filter_by(email="admin@venuenest.example").first()
        if not admin_user:
            admin_user = User(
                full_name="VenueNest Admin",
                email="admin@venuenest.example",
                phone="+919800000102",
                password_hash=hash_password("AdminPass123!"),
                role="admin",
                mobile_verified=True,
            )
            db.session.add(admin_user)

        demo_halls = [
            {
                "name": "Royal Celebration Palace",
                "slug": "royal-celebration-palace",
                "description": "Fictional demonstration listing: Grand air-conditioned wedding palace with chandelier ballroom, stage rigging, bridal suites, and dedicated dining wing.",
                "city": "Bengaluru",
                "locality": "Whitefield",
                "address": "14 Main Avenue, Whitefield, Bengaluru 560066 (Demo Address)",
                "event_types": ["wedding", "reception", "banquet", "function"],
                "capacity": 800,
                "hourly_rate": Decimal("9000.00"),
                "full_day_rate": Decimal("65000.00"),
                "security_deposit": Decimal("15000.00"),
                "cleaning_fee": Decimal("3500.00"),
                "tax_rate_percent": Decimal("18.00"),
                "requires_owner_approval": True,
                "is_demo": True,
                "operating_hours": "07:00 - 23:00",
                "rules_policies": "Sample policy: Sound system curfew at 22:00. External decorators require prior venue approval.",
                "image_url": "https://images.unsplash.com/photo-1519167758481-83f550bb49b3?auto=format&fit=crop&w=1400&q=80",
                "facilities": [
                    ("Air Conditioning", "comfort", Decimal("0.00")),
                    ("Parking", "parking", Decimal("2500.00")),
                    ("Catering", "catering", Decimal("0.00")),
                    ("Stage", "audio_visual", Decimal("5000.00")),
                ],
            },
            {
                "name": "Grand Orchid Convention Hall",
                "slug": "grand-orchid-convention-hall",
                "description": "Fictional demonstration listing: Modern convention hall suited for corporate conferences, receptions, and large community gatherings with spacious dining area.",
                "city": "Bengaluru",
                "locality": "Electronic City",
                "address": "88 Phase 1 Link Road, Electronic City, Bengaluru 560100 (Demo Address)",
                "event_types": ["conference", "corporate", "reception", "auditorium"],
                "capacity": 500,
                "hourly_rate": Decimal("6500.00"),
                "full_day_rate": Decimal("45000.00"),
                "security_deposit": Decimal("10000.00"),
                "cleaning_fee": Decimal("2500.00"),
                "tax_rate_percent": Decimal("18.00"),
                "requires_owner_approval": True,
                "is_demo": True,
                "operating_hours": "08:00 - 22:30",
                "rules_policies": "Sample policy: AV setup available 2 hours prior to event. No smoking indoors.",
                "image_url": "https://images.unsplash.com/photo-1540575467063-178a50c2df87?auto=format&fit=crop&w=1400&q=80",
                "facilities": [
                    ("Air Conditioning", "comfort", Decimal("0.00")),
                    ("Dining Area", "space", Decimal("0.00")),
                    ("Parking", "parking", Decimal("1500.00")),
                ],
            },
            {
                "name": "Serenity Community Centre",
                "slug": "serenity-community-centre",
                "description": "Fictional demonstration listing: Warm, accessible neighbourhood community centre ideal for family functions, birthdays, workshops, and cultural meetings.",
                "city": "Bengaluru",
                "locality": "Jayanagar",
                "address": "22 4th Block Cross, Jayanagar, Bengaluru 560011 (Demo Address)",
                "event_types": ["community", "birthday", "function", "workshop"],
                "capacity": 300,
                "hourly_rate": Decimal("3800.00"),
                "full_day_rate": Decimal("25000.00"),
                "security_deposit": Decimal("5000.00"),
                "cleaning_fee": Decimal("1500.00"),
                "tax_rate_percent": Decimal("18.00"),
                "requires_owner_approval": False,
                "is_demo": True,
                "operating_hours": "06:30 - 22:00",
                "rules_policies": "Sample policy: Vegetarian catering preferred. Premises must be cleared by 22:00.",
                "image_url": "https://images.unsplash.com/photo-1464366400600-7168b8af9bc3?auto=format&fit=crop&w=1400&q=80",
                "facilities": [
                    ("Kitchen", "catering", Decimal("2000.00")),
                    ("Stage", "audio_visual", Decimal("1500.00")),
                    ("Parking", "parking", Decimal("0.00")),
                ],
            },
            {
                "name": "Elite Banquet House",
                "slug": "elite-banquet-house",
                "description": "Fictional demonstration listing: Stylish boutique banquet house with warm interior lighting, in-house catering bay, and curated decor packages.",
                "city": "Bengaluru",
                "locality": "Marathahalli",
                "address": "5 Outer Ring Lane, Marathahalli, Bengaluru 560037 (Demo Address)",
                "event_types": ["banquet", "birthday", "engagement", "corporate"],
                "capacity": 250,
                "hourly_rate": Decimal("5000.00"),
                "full_day_rate": Decimal("35000.00"),
                "security_deposit": Decimal("8000.00"),
                "cleaning_fee": Decimal("2000.00"),
                "tax_rate_percent": Decimal("18.00"),
                "requires_owner_approval": True,
                "is_demo": True,
                "operating_hours": "09:00 - 23:00",
                "rules_policies": "Sample policy: Decor packages customizable up to 48 hours prior.",
                "image_url": "https://images.unsplash.com/photo-1511795409834-ef04bbd61622?auto=format&fit=crop&w=1400&q=80",
                "facilities": [
                    ("Air Conditioning", "comfort", Decimal("0.00")),
                    ("Catering", "catering", Decimal("3000.00")),
                    ("Decoration", "decor", Decimal("4500.00")),
                ],
            },
            {
                "name": "Green Meadows Function Hall",
                "slug": "green-meadows-function-hall",
                "description": "Fictional demonstration listing: Expansive garden pavilion paired with a covered function hall and dedicated dining space for daytime or evening celebrations.",
                "city": "Bengaluru",
                "locality": "Sarjapur Road",
                "address": "101 Meadow Estate, Sarjapur Road, Bengaluru 560035 (Demo Address)",
                "event_types": ["wedding", "function", "community", "birthday"],
                "capacity": 600,
                "hourly_rate": Decimal("7000.00"),
                "full_day_rate": Decimal("50000.00"),
                "security_deposit": Decimal("12000.00"),
                "cleaning_fee": Decimal("3000.00"),
                "tax_rate_percent": Decimal("18.00"),
                "requires_owner_approval": True,
                "is_demo": True,
                "operating_hours": "06:00 - 23:00",
                "rules_policies": "Sample policy: Open-air lawn fireworks prohibited. Ample parking for buses and cars.",
                "image_url": "https://images.unsplash.com/photo-1505236858219-8359eb29e329?auto=format&fit=crop&w=1400&q=80",
                "facilities": [
                    ("Garden", "space", Decimal("0.00")),
                    ("Parking", "parking", Decimal("0.00")),
                    ("Dining Area", "space", Decimal("2000.00")),
                ],
            },
            {
                "name": "Urban Events Arena",
                "slug": "urban-events-arena",
                "description": "Fictional demonstration listing: Contemporary indoor auditorium and events arena with acoustic paneling, pro-grade audio system, and elevated stage.",
                "city": "Bengaluru",
                "locality": "Rajajinagar",
                "address": "71 West Chord Road, Rajajinagar, Bengaluru 560010 (Demo Address)",
                "event_types": ["auditorium", "conference", "corporate", "cultural"],
                "capacity": 400,
                "hourly_rate": Decimal("5800.00"),
                "full_day_rate": Decimal("40000.00"),
                "security_deposit": Decimal("10000.00"),
                "cleaning_fee": Decimal("2000.00"),
                "tax_rate_percent": Decimal("18.00"),
                "requires_owner_approval": False,
                "is_demo": True,
                "operating_hours": "08:00 - 22:00",
                "rules_policies": "Sample policy: In-house audio engineer available on request.",
                "image_url": "https://images.unsplash.com/photo-1517457373958-b7bdd4587205?auto=format&fit=crop&w=1400&q=80",
                "facilities": [
                    ("Air Conditioning", "comfort", Decimal("0.00")),
                    ("Stage", "audio_visual", Decimal("3000.00")),
                    ("Audio System", "audio_visual", Decimal("3500.00")),
                ],
            },
        ]

        for entry in demo_halls:
            if Hall.query.filter_by(slug=entry["slug"]).first():
                continue
            facilities = entry.pop("facilities")
            hall = Hall(owner_id=owner.id, **entry)
            db.session.add(hall)
            db.session.flush()
            for fname, fcat, fcharge in facilities:
                db.session.add(
                    HallFacility(
                        hall_id=hall.id,
                        name=fname,
                        category=fcat,
                        extra_charge=fcharge,
                    )
                )

        db.session.commit()
        print("VenueNest demo database seeded successfully (6 fictional Bengaluru listings).")


if __name__ == "__main__":
    seed()
