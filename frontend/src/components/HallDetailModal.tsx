import { useState } from "react";
import { motion } from "framer-motion";
import { Calendar, CheckCircle2, MapPin, Users, X } from "lucide-react";
import { api } from "../api";
import type { BookingDraft, BookingQuote, Hall } from "../types";
import { getHallImage } from "./EditorialData";

interface HallDetailModalProps {
  hall: Hall;
  onClose: () => void;
  onDraftCreated: (draft: BookingDraft) => void;
}

export function HallDetailModal({ hall, onClose, onDraftCreated }: HallDetailModalProps) {
  const [eventType, setEventType] = useState(hall.event_types[0] || "wedding");
  const [eventDate, setEventDate] = useState("2027-02-20");
  const [startTime, setStartTime] = useState("10:00");
  const [endTime, setEndTime] = useState("16:00");
  const [guestCount, setGuestCount] = useState(Math.min(100, hall.capacity));
  const [selectedFacilities, setSelectedFacilities] = useState<number[]>([]);
  const [availability, setAvailability] = useState<boolean | null>(null);
  const [quote, setQuote] = useState<BookingQuote | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  function toggleFacility(id: number) {
    setSelectedFacilities((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  }

  async function handleCheckAndQuote() {
    setError(null);
    setLoading(true);
    try {
      const [avail, q] = await Promise.all([
        api.checkAvailability(hall.id, eventDate, startTime, endTime),
        api.calculateAmount(hall.id, {
          event_date: eventDate,
          start_time: startTime,
          end_time: endTime,
          facility_ids: selectedFacilities,
        }),
      ]);
      setAvailability(avail.available);
      setQuote(q.quote);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to check availability.");
    } finally {
      setLoading(false);
    }
  }

  async function handleCreateDraft() {
    setError(null);
    setLoading(true);
    try {
      const res = await api.createDraft({
        hall_id: hall.id,
        event_type: eventType,
        event_date: eventDate,
        start_time: startTime,
        end_time: endTime,
        guest_count: guestCount,
        facility_ids: selectedFacilities,
      });
      onDraftCreated(res.draft);
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create booking draft.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm"
    >
      <motion.div
        initial={{ y: 28, opacity: 0, scale: 0.97 }}
        animate={{ y: 0, opacity: 1, scale: 1 }}
        exit={{ y: 20, opacity: 0, scale: 0.97 }}
        transition={{ duration: 0.28, ease: [0.22, 1, 0.36, 1] }}
        className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-2xl border hairline-strong bg-charcoal shadow-2xl"
      >
        <div className="relative h-48 overflow-hidden">
          <img
            src={getHallImage(hall.image_url, hall.id)}
            alt={hall.name}
            className="h-full w-full object-cover opacity-80"
          />
          <div className="absolute inset-0 bg-gradient-to-t from-charcoal via-charcoal/40 to-transparent" />
          <button
            onClick={onClose}
            className="absolute right-4 top-4 rounded-full border hairline-strong bg-obsidian/80 p-2 text-bone backdrop-blur-md hover:border-brass"
          >
            <X className="h-4 w-4" />
          </button>
          <div className="absolute bottom-4 left-6 right-6">
            <h2 className="text-2xl font-medium text-bone">{hall.name}</h2>
            <p className="mt-1 flex items-center gap-1.5 text-xs text-stone">
              <MapPin className="h-3.5 w-3.5 text-brass" />
              {hall.address}
            </p>
          </div>
        </div>

        <div className="p-6">
          <div className="mb-5 flex flex-wrap gap-2 font-mono text-[11px] uppercase tracking-[0.1em]">
            <span className="inline-flex items-center gap-1 rounded-full border hairline px-3 py-1 text-bone">
              <Users className="h-3 w-3 text-brass" /> {hall.capacity} Guests
            </span>
            <span className="rounded-full border hairline px-3 py-1 text-brass">
              ₹{hall.hourly_rate.toLocaleString()}/hr
            </span>
            <span className="rounded-full border hairline px-3 py-1 text-brass">
              ₹{hall.full_day_rate.toLocaleString()}/day
            </span>
            {hall.requires_owner_approval && (
              <span className="rounded-full border border-brass/40 bg-brass/10 px-3 py-1 text-brass">
                Owner approval
              </span>
            )}
          </div>

          {hall.facilities.length > 0 && (
            <div className="mb-5">
              <h3 className="mb-2 font-mono text-[10px] uppercase tracking-[0.18em] text-stone">
                Optional Facilities
              </h3>
              <div className="grid gap-2 sm:grid-cols-2">
                {hall.facilities.map((fac) => (
                  <label
                    key={fac.id}
                    className="flex cursor-pointer items-center justify-between rounded-xl border hairline bg-obsidian px-3 py-2.5 text-xs text-bone transition hover:border-brass/60"
                  >
                    <span className="flex items-center gap-2">
                      <input
                        type="checkbox"
                        checked={selectedFacilities.includes(fac.id)}
                        onChange={() => toggleFacility(fac.id)}
                        className="accent-[#C8B28E]"
                      />
                      {fac.name}
                    </span>
                    <span className="font-mono text-[11px] text-brass">
                      {fac.extra_charge > 0 ? `+₹${fac.extra_charge}` : "Incl."}
                    </span>
                  </label>
                ))}
              </div>
            </div>
          )}

          <div className="grid gap-3 rounded-xl border hairline bg-obsidian p-4 sm:grid-cols-2">
            <div>
              <label className="mb-1 block font-mono text-[10px] uppercase tracking-[0.16em] text-stone">
                Event Type
              </label>
              <select
                value={eventType}
                onChange={(e) => setEventType(e.target.value)}
                className="w-full rounded-lg border hairline bg-charcoal px-3 py-2 text-sm text-bone focus:border-brass focus:outline-none"
              >
                {hall.event_types.map((t) => (
                  <option key={t} value={t}>
                    {t}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block font-mono text-[10px] uppercase tracking-[0.16em] text-stone">
                Date
              </label>
              <input
                type="date"
                value={eventDate}
                onChange={(e) => setEventDate(e.target.value)}
                className="w-full rounded-lg border hairline bg-charcoal px-3 py-2 text-sm text-bone focus:border-brass focus:outline-none"
              />
            </div>
            <div>
              <label className="mb-1 block font-mono text-[10px] uppercase tracking-[0.16em] text-stone">
                Start Time
              </label>
              <input
                type="time"
                value={startTime}
                onChange={(e) => setStartTime(e.target.value)}
                className="w-full rounded-lg border hairline bg-charcoal px-3 py-2 text-sm text-bone focus:border-brass focus:outline-none"
              />
            </div>
            <div>
              <label className="mb-1 block font-mono text-[10px] uppercase tracking-[0.16em] text-stone">
                End Time
              </label>
              <input
                type="time"
                value={endTime}
                onChange={(e) => setEndTime(e.target.value)}
                className="w-full rounded-lg border hairline bg-charcoal px-3 py-2 text-sm text-bone focus:border-brass focus:outline-none"
              />
            </div>
            <div className="sm:col-span-2">
              <label className="mb-1 block font-mono text-[10px] uppercase tracking-[0.16em] text-stone">
                Guest Count
              </label>
              <input
                type="number"
                min={1}
                max={hall.capacity}
                value={guestCount}
                onChange={(e) => setGuestCount(Number(e.target.value))}
                className="w-full rounded-lg border hairline bg-charcoal px-3 py-2 text-sm text-bone focus:border-brass focus:outline-none"
              />
            </div>
          </div>

          {availability !== null && quote && (
            <div className="mt-4 rounded-xl border hairline bg-obsidian p-4 text-sm">
              <div className="mb-3 flex items-center gap-2 font-medium text-bone">
                <CheckCircle2
                  className={`h-4 w-4 ${availability ? "text-emerald-400" : "text-red-400"}`}
                />
                <span>
                  {availability ? "Slot is available" : "Slot conflicts with an existing booking"}
                </span>
              </div>
              <div className="grid grid-cols-2 gap-1.5 font-mono text-xs text-stone">
                <span>
                  Base ({quote.pricing_mode}, {quote.duration_hours}h):
                </span>
                <span className="text-right text-bone">₹{quote.base_charge.toLocaleString()}</span>
                <span>Facilities + Cleaning:</span>
                <span className="text-right text-bone">
                  ₹{(quote.facility_total + quote.cleaning_fee).toLocaleString()}
                </span>
                <span>Tax ({quote.tax_rate_percent}%):</span>
                <span className="text-right text-bone">₹{quote.tax_amount.toLocaleString()}</span>
                <span>Refundable Deposit:</span>
                <span className="text-right text-bone">₹{quote.deposit_amount.toLocaleString()}</span>
                <span className="border-t hairline pt-2 text-brass">Estimated Total:</span>
                <span className="border-t hairline pt-2 text-right text-brass">
                  ₹{quote.total_amount.toLocaleString()}
                </span>
              </div>
            </div>
          )}

          {error && (
            <p className="mt-3 rounded-lg border border-red-500/30 bg-red-500/10 px-3 py-2 text-xs text-red-300">
              {error}
            </p>
          )}

          <div className="mt-6 flex flex-wrap gap-3">
            <button
              onClick={handleCheckAndQuote}
              disabled={loading}
              className="inline-flex items-center gap-2 rounded-full border hairline-strong px-5 py-2.5 font-mono text-[11px] uppercase tracking-[0.14em] text-bone transition hover:border-brass hover:text-brass"
            >
              <Calendar className="h-3.5 w-3.5" />
              Check & Quote
            </button>
            <button
              onClick={handleCreateDraft}
              disabled={loading || availability === false}
              className="rounded-full bg-bone px-5 py-2.5 font-mono text-[11px] font-medium uppercase tracking-[0.14em] text-obsidian transition hover:bg-brass disabled:opacity-50"
            >
              Save Draft (Not Confirmed)
            </button>
          </div>
        </div>
      </motion.div>
    </motion.div>
  );
}
