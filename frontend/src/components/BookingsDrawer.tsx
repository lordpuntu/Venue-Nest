import { useState } from "react";
import { motion } from "framer-motion";
import { FileUp, ShieldCheck, X } from "lucide-react";
import { api } from "../api";
import type { Booking, BookingDraft, User } from "../types";

interface BookingsDrawerProps {
  user: User | null;
  drafts: BookingDraft[];
  bookings: Booking[];
  onClose: () => void;
  onRefresh: () => void;
  onRequireAuth: () => void;
}

export function BookingsDrawer({
  user,
  drafts,
  bookings,
  onClose,
  onRefresh,
  onRequireAuth,
}: BookingsDrawerProps) {
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [otpInput, setOtpInput] = useState<Record<string, string>>({});

  async function handleConvertDraft(draftCode: string) {
    if (!user) {
      onRequireAuth();
      return;
    }
    setErrorMsg(null);
    setStatusMsg(null);
    try {
      const res = await api.convertDraftToBooking(draftCode);
      setStatusMsg(
        `Booking ${res.booking.booking_code} initiated. Complete OTP, documents (if needed), payment verification, and owner approval.`
      );
      onRefresh();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not convert draft.");
    }
  }

  async function handleRequestOtp(
    bookingId: number,
    purpose: "booking_confirmation" | "document_verification"
  ) {
    setErrorMsg(null);
    setStatusMsg(null);
    try {
      const res = await api.requestOtp({
        purpose,
        reference_type: "booking",
        reference_id: bookingId,
      });
      setStatusMsg(
        `${res.notice}${res.dev_preview_code ? ` (Dev OTP: ${res.dev_preview_code})` : ""}`
      );
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "OTP request failed.");
    }
  }

  async function handleVerifyOtp(
    bookingId: number,
    purpose: "booking_confirmation" | "document_verification"
  ) {
    const key = `${bookingId}-${purpose}`;
    const code = (otpInput[key] || "").trim();
    if (!code) return;
    setErrorMsg(null);
    setStatusMsg(null);
    try {
      const res = await api.verifyOtp({
        purpose,
        code,
        booking_id: bookingId,
        reference_type: "booking",
        reference_id: bookingId,
      });
      setStatusMsg(res.notice);
      onRefresh();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "OTP verification failed.");
    }
  }

  async function handleDocUpload(bookingId: number, file: File) {
    setErrorMsg(null);
    setStatusMsg(null);
    try {
      const fd = new FormData();
      fd.append("file", file);
      fd.append("document_type", "id_proof");
      fd.append("booking_id", String(bookingId));
      const res = await api.uploadDocument(fd);
      setStatusMsg(
        `Document uploaded. Status: ${res.document.verification_status} (${res.document.ocr_engine || "ocr"}).`
      );
      onRefresh();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Upload failed.");
    }
  }

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      className="fixed inset-0 z-50 flex justify-end bg-black/70 backdrop-blur-sm"
    >
      <motion.div
        initial={{ x: "100%" }}
        animate={{ x: 0 }}
        exit={{ x: "100%" }}
        transition={{ duration: 0.35, ease: [0.22, 1, 0.36, 1] }}
        className="flex h-full w-full max-w-lg flex-col border-l hairline-strong bg-charcoal shadow-2xl"
      >
        <div className="flex items-center justify-between border-b hairline px-6 py-4">
          <div>
            <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-brass">Workspace</p>
            <h2 className="text-lg font-medium text-bone">Drafts & Bookings</h2>
          </div>
          <button onClick={onClose} className="rounded-lg p-1 text-stone hover:text-bone">
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="flex-1 space-y-6 overflow-y-auto p-6 text-sm">
          {statusMsg && (
            <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-3 text-xs text-emerald-300">
              {statusMsg}
            </div>
          )}
          {errorMsg && (
            <div className="rounded-xl border border-red-500/30 bg-red-500/10 p-3 text-xs text-red-300">
              {errorMsg}
            </div>
          )}

          <section>
            <h3 className="mb-3 font-mono text-[10px] uppercase tracking-[0.2em] text-stone">
              Booking Drafts (Not Confirmed)
            </h3>
            {drafts.length === 0 ? (
              <p className="text-xs text-stone">No drafts saved yet.</p>
            ) : (
              <div className="space-y-3">
                {drafts.map((d) => (
                  <div key={d.draft_code} className="rounded-xl border border-brass/30 bg-obsidian p-4">
                    <div className="flex items-center justify-between">
                      <span className="font-medium text-bone">{d.hall_name}</span>
                      <span className="rounded-full bg-brass/15 px-2.5 py-0.5 font-mono text-[10px] uppercase text-brass">
                        {d.status}
                      </span>
                    </div>
                    <p className="mt-1.5 font-mono text-[11px] text-stone">
                      {d.draft_code} • {d.event_date} ({d.start_time}-{d.end_time}) • {d.guest_count}{" "}
                      pax • ₹{d.quoted_total.toLocaleString()}
                    </p>
                    {d.status === "draft" && (
                      <button
                        onClick={() => handleConvertDraft(d.draft_code)}
                        className="mt-3 rounded-full bg-bone px-4 py-1.5 font-mono text-[10px] font-medium uppercase tracking-[0.14em] text-obsidian transition hover:bg-brass"
                      >
                        Proceed to Verification
                      </button>
                    )}
                  </div>
                ))}
              </div>
            )}
          </section>

          <section>
            <h3 className="mb-3 font-mono text-[10px] uppercase tracking-[0.2em] text-stone">
              Active Bookings
            </h3>
            {!user ? (
              <button
                onClick={onRequireAuth}
                className="rounded-full border hairline-strong px-4 py-2 font-mono text-[11px] uppercase tracking-[0.14em] text-bone hover:border-brass hover:text-brass"
              >
                Sign in to view bookings
              </button>
            ) : bookings.length === 0 ? (
              <p className="text-xs text-stone">No bookings initiated yet.</p>
            ) : (
              <div className="space-y-4">
                {bookings.map((b) => (
                  <div key={b.id} className="space-y-2.5 rounded-xl border hairline bg-obsidian p-4">
                    <div className="flex items-center justify-between">
                      <span className="font-mono text-xs text-bone">{b.booking_code}</span>
                      <span className="rounded-full border hairline px-2.5 py-0.5 font-mono text-[10px] uppercase text-brass">
                        {b.status}
                      </span>
                    </div>
                    <p className="text-xs text-stone">
                      {b.hall_name} • {b.event_date} ({b.start_time}-{b.end_time}) • ₹
                      {b.total_amount.toLocaleString()}
                    </p>

                    <div className="flex flex-wrap gap-1.5 font-mono text-[10px]">
                      <span
                        className={`rounded px-2 py-0.5 ${
                          b.booking_otp_verified
                            ? "bg-emerald-500/15 text-emerald-300"
                            : "bg-graphite text-stone"
                        }`}
                      >
                        Booking OTP: {b.booking_otp_verified ? "OK" : "Pending"}
                      </span>
                      <span
                        className={`rounded px-2 py-0.5 ${
                          b.document_otp_verified
                            ? "bg-emerald-500/15 text-emerald-300"
                            : "bg-graphite text-stone"
                        }`}
                      >
                        Doc OTP: {b.document_otp_verified ? "OK" : "Pending"}
                      </span>
                      <span
                        className={`rounded px-2 py-0.5 ${
                          b.payment_verified
                            ? "bg-emerald-500/15 text-emerald-300"
                            : "bg-graphite text-stone"
                        }`}
                      >
                        Payment: {b.payment_verified ? "OK" : "Pending"}
                      </span>
                      <span className="rounded bg-graphite px-2 py-0.5 text-stone">
                        Owner: {b.owner_approval_status}
                      </span>
                    </div>

                    {!b.booking_otp_verified && (
                      <div className="flex flex-wrap items-center gap-2 pt-1">
                        <button
                          onClick={() => handleRequestOtp(b.id, "booking_confirmation")}
                          className="rounded-full border hairline-strong px-3 py-1 font-mono text-[10px] uppercase text-bone hover:border-brass"
                        >
                          Send OTP
                        </button>
                        <input
                          type="text"
                          maxLength={6}
                          placeholder="6-digit OTP"
                          value={otpInput[`${b.id}-booking_confirmation`] || ""}
                          onChange={(e) =>
                            setOtpInput((p) => ({
                              ...p,
                              [`${b.id}-booking_confirmation`]: e.target.value,
                            }))
                          }
                          className="w-24 rounded-lg border hairline bg-charcoal px-2 py-1 text-xs text-bone focus:border-brass focus:outline-none"
                        />
                        <button
                          onClick={() => handleVerifyOtp(b.id, "booking_confirmation")}
                          className="inline-flex items-center gap-1 rounded-full bg-bone px-3 py-1 font-mono text-[10px] font-medium uppercase text-obsidian hover:bg-brass"
                        >
                          <ShieldCheck className="h-3 w-3" /> Verify
                        </button>
                      </div>
                    )}

                    <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-full border border-dashed hairline-strong px-3 py-1.5 font-mono text-[10px] text-stone transition hover:border-brass hover:text-bone">
                      <FileUp className="h-3.5 w-3.5" />
                      Upload ID / Permit (OCR + Manual Review)
                      <input
                        type="file"
                        accept=".png,.jpg,.jpeg,.pdf,.webp"
                        className="hidden"
                        onChange={(e) => {
                          const file = e.target.files?.[0];
                          if (file) handleDocUpload(b.id, file);
                        }}
                      />
                    </label>
                  </div>
                ))}
              </div>
            )}
          </section>
        </div>
      </motion.div>
    </motion.div>
  );
}
