import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Calendar,
  Clock,
  Download,
  Eye,
  FileUp,
  MapPin,
  Search,
  ShieldCheck,
  Star,
  Users,
  X,
} from "lucide-react";
import { api } from "../api";
import type { Booking, BookingDraft, NotificationItem, User } from "../types";
import { NotificationBell } from "./NotificationBell";
import { resolveVenueImage } from "./venuenestData";

interface CustomerDashboardProps {
  user: User;
  drafts: BookingDraft[];
  bookings: Booking[];
  onRefresh: () => void;
}

const STATUS_FILTERS = [
  { label: "All Bookings", value: "all" },
  { label: "Pending", value: "pending" },
  { label: "Confirmed", value: "confirmed" },
  { label: "Rejected", value: "rejected" },
  { label: "Cancelled", value: "cancelled" },
  { label: "Expired", value: "expired" },
  { label: "Completed", value: "completed" },
] as const;

function statusBadgeClass(status: string): string {
  switch (status) {
    case "confirmed":
      return "bg-emerald-100 text-emerald-800";
    case "completed":
      return "bg-blue-100 text-blue-800";
    case "rejected":
    case "expired":
      return "bg-red-100 text-red-700";
    case "cancelled":
      return "bg-slate-200 text-slate-700";
    default:
      return "bg-amber-100 text-amber-800";
  }
}

