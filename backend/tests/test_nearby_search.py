from decimal import Decimal
from app.extensions import db
from app.models import Hall, HallOwner


def test_nearby_search_prioritizes_locality_and_excludes_distant_halls(client, app):
    with app.app_context():
        owner = HallOwner.query.first()
        marathahalli = Hall(
            owner_id=owner.id,
            name="Marathahalli Test Hall",
            slug="marathahalli-test-hall",
            description="Test hall in Marathahalli.",
            city="Bengaluru",
            locality="Marathahalli",
            address="1 Ring Rd, Marathahalli",
            event_types=["wedding"],
            capacity=250,
            hourly_rate=Decimal("4000.00"),
            full_day_rate=Decimal("30000.00"),
            is_active=True,
        )
        whitefield = Hall(
            owner_id=owner.id,
            name="Whitefield Test Hall",
            slug="whitefield-test-hall",
            description="Nearby hall in Whitefield.",
            city="Bengaluru",
            locality="Whitefield",
            address="2 Main Rd, Whitefield",
            event_types=["wedding"],
            capacity=500,
            hourly_rate=Decimal("7000.00"),
            full_day_rate=Decimal("55000.00"),
            is_active=True,
        )
        rajajinagar = Hall(
            owner_id=owner.id,
            name="Rajajinagar Distant Hall",
            slug="rajajinagar-distant-hall",
            description="Distant hall in Rajajinagar.",
            city="Bengaluru",
            locality="Rajajinagar",
            address="3 West Rd, Rajajinagar",
            event_types=["wedding"],
            capacity=400,
            hourly_rate=Decimal("5000.00"),
            full_day_rate=Decimal("40000.00"),
            is_active=True,
        )
        db.session.add_all([marathahalli, whitefield, rajajinagar])
        db.session.commit()

    res = client.get("/api/halls/search?location=Marathahalli")
    assert res.status_code == 200
    data = res.get_json()
    names = [h["name"] for h in data["halls"]]

    assert names[0] == "Marathahalli Test Hall"
    assert data["halls"][0]["match_type"] == "exact_locality"
    assert data["halls"][0]["distance_km"] == 0.0
    assert "Whitefield Test Hall" in names  # ~5.8 km away, genuinely nearby
    assert "Rajajinagar Distant Hall" not in names  # >15 km away, must be excluded


def test_nearby_search_returns_empty_for_unknown_far_locality(client):
    res = client.get("/api/halls/search?location=UnknownTownXYZ")
    assert res.status_code == 200
    assert res.get_json()["count"] == 0


def test_assistant_query_spelling_correction_and_followup_context(client, app):
    with app.app_context():
        owner = HallOwner.query.first()
        db.session.add(
            Hall(
                owner_id=owner.id,
                name="Marathahalli Grand Hall",
                slug="marathahalli-grand-hall",
                description="Wedding venue in Marathahalli.",
                city="Bengaluru",
                locality="Marathahalli",
                address="10 Ring Rd, Marathahalli",
                event_types=["wedding"],
                capacity=350,
                hourly_rate=Decimal("5000.00"),
                full_day_rate=Decimal("35000.00"),
                is_active=True,
            )
        )
        db.session.commit()

    # Misspelled locality "Marathalli" should auto-correct to "marathahalli"
    r1 = client.post("/api/halls/assistant-query", json={"query": "halls near Marathalli"})
    assert r1.status_code == 200
    d1 = r1.get_json()
    assert d1["count"] >= 1
    assert d1["context"]["location"] == "marathahalli"
    assert d1["halls"][0]["name"] == "Marathahalli Grand Hall"

    # Follow-up retains prior locality context and filters by guest count
    r2 = client.post(
        "/api/halls/assistant-query",
        json={"query": "for 300 guests wedding", "context": d1["context"]},
    )
    assert r2.status_code == 200
    d2 = r2.get_json()
    assert d2["context"]["location"] == "marathahalli"
    assert d2["context"]["guest_count"] == 300
    assert d2["count"] >= 1
    assert d2["halls"][0]["name"] == "Marathahalli Grand Hall"
    assert d2["halls"][0]["match_type"] == "exact_locality"

