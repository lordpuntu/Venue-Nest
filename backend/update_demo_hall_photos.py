"""Safely assign diverse, category-appropriate venue photos to all is_demo=True halls.

- Never modifies real/customer-owned venues (is_demo=False).
- Never modifies booking, payment, or user records.
- Uses reliable, high-resolution Unsplash event venue photography.
"""
from app import create_app
from app.extensions import db
from app.models import Hall

VENUE_PHOTO_POOLS = {
    "wedding": [
        "https://images.unsplash.com/photo-1519167758481-83f550bb49b3?auto=format&fit=crop&w=1400&q=80",
        "https://images.unsplash.com/photo-1519741497674-611481863552?auto=format&fit=crop&w=1400&q=80",
        "https://images.unsplash.com/photo-1522673607200-164d1b6ce486?auto=format&fit=crop&w=1400&q=80",
        "https://images.unsplash.com/photo-1465495976277-4387d4b0b4c6?auto=format&fit=crop&w=1400&q=80",
        "https://images.unsplash.com/photo-1511285560929-80b456fea0bc?auto=format&fit=crop&w=1400&q=80",
        "https://images.unsplash.com/photo-1520854221256-17451cc331bf?auto=format&fit=crop&w=1400&q=80",
    ],
    "banquet": [
        "https://images.unsplash.com/photo-1511795409834-ef04bbd61622?auto=format&fit=crop&w=1400&q=80",
        "https://images.unsplash.com/photo-1478146896981-b80fe463b330?auto=format&fit=crop&w=1400&q=80",
        "https://images.unsplash.com/photo-1530023367847-a683933f4172?auto=format&fit=crop&w=1400&q=80",
        "https://images.unsplash.com/photo-1551882547-ff40c63fe5fa?auto=format&fit=crop&w=1400&q=80",
        "https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=1400&q=80",
    ],
    "convention": [
        "https://images.unsplash.com/photo-1540575467063-178a50c2df87?auto=format&fit=crop&w=1400&q=80",
        "https://images.unsplash.com/photo-1505373877841-8d25f7d46678?auto=format&fit=crop&w=1400&q=80",
        "https://images.unsplash.com/photo-1587825140708-dfaf72ae4b04?auto=format&fit=crop&w=1400&q=80",
        "https://images.unsplash.com/photo-1515187029135-18ee286d815b?auto=format&fit=crop&w=1400&q=80",
        "https://images.unsplash.com/photo-1431540015161-0bf868a2d407?auto=format&fit=crop&w=1400&q=80",
    ],
    "birthday": [
        "https://images.unsplash.com/photo-1530103862676-de8c9debad1d?auto=format&fit=crop&w=1400&q=80",
        "https://images.unsplash.com/photo-1464366400600-7168b8af9bc3?auto=format&fit=crop&w=1400&q=80",
        "https://images.unsplash.com/photo-1513151233558-d860c5398176?auto=format&fit=crop&w=1400&q=80",
        "https://images.unsplash.com/photo-1527529482837-4698179dc6ce?auto=format&fit=crop&w=1400&q=80",
        "https://images.unsplash.com/photo-1501281668745-f7f57925c3b4?auto=format&fit=crop&w=1400&q=80",
    ],
    "function": [
        "https://images.unsplash.com/photo-1505236858219-8359eb29e329?auto=format&fit=crop&w=1400&q=80",
        "https://images.unsplash.com/photo-1517457373958-b7bdd4587205?auto=format&fit=crop&w=1400&q=80",
        "https://images.unsplash.com/photo-1492684223066-81342ee5ff30?auto=format&fit=crop&w=1400&q=80",
        "https://images.unsplash.com/photo-1507676184212-d03ab07a01bf?auto=format&fit=crop&w=1400&q=80",
        "https://images.unsplash.com/photo-1528605248644-14dd04022da1?auto=format&fit=crop&w=1400&q=80",
    ],
}


def pick_category(event_types: list[str] | None, name: str) -> str:
    tokens = " ".join((event_types or []) + [name]).lower()
    if "conference" in tokens or "corporate" in tokens or "convention" in tokens or "auditorium" in tokens:
        return "convention"
    if "wedding" in tokens or "reception" in tokens:
        return "wedding"
    if "birthday" in tokens or "community" in tokens:
        return "birthday"
    if "banquet" in tokens:
        return "banquet"
    return "function"


def update_demo_photos():
    app = create_app()
    with app.app_context():
        demos = Hall.query.filter_by(is_demo=True).order_by(Hall.id.asc()).all()
        counters: dict[str, int] = {k: 0 for k in VENUE_PHOTO_POOLS}
        for hall in demos:
            cat = pick_category(hall.event_types, hall.name)
            pool = VENUE_PHOTO_POOLS[cat]
            idx = counters[cat] % len(pool)
            counters[cat] += 1
            hall.image_url = pool[idx]
        db.session.commit()

        unique_urls = len(set(h.image_url for h in demos if h.image_url))
        missing = sum(1 for h in demos if not h.image_url)
        print(f"Updated {len(demos)} demo halls. Unique photos: {unique_urls}. Missing: {missing}.")


if __name__ == "__main__":
    update_demo_photos()
