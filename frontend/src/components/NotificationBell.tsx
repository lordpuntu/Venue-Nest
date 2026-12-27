import { useState } from "react";
import { Bell, Check, CheckCheck } from "lucide-react";
import { api } from "../api";
import type { NotificationItem } from "../types";

interface NotificationBellProps {
  notifications: NotificationItem[];
  onRefresh: () => void;
  onSelectBookingCode?: (bookingCode: string) => void;
}

export function NotificationBell({
  notifications,
  onRefresh,
  onSelectBookingCode,
}: NotificationBellProps) {
  const [open, setOpen] = useState(false);
  const unreadCount = notifications.filter((n) => !n.is_read).length;

  async function handleMarkRead(id: number, e: React.MouseEvent) {
    e.stopPropagation();
    await api.markNotificationRead(id).catch(() => {});
    onRefresh();
  }

  async function handleMarkAllRead() {
    await api.markAllNotificationsRead().catch(() => {});
    onRefresh();
  }

  function handleClickNotification(n: NotificationItem) {
    if (!n.is_read) {
      api.markNotificationRead(n.id).then(onRefresh).catch(() => {});
    }
    const match = `${n.title} ${n.message}`.match(/\bBKG-[A-Z0-9]+\b/);
    if (match && onSelectBookingCode) {
      onSelectBookingCode(match[0]);
      setOpen(false);
    }
  }

  return (
    <div className="relative">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        aria-label={`Notifications (${unreadCount} unread)`}
        className="relative flex h-10 w-10 items-center justify-center rounded-xl border border-[#14243A]/15 bg-white text-[#14243A] shadow-sm transition hover:border-[#C6A46A]"
      >
        <Bell className="h-5 w-5" />
        {unreadCount > 0 && (
          <span className="absolute -right-1.5 -top-1.5 flex h-5 min-w-[20px] items-center justify-center rounded-full bg-red-600 px-1 text-[10px] font-bold text-white">
            {unreadCount > 99 ? "99+" : unreadCount}
          </span>
        )}
      </button>

      {open && (
        <div className="absolute right-0 z-50 mt-2 w-80 max-w-[90vw] overflow-hidden rounded-2xl border border-[#14243A]/15 bg-white shadow-2xl sm:w-96">
          <div className="flex items-center justify-between border-b border-[#14243A]/10 bg-[#14243A] px-4 py-3 text-white">
            <span className="text-xs font-semibold uppercase tracking-wider">
              Notifications ({unreadCount} unread)
            </span>
            {unreadCount > 0 && (
              <button
                type="button"
                onClick={handleMarkAllRead}
                className="inline-flex items-center gap-1 text-[11px] font-medium text-[#C6A46A] hover:underline"
              >
                <CheckCheck className="h-3.5 w-3.5" /> Mark all read
              </button>
            )}
          </div>

          <div className="max-h-80 divide-y divide-[#14243A]/10 overflow-y-auto">
            {notifications.length === 0 ? (
              <p className="p-6 text-center text-xs text-[#667085]">No notifications yet.</p>
            ) : (
              notifications.map((n) => (
                <div
                  key={n.id}
                  onClick={() => handleClickNotification(n)}
                  className={`cursor-pointer p-3.5 text-xs transition hover:bg-[#FAF8F3] ${
                    n.is_read ? "bg-white" : "bg-[#FAF8F3]/80"
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex items-center gap-1.5">
                      {!n.is_read && (
                        <span className="h-2 w-2 shrink-0 rounded-full bg-red-600" />
                      )}
                      <p className="font-semibold text-[#14243A]">{n.title}</p>
                    </div>
                    {!n.is_read && (
                      <button
                        type="button"
                        onClick={(e) => handleMarkRead(n.id, e)}
                        title="Mark as read"
                        className="shrink-0 rounded border border-[#14243A]/15 px-1.5 py-0.5 text-[10px] font-medium text-[#14243A] hover:bg-white"
                      >
                        <Check className="inline h-3 w-3" /> Read
                      </button>
                    )}
                  </div>
                  <p className="mt-1 leading-relaxed text-[#667085]">{n.message}</p>
                  {n.created_at && (
                    <p className="mt-1.5 text-[10px] text-[#667085]/80">
                      {new Date(n.created_at).toLocaleString()}
                    </p>
                  )}
                </div>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  );
}
