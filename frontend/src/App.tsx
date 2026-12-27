import { useCallback, useEffect, useState } from "react";
import { Building2, CheckCircle2, Clock, Search, ShieldCheck, Wallet } from "lucide-react";
import { api, getToken, setToken } from "./api";
import { AdminDashboard } from "./components/AdminDashboard";
import { AuthModal } from "./components/AuthModal";
import { CustomerDashboard } from "./components/CustomerDashboard";
import { ElevenLabsWidget } from "./components/ElevenLabsWidget";
import { ExploreVenuesView } from "./components/ExploreVenuesView";
import { AboutView, ContactView, LegalView } from "./components/InfoViews";
import { OwnerDashboard } from "./components/OwnerDashboard";
import { VenueCard } from "./components/VenueCard";
import { VenueDetailView } from "./components/VenueDetailView";
import { HERO_BG_IMAGE, HOW_IT_WORKS, VENUE_CATEGORIES } from "./components/venuenestData";
import { VenueNestNavbar } from "./components/VenueNestNavbar";
import type { AppView, Booking, BookingDraft, Hall, User } from "./types";

export default function App() {
  const [view, setView] = useState<AppView>("home");
  const [user, setUser] = useState<User | null>(null);
  const [halls, setHalls] = useState<Hall[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Hero search params carried to Explore Venues
  const [heroLocation, setHeroLocation] = useState("");
  const [heroEventType, setHeroEventType] = useState("");
  const [heroDate, setHeroDate] = useState("");
  const [heroGuests, setHeroGuests] = useState("");

  // Selected venue + dashboards
  const [selectedHall, setSelectedHall] = useState<Hall | null>(null);
  const [authOpen, setAuthOpen] = useState(false);
  const [drafts, setDrafts] = useState<BookingDraft[]>([]);
  const [bookings, setBookings] = useState<Booking[]>([]);
  const [toast, setToast] = useState<string | null>(null);

  useEffect(() => {
    document.body.dataset.modalOpen = authOpen ? "true" : "false";
    return () => {
      document.body.dataset.modalOpen = "false";
    };
  }, [authOpen]);

  const loadHalls = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.searchHalls({});
      setHalls(res.halls);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load venues from backend API.");
    } finally {
      setLoading(false);
    }
  }, []);

  const loadUserRecords = useCallback(async () => {
    if (!getToken()) return;
    try {
      const [meRes, drRes, bkgRes] = await Promise.all([
        api.me(),
        api.listMyDrafts(),
        api.listMyBookings(),
      ]);
      setUser(meRes.user);
      setDrafts(drRes.drafts);
      setBookings(bkgRes.bookings);
    } catch {
      setToken(null);
      setUser(null);
    }
  }, []);

  useEffect(() => {
    loadHalls();
    loadUserRecords();
  }, [loadHalls, loadUserRecords]);

  function navigate(target: AppView) {
    setView(target);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function handleViewDetails(hall: Hall) {
    setSelectedHall(hall);
    navigate("venue-detail");
  }

  function handleHeroSearch(e: React.FormEvent) {
    e.preventDefault();
    navigate("explore");
  }

  async function handleLogout() {
    try {
      if (getToken()) {
        await api.logout();
      }
    } catch {
      // Clear local session regardless of network/expired token errors
    } finally {
      setToken(null);
      setUser(null);
      setBookings([]);
      setDrafts([]);
      setToast("You have been logged out securely.");
      navigate("home");
    }
  }

  return (
    <div className="flex min-h-screen flex-col bg-[#FAF8F3] text-[#202936]">
      <VenueNestNavbar
        view={view}
        user={user}
        draftCount={drafts.length + bookings.length}
        onNavigate={navigate}
        onOpenAuth={() => setAuthOpen(true)}
        onLogout={handleLogout}
      />

      {toast && (
        <div className="bg-[#14243A] px-4 py-2.5 text-center text-xs text-[#FAF8F3]">
          <span>{toast}</span>
          <button
            onClick={() => setToast(null)}
            className="ml-3 font-semibold text-[#C6A46A] underline"
          >
            Dismiss
          </button>
        </div>
      )}

      <main className="flex-1">
        {view === "home" && (
          <>
            {/* Hero Section */}
            <section className="relative overflow-hidden bg-[#14243A] py-20 text-white sm:py-28">
              <img
                src={HERO_BG_IMAGE}
                alt="Luxury community hall venue prepared for an event"
                className="absolute inset-0 h-full w-full object-cover opacity-35"
              />
              <div className="absolute inset-0 bg-gradient-to-b from-[#14243A]/75 via-[#14243A]/65 to-[#14243A]/90" />

              <div className="relative mx-auto max-w-6xl px-4 text-center sm:px-6 lg:px-8">
                <p className="inline-block rounded-full border border-[#C6A46A]/50 bg-[#14243A]/60 px-4 py-1 text-xs font-medium tracking-wider text-[#C6A46A]">
                  VenueNest — Find Your Perfect Space. Make Every Moment Special.
                </p>
                <h1 className="mx-auto mt-5 max-w-4xl font-serif text-4xl font-bold leading-tight sm:text-6xl">
                  Find the Perfect Venue for Every Celebration
                </h1>
                <p className="mx-auto mt-4 max-w-2xl text-sm leading-relaxed text-white/85 sm:text-base">
                  Discover beautiful community halls and event spaces for weddings, celebrations,
                  meetings and unforgettable occasions.
                </p>

                {/* Hero Search Bar */}
                <form
                  onSubmit={handleHeroSearch}
                  className="mx-auto mt-10 grid max-w-5xl gap-2.5 rounded-2xl bg-white p-3 text-left text-[#202936] shadow-2xl sm:grid-cols-5"
                >
                  <input
                    type="text"
                    placeholder="Location (e.g. Bengaluru)"
                    value={heroLocation}
                    onChange={(e) => setHeroLocation(e.target.value)}
                    className="rounded-xl border border-[#14243A]/15 px-3.5 py-2.5 text-sm focus:border-[#C6A46A] focus:outline-none"
                  />
                  <select
                    value={heroEventType}
                    onChange={(e) => setHeroEventType(e.target.value)}
                    className="rounded-xl border border-[#14243A]/15 bg-white px-3.5 py-2.5 text-sm focus:border-[#C6A46A] focus:outline-none"
                  >
                    <option value="">Event Type</option>
                    <option value="wedding">Wedding</option>
                    <option value="community">Community Hall</option>
                    <option value="banquet">Banquet Hall</option>
                    <option value="conference">Conference</option>
                    <option value="birthday">Birthday Party</option>
                    <option value="corporate">Corporate Event</option>
                    <option value="auditorium">Auditorium</option>
                    <option value="function">Function Hall</option>
                  </select>
                  <input
                    type="date"
                    value={heroDate}
                    onChange={(e) => setHeroDate(e.target.value)}
                    className="rounded-xl border border-[#14243A]/15 px-3.5 py-2.5 text-sm focus:border-[#C6A46A] focus:outline-none"
                  />
                  <input
                    type="number"
                    min={1}
                    placeholder="Guests"
                    value={heroGuests}
                    onChange={(e) => setHeroGuests(e.target.value)}
                    className="rounded-xl border border-[#14243A]/15 px-3.5 py-2.5 text-sm focus:border-[#C6A46A] focus:outline-none"
                  />
                  <button
                    type="submit"
                    className="inline-flex items-center justify-center gap-2 rounded-xl bg-[#C6A46A] px-4 py-2.5 text-sm font-semibold text-[#14243A] transition hover:bg-[#14243A] hover:text-white"
                  >
                    <Search className="h-4 w-4" /> Search Venues
                  </button>
                </form>
              </div>
            </section>

            {/* Trust Indicators */}
            <section className="border-b border-[#14243A]/10 bg-white">
              <div className="mx-auto grid max-w-7xl gap-6 px-4 py-8 sm:grid-cols-2 lg:grid-cols-4 lg:px-8">
                {[
                  { icon: CheckCircle2, label: "Verified venue listings" },
                  { icon: Wallet, label: "Transparent pricing" },
                  { icon: ShieldCheck, label: "Secure booking" },
                  { icon: Clock, label: "Easy availability checking" },
                ].map(({ icon: Icon, label }) => (
                  <div key={label} className="flex items-center gap-3 text-sm font-semibold text-[#14243A]">
                    <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[#FAF8F3] text-[#C6A46A]">
                      <Icon className="h-5 w-5" />
                    </div>
                    <span>{label}</span>
                  </div>
                ))}
              </div>
            </section>

            {/* Popular Bengaluru Locations */}
            <section className="mx-auto max-w-7xl px-4 pt-12 sm:px-6 lg:px-8">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-widest text-[#C6A46A]">
                    Popular Locations
                  </p>
                  <h2 className="mt-1 font-serif text-2xl font-bold text-[#14243A]">
                    Explore Bengaluru Neighbourhoods
                  </h2>
                </div>
              </div>
              <div className="mt-4 flex flex-wrap gap-2.5">
                {[
                  "Whitefield",
                  "Indiranagar",
                  "Jayanagar",
                  "Marathahalli",
                  "Electronic City",
                  "Koramangala",
                  "Sarjapur Road",
                  "Rajajinagar",
                ].map((loc) => (
                  <button
                    key={loc}
                    type="button"
                    onClick={() => {
                      setHeroLocation(loc);
                      navigate("explore");
                    }}
                    className="rounded-full border border-[#14243A]/15 bg-white px-4 py-2 text-xs font-semibold text-[#14243A] shadow-sm transition hover:border-[#C6A46A] hover:bg-[#14243A] hover:text-white"
                  >
                    {loc}
                  </button>
                ))}
              </div>
            </section>

            {/* Featured Venues (6 Cards) */}
            <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
              <div className="mb-10 flex flex-wrap items-end justify-between gap-4">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-widest text-[#C6A46A]">
                    Featured Venues
                  </p>
                  <h2 className="mt-1 font-serif text-3xl font-bold text-[#14243A] sm:text-4xl">
                    Handpicked Spaces for Every Occasion
                  </h2>
                </div>
                <button
                  onClick={() => navigate("explore")}
                  className="text-sm font-semibold text-[#14243A] underline decoration-[#C6A46A] decoration-2 underline-offset-4"
                >
                  Explore All Venues
                </button>
              </div>

              {error && (
                <div className="mb-6 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
                  {error}
                </div>
              )}

              {loading ? (
                <p className="py-10 text-center text-sm text-[#667085]">Loading featured venues...</p>
              ) : halls.length === 0 ? (
                <div className="rounded-2xl border border-dashed border-[#14243A]/20 bg-white p-10 text-center text-sm text-[#667085]">
                  No venues found in the database. Run{" "}
                  <code className="rounded bg-[#FAF8F3] px-1.5 py-0.5">python backend/seed.py</code>{" "}
                  to populate the 6 clearly labelled Bengaluru demonstration venues.
                </div>
              ) : (
                <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
                  {halls.slice(0, 6).map((hall, idx) => (
                    <VenueCard
                      key={hall.id}
                      hall={hall}
                      index={idx}
                      onViewDetails={handleViewDetails}
                    />
                  ))}
                </div>
              )}
            </section>

            {/* 8 Venue Categories */}
            <section className="bg-white py-16">
              <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
                <div className="mb-10 text-center">
                  <p className="text-xs font-semibold uppercase tracking-widest text-[#C6A46A]">
                    Browse by Category
                  </p>
                  <h2 className="mt-1 font-serif text-3xl font-bold text-[#14243A] sm:text-4xl">
                    Find the Right Setting
                  </h2>
                </div>
                <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                  {VENUE_CATEGORIES.map((cat) => (
                    <button
                      key={cat.value}
                      type="button"
                      onClick={() => {
                        setHeroEventType(cat.value);
                        navigate("explore");
                      }}
                      className="group relative overflow-hidden rounded-2xl bg-[#14243A] text-left shadow-sm"
                    >
                      <img
                        src={cat.image}
                        alt={cat.label}
                        loading="lazy"
                        className="aspect-[4/3] w-full object-cover opacity-80 transition-transform duration-500 group-hover:scale-105"
                      />
                      <div className="absolute inset-0 bg-gradient-to-t from-[#14243A]/90 via-[#14243A]/20 to-transparent" />
                      <span className="absolute bottom-4 left-4 right-4 font-serif text-lg font-semibold text-white">
                        {cat.label}
                      </span>
                    </button>
                  ))}
                </div>
              </div>
            </section>

            {/* How It Works */}
            <section id="how-it-works" className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
              <div className="mb-10 text-center">
                <p className="text-xs font-semibold uppercase tracking-widest text-[#C6A46A]">
                  How It Works
                </p>
                <h2 className="mt-1 font-serif text-3xl font-bold text-[#14243A] sm:text-4xl">
                  Four Simple Steps to Book
                </h2>
              </div>
              <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
                {HOW_IT_WORKS.map((item) => (
                  <div key={item.step} className="rounded-2xl border border-[#14243A]/10 bg-white p-6">
                    <span className="font-serif text-3xl font-bold text-[#C6A46A]">{item.step}</span>
                    <h3 className="mt-3 font-serif text-xl font-semibold text-[#14243A]">
                      {item.title}
                    </h3>
                    <p className="mt-2 text-xs leading-relaxed text-[#667085]">{item.description}</p>
                  </div>
                ))}
              </div>
            </section>
          </>
        )}

        {view === "explore" && (
          <ExploreVenuesView
            halls={halls}
            loading={loading}
            initialEventType={heroEventType}
            initialLocation={heroLocation}
            initialGuests={heroGuests}
            onViewDetails={handleViewDetails}
          />
        )}

        {view === "venue-detail" && selectedHall && (
          <VenueDetailView
            hall={selectedHall}
            onBack={() => navigate("explore")}
            onDraftCreated={(draft) => {
              setDrafts((prev) => [draft, ...prev]);
              setToast(
                `Draft ${draft.draft_code} saved! Sign in and complete verification in your dashboard to confirm.`
              );
              if (user) {
                navigate("customer-dashboard");
              } else {
                setAuthOpen(true);
              }
            }}
          />
        )}

        {view === "customer-dashboard" && user && (
          <CustomerDashboard
            user={user}
            drafts={drafts}
            bookings={bookings}
            onRefresh={loadUserRecords}
          />
        )}

        {view === "owner-dashboard" && (user?.role === "owner" || user?.role === "admin") && (
          <OwnerDashboard />
        )}

        {view === "admin-dashboard" && user?.role === "admin" && <AdminDashboard />}

        {view === "about" && <AboutView />}
        {view === "contact" && <ContactView />}
        {view === "privacy" && <LegalView type="privacy" />}
        {view === "terms" && <LegalView type="terms" />}
        {view === "cancellation" && <LegalView type="cancellation" />}
      </main>

      {/* Footer */}
      <footer className="bg-[#14243A] text-white">
        <div className="mx-auto grid max-w-7xl gap-10 px-4 py-12 sm:grid-cols-2 lg:grid-cols-4 lg:px-8">
          <div>
            <div className="flex items-center gap-2">
              <Building2 className="h-5 w-5 text-[#C6A46A]" />
              <span className="font-serif text-xl font-bold">VenueNest</span>
            </div>
            <p className="mt-3 text-xs leading-relaxed text-white/70">
              Find Your Perfect Space. Make Every Moment Special.
            </p>
          </div>
          <div className="space-y-2 text-xs">
            <p className="font-semibold uppercase tracking-wider text-[#C6A46A]">Platform</p>
            <button onClick={() => navigate("about")} className="block text-white/75 hover:text-white">About</button>
            <button onClick={() => navigate("explore")} className="block text-white/75 hover:text-white">Explore Venues</button>
            <button onClick={() => navigate("contact")} className="block text-white/75 hover:text-white">Contact</button>
            <button onClick={() => navigate("contact")} className="block text-white/75 hover:text-white">FAQs</button>
          </div>
          <div className="space-y-2 text-xs">
            <p className="font-semibold uppercase tracking-wider text-[#C6A46A]">Policies</p>
            <button onClick={() => navigate("privacy")} className="block text-white/75 hover:text-white">Privacy Policy</button>
            <button onClick={() => navigate("terms")} className="block text-white/75 hover:text-white">Terms and Conditions</button>
            <button onClick={() => navigate("cancellation")} className="block text-white/75 hover:text-white">Cancellation Policy</button>
          </div>
          <div className="space-y-2 text-xs text-white/70">
            <p className="font-semibold uppercase tracking-wider text-[#C6A46A]">Connect</p>
            <p>Instagram • LinkedIn • Facebook (Demo links)</p>
            <p className="pt-2 text-[11px] text-white/50">
              Listings marked as “Sample Venue – Demonstration Data” are fictional.
            </p>
          </div>
        </div>
        <div className="border-t border-white/10 py-4 text-center text-[11px] text-white/60">
          © 2026 VenueNest. All rights reserved.
        </div>
      </footer>

      {authOpen && (
        <AuthModal
          onClose={() => setAuthOpen(false)}
          onSuccess={(u, isNewUser) => {
            setUser(u);
            loadUserRecords();
            setToast(
              isNewUser
                ? `Welcome to VenueNest, ${u.full_name}!`
                : `Signed in as ${u.full_name} (${u.role}).`
            );
            if (u.role === "admin") {
              navigate("admin-dashboard");
            } else if (u.role === "owner") {
              navigate("owner-dashboard");
            } else {
              navigate("customer-dashboard");
            }
          }}
        />
      )}

      {view !== "owner-dashboard" && view !== "admin-dashboard" && (
        <ElevenLabsWidget />
      )}
    </div>
  );
}
