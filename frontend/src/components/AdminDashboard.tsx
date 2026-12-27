import { useCallback, useEffect, useState } from "react";
import { api } from "../api";
import type { Booking, Hall, User } from "../types";

export function AdminDashboard() {
  const [stats, setStats] = useState({
    total_users: 0,
    total_owners: 0,
    total_venues: 0,
    pending_venue_approvals: 0,
    total_bookings: 0,
    verified_revenue: 0,
    open_fraud_alerts: 0,
    booking_status_breakdown: {} as Record<string, number>,
  });
  const [users, setUsers] = useState<User[]>([]);
  const [halls, setHalls] = useState<Hall[]>([]);
  const [bookings, setBookings] = useState<Booking[]>([]);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    Promise.all([api.getAdminDashboard(), api.getAdminUsers(), api.getAdminHalls()])
      .then(([d, u, h]) => {
        setStats(d.stats);
        setBookings(d.recent_bookings);
        setUsers(u.users);
        setHalls(h.halls);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Unauthorized or API error."));
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  async function toggleHall(hallId: number, active: boolean) {
    await api.setHallApproval(hallId, active);
    load();
  }

  return (
    <div className="mx-auto max-w-6xl space-y-8 px-4 py-10 sm:px-6 lg:px-8">
      <div>
        <p className="text-xs font-semibold uppercase tracking-widest text-[#C6A46A]">
          Administration
        </p>
        <h1 className="mt-1 font-serif text-3xl font-bold text-[#14243A]">Admin Dashboard</h1>
      </div>

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-xs text-red-700">
          {error}
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-2xl border border-[#14243A]/10 bg-white p-5">
          <p className="text-xs text-[#667085]">Registered Users</p>
          <p className="mt-1 font-serif text-3xl font-bold text-[#14243A]">{stats.total_users}</p>
        </div>
        <div className="rounded-2xl border border-[#14243A]/10 bg-white p-5">
          <p className="text-xs text-[#667085]">Venue Owners</p>
          <p className="mt-1 font-serif text-3xl font-bold text-[#14243A]">{stats.total_owners}</p>
        </div>
        <div className="rounded-2xl border border-[#14243A]/10 bg-white p-5">
          <p className="text-xs text-[#667085]">Total Venues</p>
          <p className="mt-1 font-serif text-3xl font-bold text-[#14243A]">{stats.total_venues}</p>
        </div>
        <div className="rounded-2xl border border-[#14243A]/10 bg-white p-5">
          <p className="text-xs text-[#667085]">Verified Revenue</p>
          <p className="mt-1 font-serif text-3xl font-bold text-[#C6A46A]">
            ₹{stats.verified_revenue.toLocaleString()}
          </p>
        </div>
      </div>

      {/* Booking Analytics Bar Chart */}
      <section className="rounded-2xl border border-[#14243A]/10 bg-white p-6">
        <h2 className="font-serif text-xl font-semibold text-[#14243A]">
          Booking Status Breakdown ({stats.total_bookings} total • {stats.open_fraud_alerts} open fraud alerts)
        </h2>
        <div className="mt-4 space-y-3">
          {Object.entries(stats.booking_status_breakdown).map(([status, count]) => {
            const pct = stats.total_bookings > 0 ? Math.round((count / stats.total_bookings) * 100) : 0;
            return (
              <div key={status}>
                <div className="flex justify-between text-xs font-medium text-[#202936]">
                  <span className="capitalize">{status.replace(/_/g, " ")}</span>
                  <span>
                    {count} ({pct}%)
                  </span>
                </div>
                <div className="mt-1 h-2 overflow-hidden rounded-full bg-[#FAF8F3]">
                  <div className="h-full rounded-full bg-[#14243A]" style={{ width: `${pct}%` }} />
                </div>
              </div>
            );
          })}
          {Object.keys(stats.booking_status_breakdown).length === 0 && (
            <p className="text-sm text-[#667085]">No bookings recorded yet.</p>
          )}
        </div>
      </section>

      <section className="rounded-2xl border border-[#14243A]/10 bg-white p-6">
        <h2 className="font-serif text-xl font-semibold text-[#14243A]">Venue Management</h2>
        <div className="mt-4 space-y-2.5">
          {halls.map((h) => (
            <div key={h.id} className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-[#FAF8F3] px-4 py-3 text-xs">
              <div>
                <span className="font-semibold text-[#14243A]">{h.name}</span>{" "}
                <span className="text-[#667085]">({h.locality}, {h.city})</span>
                {h.is_demo && (
                  <span className="ml-2 rounded bg-[#C6A46A]/20 px-1.5 py-0.5 text-[10px] font-semibold text-[#14243A]">
                    DEMO
                  </span>
                )}
              </div>
              <button
                onClick={() => toggleHall(h.id, !h.is_active)}
                className={`rounded-lg px-3 py-1 font-semibold ${
                  h.is_active ? "bg-emerald-100 text-emerald-800" : "bg-amber-100 text-amber-800"
                }`}
              >
                {h.is_active ? "Active (Deactivate)" : "Inactive (Approve)"}
              </button>
            </div>
          ))}
        </div>
      </section>

      <div className="grid gap-6 md:grid-cols-2">
        <section className="rounded-2xl border border-[#14243A]/10 bg-white p-6">
          <h2 className="font-serif text-xl font-semibold text-[#14243A]">Users ({users.length})</h2>
          <div className="mt-3 space-y-2 text-xs">
            {users.slice(0, 10).map((u) => (
              <div key={u.id} className="flex justify-between rounded-lg bg-[#FAF8F3] px-3 py-2">
                <span className="font-medium text-[#14243A]">{u.full_name}</span>
                <span className="uppercase text-[#667085]">{u.role}</span>
              </div>
            ))}
          </div>
        </section>
        <section className="rounded-2xl border border-[#14243A]/10 bg-white p-6">
          <h2 className="font-serif text-xl font-semibold text-[#14243A]">Recent Bookings</h2>
          <div className="mt-3 space-y-2 text-xs">
            {bookings.slice(0, 10).map((b) => (
              <div key={b.id} className="flex justify-between rounded-lg bg-[#FAF8F3] px-3 py-2">
                <span className="font-medium text-[#14243A]">{b.booking_code}</span>
                <span className="text-[#667085]">{b.status}</span>
              </div>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}