export function CustomerDashboard({ user, drafts, bookings, onRefresh }: CustomerDashboardProps) {
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [otpInput, setOtpInput] = useState<Record<number, string>>({});
  const [reviewForm, setReviewForm] = useState<{
    bookingId: number;
    rating: number;
    comment: string;
  } | null>(null);
  const [selectedBooking, setSelectedBooking] = useState<Booking | null>(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState<string>("all");
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadNotifications = useCallback(() => {
    api.listNotifications().then((r) => setNotifications(r.notifications)).catch(() => {});
  }, []);

  useEffect(() => {
    loadNotifications();
  }, [loadNotifications, bookings.length]);

  const upcomingConfirmed = useMemo(
    () => bookings.filter((b) => b.status === "confirmed"),
    [bookings]
  );

  const filteredBookings = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return bookings.filter((b) => {
      if (statusFilter === "pending") {
        if (
          b.status !== "pending_verification" &&
          b.status !== "pending_payment" &&
          b.status !== "pending_owner_approval"
        ) {
          return false;
        }
      } else if (statusFilter !== "all" && b.status !== statusFilter) {
        return false;
      }
      if (
        q &&
        !b.hall_name.toLowerCase().includes(q) &&
        !b.booking_code.toLowerCase().includes(q)
      ) {
        return false;
      }
      return true;
    });
  }, [bookings, searchQuery, statusFilter]);

  async function handleConvert(draftCode: string) {
    setError(null);
    setNotice(null);
    try {
      const r = await api.convertDraftToBooking(draftCode);
      setNotice(
        `Booking ${r.booking.booking_code} initiated. Complete OTP verification to proceed.`
      );
      onRefresh();
      loadNotifications();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not convert draft.");
    }
  }

  async function handleRequestOtp(bookingId: number) {
    setError(null);
    try {
      const r = await api.requestOtp({
        purpose: "booking_confirmation",
        reference_type: "booking",
        reference_id: bookingId,
      });
      setNotice(`${r.notice}${r.dev_preview_code ? ` (Dev OTP: ${r.dev_preview_code})` : ""}`);
      loadNotifications();
    } catch (err) {
      setError(err instanceof Error ? err.message : "OTP request failed.");
    }
  }

  async function handleVerifyOtp(bookingId: number) {
    const code = (otpInput[bookingId] || "").trim();
    if (!code) return;
    setError(null);
    try {
      const r = await api.verifyOtp({
        purpose: "booking_confirmation",
        code,
        booking_id: bookingId,
        reference_type: "booking",
        reference_id: bookingId,
      });
      setNotice(r.notice);
      onRefresh();
      loadNotifications();
    } catch (err) {
      setError(err instanceof Error ? err.message : "OTP verification failed.");
    }
  }

  async function handleCancel(bookingId: number) {
    setError(null);
    try {
      await api.cancelBooking(bookingId);
      setNotice("Booking cancelled.");
      onRefresh();
      loadNotifications();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Cancellation failed.");
    }
  }

  async function handleUploadDoc(bookingId: number, file: File) {
    setError(null);
    try {
      const fd = new FormData();
      fd.append("file", file);
      fd.append("document_type", "id_proof");
      fd.append("booking_id", String(bookingId));
      const r = await api.uploadDocument(fd);
      setNotice(`Document uploaded (${r.document.verification_status}).`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Document upload failed.");
    }
  }

  async function handleSubmitReview() {
    if (!reviewForm) return;
    setError(null);
    try {
      await api.submitReview({
        booking_id: reviewForm.bookingId,
        rating: reviewForm.rating,
        comment: reviewForm.comment,
      });
      setNotice("Thank you! Your review has been submitted.");
      setReviewForm(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not submit review.");
    }
  }

  function downloadConfirmation(b: Booking) {
    const summary = [
      "VenueNest Booking Confirmation",
      "------------------------------",
      `Booking Code: ${b.booking_code}`,
      `Venue: ${b.hall_name}`,
      `Location: ${b.hall_location || "Bengaluru"}`,
      `Event: ${b.event_type} on ${b.event_date} (${b.start_time}-${b.end_time})`,
      `Guests: ${b.guest_count}`,
      `Total: INR ${b.total_amount.toFixed(2)}`,
      `Status: ${b.status.toUpperCase()}`,
    ].join("\n");
    const blob = new Blob([summary], { type: "text/plain" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `venuenest-booking-${b.booking_code}.txt`;
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="mx-auto max-w-6xl space-y-8 px-4 py-10 sm:px-6 lg:px-8">
      {/* Header with Notification Bell */}
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-3xl bg-[#14243A] p-6 text-white sm:p-8">
        <div>
          <p className="text-xs font-semibold uppercase tracking-widest text-[#C6A46A]">
            Customer Dashboard
          </p>
          <h1 className="mt-1 font-serif text-3xl font-bold">{user.full_name}</h1>
          <p className="mt-1 text-sm text-white/75">
            {user.email} • {user.phone} • Mobile {user.mobile_verified ? "Verified" : "Unverified"}
          </p>
        </div>
        <NotificationBell
          notifications={notifications}
          onRefresh={loadNotifications}
          onSelectBookingCode={(code) => {
            const found = bookings.find((b) => b.booking_code === code);
            if (found) setSelectedBooking(found);
          }}
        />
      </div>

      {notice && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-3.5 text-xs text-emerald-800">
          {notice}
        </div>
      )}
      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 p-3.5 text-xs text-red-700">
          {error}
        </div>
      )}

      {/* Upcoming Confirmed Bookings Highlight */}
      {upcomingConfirmed.length > 0 && (
        <section className="rounded-2xl border border-emerald-200 bg-emerald-50/60 p-5">
          <h2 className="font-serif text-lg font-semibold text-[#14243A]">
            Upcoming Confirmed Bookings ({upcomingConfirmed.length})
          </h2>
          <div className="mt-3 grid gap-3 sm:grid-cols-2">
            {upcomingConfirmed.map((b) => (
              <div
                key={b.id}
                className="flex items-center justify-between rounded-xl border border-emerald-200 bg-white p-3.5 text-xs"
              >
                <div>
                  <p className="font-semibold text-[#14243A]">{b.hall_name}</p>
                  <p className="text-[#667085]">
                    {b.booking_code} • {b.event_date} ({b.start_time}-{b.end_time})
                  </p>
                </div>
                <button
                  onClick={() => setSelectedBooking(b)}
                  className="rounded-lg bg-[#14243A] px-3 py-1.5 font-semibold text-white"
                >
                  View
                </button>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Saved Drafts */}
      {drafts.length > 0 && (
        <section className="rounded-2xl border border-[#14243A]/10 bg-white p-6">
          <h2 className="font-serif text-xl font-semibold text-[#14243A]">
            Saved Booking Drafts ({drafts.length})
          </h2>
          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            {drafts.map((d) => (
              <div
                key={d.draft_code}
                className="rounded-xl border border-[#C6A46A]/40 bg-[#FAF8F3] p-4"
              >
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-[#14243A]">{d.hall_name}</span>
                  <span className="rounded-full bg-[#C6A46A]/20 px-2 py-0.5 text-[10px] font-semibold uppercase text-[#14243A]">
                    {d.status}
                  </span>
                </div>
                <p className="mt-1 text-xs text-[#667085]">
                  {d.draft_code} • {d.event_date} ({d.start_time}-{d.end_time}) • ₹
                  {d.quoted_total.toLocaleString()}
                </p>
                {d.status === "draft" && (
                  <button
                    onClick={() => handleConvert(d.draft_code)}
                    className="mt-3 rounded-lg bg-[#14243A] px-3 py-1.5 text-xs font-semibold text-white"
                  >
                    Proceed to Verification
                  </button>
                )}
              </div>
            ))}
          </div>
        </section>
      )}

      {/* My Bookings */}
      <section className="rounded-2xl border border-[#14243A]/10 bg-white p-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <h2 className="font-serif text-2xl font-bold text-[#14243A]">
            My Bookings ({filteredBookings.length})
          </h2>
          <div className="relative w-full sm:w-72">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-[#667085]" />
            <input
              type="text"
              placeholder="Search venue or booking ID..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full rounded-xl border border-[#14243A]/15 py-2 pl-9 pr-3 text-xs focus:border-[#C6A46A] focus:outline-none"
            />
          </div>
        </div>

        <div className="mt-4 flex flex-wrap gap-2">
          {STATUS_FILTERS.map((f) => (
            <button
              key={f.value}
              type="button"
              onClick={() => setStatusFilter(f.value)}
              className={`rounded-full px-3 py-1 text-xs font-semibold transition ${
                statusFilter === f.value
                  ? "bg-[#14243A] text-white"
                  : "border border-[#14243A]/15 bg-[#FAF8F3] text-[#202936] hover:border-[#C6A46A]"
              }`}
            >
              {f.label}
            </button>
          ))}
        </div>

        {filteredBookings.length === 0 ? (
          <p className="mt-6 text-center text-sm text-[#667085]">
            No bookings match your current filter.
          </p>
        ) : (
          <div className="mt-6 grid gap-5 md:grid-cols-2">
            {filteredBookings.map((b, idx) => (
              <article
                key={b.id}
                className="flex flex-col justify-between overflow-hidden rounded-2xl border border-[#14243A]/10 bg-[#FAF8F3]/50"
              >
                <div>
                  <div className="relative h-36 bg-[#14243A]/10">
                    <img
                      src={resolveVenueImage(b.hall_image_url, idx)}
                      alt={b.hall_name}
                      loading="lazy"
                      className="h-full w-full object-cover"
                    />
                    <span
                      className={`absolute right-3 top-3 rounded-full px-2.5 py-1 text-[10px] font-bold uppercase ${statusBadgeClass(
                        b.status
                      )}`}
                    >
                      {b.status.replace(/_/g, " ")}
                    </span>
                  </div>

                  <div className="p-4">
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <h3 className="font-serif text-lg font-bold text-[#14243A]">
                          {b.hall_name}
                        </h3>
                        {b.hall_location && (
                          <p className="flex items-center gap-1 text-xs text-[#667085]">
                            <MapPin className="h-3.5 w-3.5 text-[#C6A46A]" />
                            {b.hall_location}
                          </p>
                        )}
                      </div>
                      <span className="rounded bg-white px-2 py-0.5 font-mono text-[11px] font-semibold text-[#14243A]">
                        {b.booking_code}
                      </span>
                    </div>

                    <div className="mt-3 grid grid-cols-2 gap-2 text-xs text-[#202936]">
                      <span className="flex items-center gap-1.5">
                        <Calendar className="h-3.5 w-3.5 text-[#C6A46A]" /> {b.event_date}
                      </span>
                      <span className="flex items-center gap-1.5">
                        <Clock className="h-3.5 w-3.5 text-[#C6A46A]" /> {b.start_time}-
                        {b.end_time}
                      </span>
                      <span className="capitalize">Event: {b.event_type}</span>
                      <span className="flex items-center gap-1.5">
                        <Users className="h-3.5 w-3.5 text-[#C6A46A]" /> {b.guest_count} guests
                      </span>
                    </div>

                    {b.status === "expired" && (
                      <p className="mt-2.5 rounded-lg bg-red-50 px-3 py-2 text-[11px] text-red-700">
                        Expired — slot released. You can book this venue again from Explore Venues.
                      </p>
                    )}

                    <div className="mt-3 flex flex-wrap items-center gap-2">
                      {!b.booking_otp_verified &&
                        b.status !== "cancelled" &&
                        b.status !== "expired" && (
                          <>
                            <button
                              onClick={() => handleRequestOtp(b.id)}
                              className="rounded-lg border border-[#14243A]/20 bg-white px-2.5 py-1 text-xs font-medium text-[#14243A]"
                            >
                              Send OTP
                            </button>
                            <input
                              type="text"
                              maxLength={6}
                              placeholder="OTP"
                              value={otpInput[b.id] || ""}
                              onChange={(e) =>
                                setOtpInput((p) => ({ ...p, [b.id]: e.target.value }))
                              }
                              className="w-20 rounded-lg border border-[#14243A]/20 bg-white px-2 py-1 text-xs"
                            />
                            <button
                              onClick={() => handleVerifyOtp(b.id)}
                              className="inline-flex items-center gap-1 rounded-lg bg-[#14243A] px-2.5 py-1 text-xs font-semibold text-white"
                            >
                              <ShieldCheck className="h-3.5 w-3.5" /> Verify
                            </button>
                          </>
                        )}
                    </div>
                  </div>
                </div>

                <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[#14243A]/10 bg-white px-4 py-3">
                  <button
                    onClick={() => setSelectedBooking(b)}
                    className="inline-flex items-center gap-1 rounded-lg bg-[#14243A] px-3 py-1.5 text-xs font-semibold text-white"
                  >
                    <Eye className="h-3.5 w-3.5" /> View Details
                  </button>

                  <div className="flex flex-wrap items-center gap-2">
                    <label className="inline-flex cursor-pointer items-center gap-1 rounded-lg border border-dashed border-[#14243A]/25 px-2.5 py-1 text-xs text-[#202936]">
                      <FileUp className="h-3.5 w-3.5" /> Doc
                      <input
                        type="file"
                        accept=".png,.jpg,.jpeg,.pdf,.webp"
                        className="hidden"
                        onChange={(e) => {
                          const file = e.target.files?.[0];
                          if (file) handleUploadDoc(b.id, file);
                        }}
                      />
                    </label>

                    {(b.status === "confirmed" || b.status === "completed") && (
                      <>
                        <button
                          onClick={() => downloadConfirmation(b)}
                          className="inline-flex items-center gap-1 rounded-lg border border-[#14243A]/20 px-2.5 py-1 text-xs font-semibold text-[#14243A]"
                        >
                          <Download className="h-3.5 w-3.5" /> Receipt
                        </button>
                        <button
                          onClick={() =>
                            setReviewForm({ bookingId: b.id, rating: 5, comment: "" })
                          }
                          className="inline-flex items-center gap-1 rounded-lg border border-[#C6A46A] px-2.5 py-1 text-xs font-semibold text-[#14243A]"
                        >
                          <Star className="h-3.5 w-3.5 text-[#C6A46A]" /> Review
                        </button>
                      </>
                    )}

                    {b.status !== "cancelled" &&
                      b.status !== "rejected" &&
                      b.status !== "expired" &&
                      b.status !== "completed" && (
                        <button
                          onClick={() => handleCancel(b.id)}
                          className="rounded-lg px-2.5 py-1 text-xs font-medium text-red-600 hover:bg-red-50"
                        >
                          Cancel
                        </button>
                      )}
                  </div>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>

      {reviewForm && (
        <div className="rounded-2xl border border-[#C6A46A] bg-white p-5">
          <h3 className="font-serif text-lg font-semibold text-[#14243A]">Submit Venue Review</h3>
          <div className="mt-3 flex flex-wrap gap-3">
            <select
              value={reviewForm.rating}
              onChange={(e) => setReviewForm({ ...reviewForm, rating: Number(e.target.value) })}
              className="rounded-lg border border-[#14243A]/20 px-3 py-2 text-sm"
            >
              {[5, 4, 3, 2, 1].map((n) => (
                <option key={n} value={n}>
                  {n} Stars
                </option>
              ))}
            </select>
            <input
              type="text"
              placeholder="Share your experience..."
              value={reviewForm.comment}
              onChange={(e) => setReviewForm({ ...reviewForm, comment: e.target.value })}
              className="flex-1 rounded-lg border border-[#14243A]/20 px-3 py-2 text-sm"
            />
            <button
              onClick={handleSubmitReview}
              className="rounded-lg bg-[#14243A] px-4 py-2 text-xs font-semibold text-white"
            >
              Post Review
            </button>
            <button
              onClick={() => setReviewForm(null)}
              className="rounded-lg px-3 py-2 text-xs text-[#667085]"
            >
              Close
            </button>
          </div>
        </div>
      )}

      {/* Booking Details Modal */}
      {selectedBooking && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#14243A]/60 p-4 backdrop-blur-sm">
          <div className="w-full max-w-lg rounded-3xl bg-white p-6 shadow-2xl">
            <div className="flex items-start justify-between">
              <div>
                <p className="font-mono text-xs text-[#C6A46A]">{selectedBooking.booking_code}</p>
                <h3 className="font-serif text-2xl font-bold text-[#14243A]">
                  {selectedBooking.hall_name}
                </h3>
                {selectedBooking.hall_location && (
                  <p className="text-xs text-[#667085]">{selectedBooking.hall_location}</p>
                )}
              </div>
              <button
                onClick={() => setSelectedBooking(null)}
                className="rounded-lg p-1 text-[#667085] hover:bg-[#FAF8F3]"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <div className="mt-4 space-y-2 rounded-2xl bg-[#FAF8F3] p-4 text-xs">
              <div className="flex justify-between">
                <span className="text-[#667085]">Status</span>
                <span className="font-semibold uppercase text-[#14243A]">
                  {selectedBooking.status.replace(/_/g, " ")}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-[#667085]">Date & Time</span>
                <span className="font-medium text-[#14243A]">
                  {selectedBooking.event_date} ({selectedBooking.start_time}-
                  {selectedBooking.end_time})
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-[#667085]">Event Type & Guests</span>
                <span className="font-medium capitalize text-[#14243A]">
                  {selectedBooking.event_type} • {selectedBooking.guest_count} guests
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-[#667085]">OTP Verification</span>
                <span className="font-medium text-[#14243A]">
                  {selectedBooking.booking_otp_verified ? "Verified" : "Pending"}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-[#667085]">Owner Approval</span>
                <span className="font-medium capitalize text-[#14243A]">
                  {selectedBooking.owner_approval_status}
                </span>
              </div>
              <div className="flex justify-between border-t border-[#14243A]/10 pt-2 text-sm font-bold text-[#14243A]">
                <span>Quoted Total</span>
                <span>₹{selectedBooking.total_amount.toLocaleString()}</span>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
