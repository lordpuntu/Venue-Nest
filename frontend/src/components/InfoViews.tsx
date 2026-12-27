import { useState } from "react";
import { Mail, MapPin, Phone, ShieldCheck } from "lucide-react";
import { api } from "../api";
import { VENUE_FAQS } from "./venuenestData";

export function AboutView() {
  return (
    <div className="mx-auto max-w-5xl space-y-12 px-4 py-14 sm:px-6 lg:px-8">
      <div className="text-center">
        <p className="text-xs font-semibold uppercase tracking-widest text-[#C6A46A]">About Us</p>
        <h1 className="mt-2 font-serif text-4xl font-bold text-[#14243A] sm:text-5xl">
          Making Every Celebration Easier.
        </h1>
        <p className="mx-auto mt-4 max-w-2xl text-base leading-relaxed text-[#667085]">
          VenueNest brings venue discovery and booking together in one convenient platform. Our goal
          is to make finding the right event space simple, transparent and accessible.
        </p>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <div className="rounded-2xl border border-[#14243A]/10 bg-white p-7">
          <h2 className="font-serif text-2xl font-semibold text-[#14243A]">Our Mission</h2>
          <p className="mt-3 text-sm leading-relaxed text-[#667085]">
            To simplify event venue discovery with accurate capacity data, transparent pricing
            breakdowns, and secure booking verification for families, organizers, and community
            institutions.
          </p>
        </div>
        <div className="rounded-2xl border border-[#14243A]/10 bg-white p-7">
          <h2 className="font-serif text-2xl font-semibold text-[#14243A]">Our Vision</h2>
          <p className="mt-3 text-sm leading-relaxed text-[#667085]">
            A trusted, connected network of community halls and event venues where availability is
            always live and every reservation is protected from double bookings.
          </p>
        </div>
      </div>

      <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { title: "Transparent Pricing", desc: "Server-calculated totals including taxes, fees, and deposits." },
          { title: "Conflict Prevention", desc: "Database transactions block overlapping time-slot bookings." },
          { title: "Verified Mobile OTP", desc: "6-digit hashed OTP with 5-minute expiry and purpose separation." },
          { title: "AI-Assisted Search", desc: "Voice & text assistant backed by real API venue queries." },
        ].map((item) => (
          <div key={item.title} className="rounded-2xl bg-[#14243A] p-5 text-white">
            <ShieldCheck className="h-5 w-5 text-[#C6A46A]" />
            <h3 className="mt-3 font-serif text-lg font-semibold">{item.title}</h3>
            <p className="mt-1.5 text-xs leading-relaxed text-white/75">{item.desc}</p>
          </div>
        ))}
      </div>
    </div>
  );
}

export function ContactView() {
  const [form, setForm] = useState({ name: "", email: "", phone: "", subject: "", message: "" });
  const [sent, setSent] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSent(null);
    setErr(null);
    try {
      await api.submitContact(form);
      setSent("Thank you! Your message has been recorded.");
      setForm({ name: "", email: "", phone: "", subject: "", message: "" });
    } catch (error) {
      setErr(error instanceof Error ? error.message : "Could not send message.");
    }
  }

  return (
    <div className="mx-auto max-w-6xl space-y-14 px-4 py-14 sm:px-6 lg:px-8">
      <div className="grid gap-10 lg:grid-cols-2">
        <div>
          <p className="text-xs font-semibold uppercase tracking-widest text-[#C6A46A]">
            Contact Us
          </p>
          <h1 className="mt-2 font-serif text-4xl font-bold text-[#14243A]">
            We’re here to help plan your event.
          </h1>
          <p className="mt-3 text-sm text-[#667085]">
            Note: The details below are demonstration contact placeholders until official business
            information is configured.
          </p>

          <div className="mt-8 space-y-4 text-sm text-[#202936]">
            <p className="flex items-center gap-3">
              <Mail className="h-4 w-4 text-[#C6A46A]" /> support@venuenest.example (Demo)
            </p>
            <p className="flex items-center gap-3">
              <Phone className="h-4 w-4 text-[#C6A46A]" /> +91 80 0000 0000 (Demo)
            </p>
            <p className="flex items-center gap-3">
              <MapPin className="h-4 w-4 text-[#C6A46A]" /> Bengaluru, Karnataka (Demo Office)
            </p>
          </div>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4 rounded-3xl border border-[#14243A]/10 bg-white p-7 shadow-sm">
          <input required placeholder="Full name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="w-full rounded-xl border border-[#14243A]/15 px-3.5 py-2.5 text-sm" />
          <div className="grid gap-3 sm:grid-cols-2">
            <input required type="email" placeholder="Email address" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="w-full rounded-xl border border-[#14243A]/15 px-3.5 py-2.5 text-sm" />
            <input placeholder="Phone (optional)" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} className="w-full rounded-xl border border-[#14243A]/15 px-3.5 py-2.5 text-sm" />
          </div>
          <input required placeholder="Subject" value={form.subject} onChange={(e) => setForm({ ...form, subject: e.target.value })} className="w-full rounded-xl border border-[#14243A]/15 px-3.5 py-2.5 text-sm" />
          <textarea required rows={4} placeholder="How can we help?" value={form.message} onChange={(e) => setForm({ ...form, message: e.target.value })} className="w-full rounded-xl border border-[#14243A]/15 px-3.5 py-2.5 text-sm" />
          {sent && <p className="rounded-lg bg-emerald-50 px-3 py-2 text-xs text-emerald-700">{sent}</p>}
          {err && <p className="rounded-lg bg-red-50 px-3 py-2 text-xs text-red-700">{err}</p>}
          <button type="submit" className="w-full rounded-xl bg-[#14243A] py-3 text-xs font-semibold text-white transition hover:bg-[#C6A46A] hover:text-[#14243A]">
            Send Message
          </button>
        </form>
      </div>

      <div>
        <h2 className="font-serif text-2xl font-bold text-[#14243A]">Frequently Asked Questions</h2>
        <div className="mt-5 grid gap-4 md:grid-cols-2">
          {VENUE_FAQS.map((item) => (
            <div key={item.q} className="rounded-2xl border border-[#14243A]/10 bg-white p-5">
              <h3 className="text-sm font-semibold text-[#14243A]">{item.q}</h3>
              <p className="mt-2 text-xs leading-relaxed text-[#667085]">{item.a}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

export function LegalView({ type }: { type: "privacy" | "terms" | "cancellation" }) {
  const content = {
    privacy: {
      title: "Privacy Policy",
      body: "VenueNest collects only the information needed to manage accounts, verify mobile ownership via hashed 6-digit OTP, process bookings, and securely handle documents. Uploaded files are stored with random UUID names and never exposed publicly.",
    },
    terms: {
      title: "Terms & Conditions",
      body: "Bookings created through the AI assistant or website start as non-confirmed drafts. Confirmation requires an authenticated account, OTP verification, backend-verified payment, and venue owner approval where required.",
    },
    cancellation: {
      title: "Cancellation Policy",
      body: "Customers may request cancellation from the Customer Dashboard. Refunds for verified payments are processed after authorized venue owner or administrator review according to venue-specific policies.",
    },
  }[type];

  return (
    <div className="mx-auto max-w-3xl px-4 py-16 sm:px-6 lg:px-8">
      <h1 className="font-serif text-4xl font-bold text-[#14243A]">{content.title}</h1>
      <p className="mt-4 text-sm leading-relaxed text-[#667085]">{content.body}</p>
    </div>
  );
}
