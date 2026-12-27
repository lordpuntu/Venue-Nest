import { useCallback, useEffect, useMemo, useState } from "react";
import { Plus, Search } from "lucide-react";
import { api } from "../api";
import type { Booking, Hall, NotificationItem } from "../types";
import { NotificationBell } from "./NotificationBell";

export function OwnerDashboard() {
  const [stats, setStats] = useState({
    total_venues: 0,
    total_bookings: 0,
    pending_approvals: 0,
    confirmed_earnings: 0,
  });
  const [halls, setHalls] = useState<Hall[]>([]);
  const [bookings, setBookings] = useState<Booking[]>([]);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [searchQuery, setSearchQuery] = useState("");
  const [tab, setTab] = useState<"all" | "pending" | "confirmed" | "completed">("all");
  const [showAdd, setShowAdd] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [form, setForm] = useState({
    name: "",
    city: "Bengaluru",
    locality: "",
    address: "",
    description: "",
    capacity: 250,
    full_day_rate: 30000,
    hourly_rate: 4500,
    facilities: "Air Conditioning, Parking, Stage",
  });

  const refresh = useCallback(() => {
    api
      .getOwnerDashboard()
      .then((res) => {
        setStats(res.stats);
        setHalls(res.halls);
        setBookings(res.bookings);
      })
      .catch((err) => setMsg(err instanceof Error ? err.message : "Failed to load owner dashboard."));
    api.listNotifications().then((r) => setNotifications(r.notifications)).catch(() => {});
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  const filteredBookings = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return bookings.filter((b) => {
      if (tab === "pending") {
        if (
          b.owner_approval_status !== "pending" ||
          b.status === "cancelled" ||
          b.status === "expired"
        ) {
          return false;
        }
      } else if (tab === "confirmed" && b.status !== "confirmed") {
        return false;
      } else if (tab === "completed" && b.status !== "completed") {
        return false;
      }
      if (
        q &&
        !b.hall_name.toLowerCase().includes(q) &&
        !b.booking_code.toLowerCase().includes(q) &&
        !(b.customer_name || "").toLowerCase().includes(q)
      ) {
        return false;
      }
      return true;
    });
  }, [bookings, searchQuery, tab]);

  async function handleAddVenue(e: React.FormEvent) {
    e.preventDefault();
    try {
      await api.createOwnerHall({
        name: form.name,
        city: form.city,
        locality: form.locality,
        address: form.address,
        description: form.description,
        capacity: Number(form.capacity),
        full_day_rate: Number(form.full_day_rate),
        hourly_rate: Number(form.hourly_rate),
        event_types: ["wedding", "community", "banquet", "function"],
        facilities: form.facilities.split(",").map((s) => s.trim()).filter(Boolean),
      });
      setShowAdd(false);
      setMsg("Venue created successfully.");
      refresh();
    } catch (err) {
      setMsg(err instanceof Error ? err.message : "Failed to create venue.");
    }
  }

  async function handleDecision(bookingId: number, decision: "approved" | "rejected") {
    try {
      await api.ownerDecision(bookingId, decision);
      setMsg(`Booking ${decision}.`);
      refresh();
    } catch (err) {
      setMsg(err instanceof Error ? err.message : "Action failed.");
    }
  }

  return (
    <div className="mx-auto max-w-6xl space-y-8 px-4 py-10 sm:px-6 lg:px-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-widest text-[#C6A46A]">
            Venue Owner Portal
          </p>
          <h1 className="mt-1 font-serif text-3xl font-bold text-[#14243A]">Owner Dashboard</h1>
        </div>
        <div className="flex items-center gap-3">
          <NotificationBell
            notifications={notifications}
            onRefresh={refresh}
            onSelectBookingCode={(code) => setSearchQuery(code)}
          />
          <button
            onClick={() => setShowAdd((v) => !v)}
            className="inline-flex items-center gap-1.5 rounded-xl bg-[#14243A] px-4 py-2.5 text-xs font-semibold text-white"
          >
            <Plus className="h-4 w-4" /> Add Venue
          </button>
        </div>
      </div>

      {msg && (
        <div className="rounded-xl border border-[#C6A46A]/40 bg-[#C6A46A]/10 px-4 py-3 text-xs text-[#14243A]">
          {msg}
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-2xl border border-[#14243A]/10 bg-white p-5">
          <p className="text-xs text-[#667085]">My Venues</p>
          <p className="mt-1 font-serif text-3xl font-bold text-[#14243A]">{stats.total_venues}</p>
        </div>
        <div className="rounded-2xl border border-[#14243A]/10 bg-white p-5">
          <p className="text-xs text-[#667085]">Total Bookings</p>
          <p className="mt-1 font-serif text-3xl font-bold text-[#14243A]">{stats.total_bookings}</p>
        </div>
        <div className="rounded-2xl border border-[#14243A]/10 bg-white p-5">
          <p className="text-xs text-[#667085]">Pending Approvals</p>
          <p className="mt-1 font-serif text-3xl font-bold text-[#C6A46A]">
            {stats.pending_approvals}
          </p>
        </div>
        <div className="rounded-2xl border border-[#14243A]/10 bg-white p-5">
          <p className="text-xs text-[#667085]">Confirmed Value</p>
          <p className="mt-1 font-serif text-3xl font-bold text-[#14243A]">
            ₹{stats.confirmed_earnings.toLocaleString()}
          </p>
        </div>
      </div>

      {showAdd && (
        <form onSubmit={handleAddVenue} className="grid gap-3 rounded-2xl border border-[#14243A]/10 bg-white p-6 sm:grid-cols-2">
          <input required placeholder="Venue name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="rounded-xl border border-[#14243A]/15 px-3 py-2 text-sm" />
          <input required placeholder="Locality / Area" value={form.locality} onChange={(e) => setForm({ ...form, locality: e.target.value })} className="rounded-xl border border-[#14243A]/15 px-3 py-2 text-sm" />
          <input required placeholder="Full address" value={form.address} onChange={(e) => setForm({ ...form, address: e.target.value })} className="rounded-xl border border-[#14243A]/15 px-3 py-2 text-sm sm:col-span-2" />
          <input type="number" required placeholder="Capacity" value={form.capacity} onChange={(e) => setForm({ ...form, capacity: Number(e.target.value) })} className="rounded-xl border border-[#14243A]/15 px-3 py-2 text-sm" />
          <input type="number" required placeholder="Full day rate (₹)" value={form.full_day_rate} onChange={(e) => setForm({ ...form, full_day_rate: Number(e.target.value) })} className="rounded-xl border border-[#14243A]/15 px-3 py-2 text-sm" />
          <input placeholder="Facilities (comma-separated)" value={form.facilities} onChange={(e) => setForm({ ...form, facilities: e.target.value })} className="rounded-xl border border-[#14243A]/15 px-3 py-2 text-sm sm:col-span-2" />
          <textarea placeholder="Description" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} className="rounded-xl border border-[#14243A]/15 px-3 py-2 text-sm sm:col-span-2" />
          <button type="submit" className="rounded-xl bg-[#C6A46A] py-2.5 text-xs font-semibold text-[#14243A] sm:col-span-2">
            Save Venue
          </button>
        </form>
      )}

      <section className="rounded-2xl border border-[#14243A]/10 bg-white p-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <h2 className="font-serif text-xl font-semibold text-[#14243A]">
            Booking Requests ({filteredBookings.length})
          </h2>
          <div className="relative w-full sm:w-64">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-[#667085]" />
            <input
              type="text"
              placeholder="Search venue, customer, ID..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full rounded-xl border border-[#14243A]/15 py-2 pl-9 pr-3 text-xs focus:border-[#C6A46A] focus:outline-none"
            />
          </div>
        </div>

        <div className="mt-4 flex flex-wrap gap-2">
          {(
            [
              { label: "All", value: "all" },
              { label: "Pending Requests", value: "pending" },
              { label: "Confirmed Bookings", value: "confirmed" },
              { label: "Completed Bookings", value: "completed" },
            ] as const
          ).map((t) => (
            <button
              key={t.value}
              type="button"
              onClick={() => setTab(t.value)}
              className={`rounded-full px-3 py-1 text-xs font-semibold transition ${
                tab === t.value
                  ? "bg-[#14243A] text-white"
                  : "border border-[#14243A]/15 bg-[#FAF8F3] text-[#202936]"
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>

        {filteredBookings.length === 0 ? (
          <p className="mt-4 text-sm text-[#667085]">No bookings match this filter.</p>
        ) : (
          <div className="mt-4 space-y-3">
            {filteredBookings.map((b) => (
              <div
                key={b.id}
                className="flex flex-wrap items-center justify-between gap-3 rounded-xl bg-[#FAF8F3] p-4 text-xs"
              >
                <div>
                  <p className="font-semibold text-[#14243A]">
                    {b.hall_name} ({b.booking_code})
                  </p>
                  <p className="text-[#667085]">
                    {b.event_date} • {b.start_time}-{b.end_time} • {b.guest_count} guests • ₹
                    {b.total_amount.toLocaleString()} • {b.status.replace(/_/g, " ")}
                  </p>
                  {b.customer_name && (
                    <p className="mt-0.5 text-[11px] font-medium text-[#202936]">
                      Customer: {b.customer_name} ({b.customer_phone || b.customer_email})
                    </p>
                  )}
                </div>
                {b.owner_approval_status === "pending" &&
                  b.status !== "cancelled" &&
                  b.status !== "expired" && (
                    <div className="flex gap-2">
                      <button
                        onClick={() => handleDecision(b.id, "approved")}
                        className="rounded-lg bg-emerald-600 px-3 py-1.5 font-semibold text-white"
                      >
                        Approve
                      </button>
                      <button
                        onClick={() => handleDecision(b.id, "rejected")}
                        className="rounded-lg bg-red-600 px-3 py-1.5 font-semibold text-white"
                      >
                        Reject
                      </button>
                    </div>
                  )}
              </div>
            ))}
          </div>
        )}
      </section>

      <section className="rounded-2xl border border-[#14243A]/10 bg-white p-6">
        <h2 className="font-serif text-xl font-semibold text-[#14243A]">
          My Venues ({halls.length})
        </h2>
        <div className="mt-4 grid gap-4 sm:grid-cols-2">
          {halls.map((h) => (
            <div key={h.id} className="rounded-xl border border-[#14243A]/10 p-4 text-sm">
              <p className="font-semibold text-[#14243A]">{h.name}</p>
              <p className="text-xs text-[#667085]">
                {h.locality}, {h.city} • {h.capacity} guests • ₹{h.full_day_rate.toLocaleString()}
                /day
              </p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
