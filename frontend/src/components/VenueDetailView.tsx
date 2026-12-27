import { useEffect, useState } from "react";
import { ArrowLeft, Calendar, CheckCircle2, Clock, MapPin, ShieldCheck, Star, Users } from "lucide-react";
import { api } from "../api";
import type { BookingDraft, BookingQuote, Hall, ReviewItem } from "../types";
import { resolveVenueImage, FALLBACK_VENUE_IMAGES } from "./venuenestData";

interface VenueDetailViewProps {
  hall: Hall;
  onBack: () => void;
  onDraftCreated: (draft: BookingDraft) => void;
}

export function VenueDetailView({ hall, onBack, onDraftCreated }: VenueDetailViewProps) {
  const [details, setDetails] = useState<Hall>(hall);
  const [activePhotoIdx, setActivePhotoIdx] = useState(0);
  const [reviews, setReviews] = useState<ReviewItem[]>([]);
  const [eventType, setEventType] = useState(hall.event_types[0] || "wedding");
  const [eventDate, setEventDate] = useState("2027-02-20");
  const [startTime, setStartTime] = useState("10:00");
  const [endTime, setEndTime] = useState("18:00");
  const [guestCount, setGuestCount] = useState(Math.min(150, hall.capacity));
  const [selectedFacilities, setSelectedFacilities] = useState<number[]>([]);
  const [availability, setAvailability] = useState<boolean | null>(null);
  const [quote, setQuote] = useState<BookingQuote | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api.getHallDetails(hall.id).then((r) => setDetails(r.hall)).catch(() => {});
    api.getHallReviews(hall.id).then((r) => setReviews(r.reviews)).catch(() => {});
  }, [hall.id]);

  function toggleFacility(id: number) {
    setSelectedFacilities((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  }

  async function handleCheckAndPrice() {
    setError(null);
    setBusy(true);
    try {
      const [avail, q] = await Promise.all([
        api.checkAvailability(details.id, eventDate, startTime, endTime),
        api.calculateAmount(details.id, {
          event_date: eventDate,
          start_time: startTime,
          end_time: endTime,
          facility_ids: selectedFacilities,
        }),
      ]);
      setAvailability(avail.available);
      setQuote(q.quote);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not check availability.");
    } finally {
      setBusy(false);
    }
  }

  async function handleContinueBooking() {
    setError(null);
    setBusy(true);
    try {
      const res = await api.createDraft({
        hall_id: details.id,
        event_type: eventType,
        event_date: eventDate,
        start_time: startTime,
        end_time: endTime,
        guest_count: guestCount,
        facility_ids: selectedFacilities,
      });
      onDraftCreated(res.draft);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create booking draft.");
    } finally {
      setBusy(false);
    }
  }

  const mapQuery = encodeURIComponent(`${details.name}, ${details.locality}, ${details.city}`);

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <button
        type="button"
        onClick={onBack}
        className="mb-6 inline-flex items-center gap-2 text-sm font-medium text-[#667085] hover:text-[#14243A]"
      >
        <ArrowLeft className="h-4 w-4" /> Back to Explore Venues
      </button>

      <div className="grid gap-8 lg:grid-cols-3">
        {/* Left Details Column */}
        <div className="space-y-8 lg:col-span-2">
          <div className="space-y-3">
            <div className="relative overflow-hidden rounded-3xl bg-[#14243A]/5 shadow-md">
              <img
                src={
                  activePhotoIdx === 0
                    ? resolveVenueImage(details.image_url, details.id)
                    : FALLBACK_VENUE_IMAGES[(details.id + activePhotoIdx) % FALLBACK_VENUE_IMAGES.length]
                }
                alt={details.name}
                className="aspect-[16/9] w-full object-cover transition-all duration-300"
              />
              {details.is_demo && (
                <span className="absolute left-4 top-4 rounded-full bg-[#14243A]/90 px-3 py-1 text-xs font-semibold text-[#FAF8F3]">
                  Sample Venue – Demonstration Data
                </span>
              )}
            </div>
            <div className="grid grid-cols-4 gap-2.5">
              {[0, 1, 2, 3].map((idx) => {
                const thumb =
                  idx === 0
                    ? resolveVenueImage(details.image_url, details.id)
                    : FALLBACK_VENUE_IMAGES[(details.id + idx) % FALLBACK_VENUE_IMAGES.length];
                return (
                  <button
                    key={idx}
                    type="button"
                    onClick={() => setActivePhotoIdx(idx)}
                    className={`overflow-hidden rounded-xl border-2 transition ${
                      activePhotoIdx === idx
                        ? "border-[#C6A46A] shadow-md"
                        : "border-transparent opacity-75 hover:opacity-100"
                    }`}
                  >
                    <img
                      src={thumb}
                      alt={`${details.name} view ${idx + 1}`}
                      loading="lazy"
                      className="aspect-[16/10] w-full object-cover"
                    />
                  </button>
                );
              })}
            </div>
          </div>

          <div>
            <h1 className="font-serif text-3xl font-bold text-[#14243A] sm:text-4xl">
              {details.name}
            </h1>
            <div className="mt-3 flex flex-wrap gap-4 text-sm text-[#667085]">
              <span className="inline-flex items-center gap-1.5">
                <MapPin className="h-4 w-4 text-[#C6A46A]" /> {details.address}
              </span>
              <span className="inline-flex items-center gap-1.5">
                <Users className="h-4 w-4 text-[#C6A46A]" /> Up to {details.capacity} guests
              </span>
              <span className="inline-flex items-center gap-1.5">
                <Clock className="h-4 w-4 text-[#C6A46A]" /> {details.operating_hours || "07:00 - 23:00"}
              </span>
            </div>
            <p className="mt-5 text-sm leading-relaxed text-[#202936]">
              {details.description || "Spacious community hall and event venue."}
            </p>
          </div>

          {/* Facilities */}
          <div className="rounded-2xl border border-[#14243A]/10 bg-white p-6">
            <h2 className="font-serif text-xl font-semibold text-[#14243A]">
              Available Facilities
            </h2>
            <div className="mt-4 grid gap-3 sm:grid-cols-2">
              {details.facilities.map((fac) => (
                <label
                  key={fac.id}
                  className="flex cursor-pointer items-center justify-between rounded-xl border border-[#14243A]/10 bg-[#FAF8F3] px-3.5 py-2.5 text-sm"
                >
                  <span className="flex items-center gap-2 text-[#202936]">
                    <input
                      type="checkbox"
                      checked={selectedFacilities.includes(fac.id)}
                      onChange={() => toggleFacility(fac.id)}
                      className="accent-[#14243A]"
                    />
                    {fac.name}
                  </span>
                  <span className="text-xs font-semibold text-[#14243A]">
                    {fac.extra_charge > 0 ? `+₹${fac.extra_charge}` : "Included"}
                  </span>
                </label>
              ))}
            </div>
          </div>

          {/* Rules & Map */}
          <div className="grid gap-6 sm:grid-cols-2">
            <div className="rounded-2xl border border-[#14243A]/10 bg-white p-6">
              <h2 className="font-serif text-xl font-semibold text-[#14243A]">
                Rules & Policies
              </h2>
              <p className="mt-3 text-sm leading-relaxed text-[#667085]">
                {details.rules_policies ||
                  "Standard venue policies apply. Respect local noise curfews and guest capacity limits."}
              </p>
            </div>
            <div className="rounded-2xl border border-[#14243A]/10 bg-white p-6">
              <h2 className="font-serif text-xl font-semibold text-[#14243A]">Location Map</h2>
              <p className="mt-3 text-sm text-[#667085]">
                {details.locality}, {details.city}
              </p>
              <a
                href={`https://www.google.com/maps/search/?api=1&query=${mapQuery}`}
                target="_blank"
                rel="noreferrer"
                className="mt-4 inline-flex items-center gap-1.5 rounded-xl border border-[#14243A]/20 px-4 py-2 text-xs font-semibold text-[#14243A] hover:bg-[#FAF8F3]"
              >
                <MapPin className="h-3.5 w-3.5 text-[#C6A46A]" /> Open in Maps
              </a>
            </div>
          </div>

          {/* Customer Reviews */}
          <div className="rounded-2xl border border-[#14243A]/10 bg-white p-6">
            <h2 className="font-serif text-xl font-semibold text-[#14243A]">
              Customer Reviews ({reviews.length})
            </h2>
            {reviews.length === 0 ? (
              <p className="mt-3 text-sm text-[#667085]">
                No reviews yet. Customers with confirmed/completed bookings can share feedback from
                their dashboard.
              </p>
            ) : (
              <div className="mt-4 space-y-4">
                {reviews.map((r) => (
                  <div key={r.id} className="border-t border-[#14243A]/10 pt-4">
                    <div className="flex items-center justify-between">
                      <span className="text-sm font-semibold text-[#14243A]">{r.author_name}</span>
                      <span className="inline-flex items-center gap-1 text-xs font-semibold text-[#C6A46A]">
                        <Star className="h-3.5 w-3.5 fill-[#C6A46A]" /> {r.rating}/5
                      </span>
                    </div>
                    <p className="mt-1.5 text-sm text-[#667085]">{r.comment}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Sticky Booking Panel */}
        <aside className="lg:col-span-1">
          <div className="sticky top-24 rounded-3xl border border-[#14243A]/10 bg-white p-6 shadow-lg">
            <div className="flex items-baseline justify-between border-b border-[#14243A]/10 pb-4">
              <div>
                <p className="text-xs text-[#667085]">Full-day rate</p>
                <p className="font-serif text-2xl font-bold text-[#14243A]">
                  ₹{details.full_day_rate.toLocaleString()}
                </p>
              </div>
              <span className="text-xs font-medium text-[#667085]">
                ₹{details.hourly_rate.toLocaleString()}/hr
              </span>
            </div>

            <div className="mt-5 space-y-3">
              <div>
                <label className="mb-1 block text-xs font-semibold text-[#202936]">Event Type</label>
                <select
                  value={eventType}
                  onChange={(e) => setEventType(e.target.value)}
                  className="w-full rounded-xl border border-[#14243A]/15 bg-[#FAF8F3] px-3 py-2 text-sm"
                >
                  {details.event_types.map((t) => (
                    <option key={t} value={t}>
                      {t}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-[#202936]">Event Date</label>
                <input
                  type="date"
                  value={eventDate}
                  onChange={(e) => setEventDate(e.target.value)}
                  className="w-full rounded-xl border border-[#14243A]/15 bg-[#FAF8F3] px-3 py-2 text-sm"
                />
              </div>
              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="mb-1 block text-xs font-semibold text-[#202936]">Start</label>
                  <input
                    type="time"
                    value={startTime}
                    onChange={(e) => setStartTime(e.target.value)}
                    className="w-full rounded-xl border border-[#14243A]/15 bg-[#FAF8F3] px-2.5 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-[#202936]">End</label>
                  <input
                    type="time"
                    value={endTime}
                    onChange={(e) => setEndTime(e.target.value)}
                    className="w-full rounded-xl border border-[#14243A]/15 bg-[#FAF8F3] px-2.5 py-2 text-sm"
                  />
                </div>
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-[#202936]">Guest Count</label>
                <input
                  type="number"
                  min={1}
                  max={details.capacity}
                  value={guestCount}
                  onChange={(e) => setGuestCount(Number(e.target.value))}
                  className="w-full rounded-xl border border-[#14243A]/15 bg-[#FAF8F3] px-3 py-2 text-sm"
                />
              </div>
            </div>

            {availability !== null && quote && (
              <div className="mt-5 rounded-2xl bg-[#FAF8F3] p-4 text-xs">
                <div className="mb-2 flex items-center gap-1.5 font-semibold text-[#14243A]">
                  <CheckCircle2
                    className={`h-4 w-4 ${availability ? "text-emerald-600" : "text-red-600"}`}
                  />
                  {availability ? "Slot is available" : "Slot conflicts with existing booking"}
                </div>
                <div className="space-y-1 text-[#667085]">
                  <div className="flex justify-between">
                    <span>Base ({quote.pricing_mode}, {quote.duration_hours}h)</span>
                    <span className="text-[#202936]">₹{quote.base_charge.toLocaleString()}</span>
                  </div>
                  <div className="flex justify-between">
                    <span>Facilities & Cleaning</span>
                    <span className="text-[#202936]">
                      ₹{(quote.facility_total + quote.cleaning_fee).toLocaleString()}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span>Tax ({quote.tax_rate_percent}%)</span>
                    <span className="text-[#202936]">₹{quote.tax_amount.toLocaleString()}</span>
                  </div>
                  <div className="flex justify-between">
                    <span>Refundable Deposit</span>
                    <span className="text-[#202936]">₹{quote.deposit_amount.toLocaleString()}</span>
                  </div>
                  <div className="flex justify-between border-t border-[#14243A]/10 pt-2 text-sm font-bold text-[#14243A]">
                    <span>Total Amount</span>
                    <span>₹{quote.total_amount.toLocaleString()}</span>
                  </div>
                </div>
              </div>
            )}

            {error && (
              <p className="mt-3 rounded-lg bg-red-50 px-3 py-2 text-xs text-red-700">{error}</p>
            )}

            <div className="mt-5 space-y-2.5">
              <button
                type="button"
                disabled={busy}
                onClick={handleCheckAndPrice}
                className="flex w-full items-center justify-center gap-2 rounded-xl border border-[#14243A] py-2.5 text-xs font-semibold text-[#14243A] transition hover:bg-[#FAF8F3]"
              >
                <Calendar className="h-4 w-4" /> Check Availability & Price
              </button>
              <button
                type="button"
                disabled={busy || availability === false}
                onClick={handleContinueBooking}
                className="w-full rounded-xl bg-[#C6A46A] py-3 text-xs font-semibold text-[#14243A] transition hover:bg-[#14243A] hover:text-white disabled:opacity-50"
              >
                Book This Venue
              </button>
            </div>

            <p className="mt-4 flex items-center gap-1.5 text-[11px] text-[#667085]">
              <ShieldCheck className="h-4 w-4 shrink-0 text-[#C6A46A]" />
              Drafts are NOT confirmed until OTP, payment verification, and owner approval finish.
            </p>
          </div>
        </aside>
      </div>
    </div>
  );
}
