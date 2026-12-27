import type {
  Booking,
  BookingDraft,
  BookingQuote,
  Hall,
  NotificationItem,
  PaymentRecord,
  ReviewItem,
  UploadedDocument,
  User,
} from "./types";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api";
const TOKEN_KEY = "chb_access_token";

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string | null): void {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers = new Headers(options.headers);
  if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.error || `Request failed with status ${res.status}`);
  }
  return data as T;
}

export const api = {
  register: (payload: {
    full_name: string;
    email: string;
    phone: string;
    password: string;
    role?: "customer" | "owner";
    business_name?: string;
  }) =>
    request<{ user: User; access_token: string }>("/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  login: (payload: { email: string; password: string }) =>
    request<{ user: User; access_token: string }>("/auth/login", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  me: () => request<{ user: User }>("/auth/me"),

  logout: () => request<{ message: string }>("/auth/logout", { method: "POST" }),

  searchHalls: (params: Record<string, string>) => {
    const query = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v) query.set(k, v);
    });
    return request<{ count: number; halls: Hall[] }>(`/halls/search?${query.toString()}`);
  },

  assistantQuery: (payload: {
    query: string;
    context?: Record<string, unknown>;
    lat?: number;
    lng?: number;
  }) =>
    request<{
      reply: string;
      count: number;
      halls: Hall[];
      context: Record<string, unknown>;
    }>("/halls/assistant-query", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getHallDetails: (hallId: number) => request<{ hall: Hall }>(`/halls/${hallId}`),

  getHallReviews: (hallId: number) => request<{ reviews: ReviewItem[] }>(`/halls/${hallId}/reviews`),

  submitReview: (payload: { booking_id: number; rating: number; comment: string }) =>
    request<{ review: ReviewItem }>("/reviews", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  checkAvailability: (hallId: number, event_date: string, start_time: string, end_time: string) => {
    const query = new URLSearchParams({ event_date, start_time, end_time });
    return request<{ available: boolean; conflict_count: number }>(
      `/halls/${hallId}/availability?${query.toString()}`
    );
  },

  calculateAmount: (
    hallId: number,
    payload: { event_date: string; start_time: string; end_time: string; facility_ids: number[] }
  ) =>
    request<{ quote: BookingQuote }>(`/halls/${hallId}/calculate-amount`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  createDraft: (payload: {
    hall_id: number;
    event_type: string;
    event_date: string;
    start_time: string;
    end_time: string;
    guest_count: number;
    budget?: number;
    facility_ids?: number[];
    notes?: string;
  }) =>
    request<{ draft: BookingDraft }>("/booking-drafts", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  listMyDrafts: () => request<{ drafts: BookingDraft[] }>("/booking-drafts"),

  convertDraftToBooking: (draftCode: string) =>
    request<{ booking: Booking }>(`/bookings/from-draft/${encodeURIComponent(draftCode)}`, {
      method: "POST",
    }),

  listMyBookings: () => request<{ bookings: Booking[] }>("/bookings"),

  cancelBooking: (bookingId: number) =>
    request<{ booking: Booking }>(`/bookings/${bookingId}/cancel`, { method: "POST" }),

  ownerDecision: (bookingId: number, decision: "approved" | "rejected", notes?: string) =>
    request<{ booking: Booking }>(`/bookings/${bookingId}/owner-decision`, {
      method: "POST",
      body: JSON.stringify({ decision, notes }),
    }),

  requestOtp: (payload: {
    purpose: "booking_confirmation" | "document_verification";
    reference_type?: string;
    reference_id?: number;
  }) =>
    request<{ notice: string; dev_preview_code?: string }>("/otp/request", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  verifyOtp: (payload: {
    purpose: "booking_confirmation" | "document_verification";
    code: string;
    booking_id?: number;
    reference_type?: string;
    reference_id?: number;
  }) =>
    request<{ verified: boolean; notice: string }>("/otp/verify", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  uploadDocument: (formData: FormData) =>
    request<{ document: UploadedDocument }>("/documents/upload", {
      method: "POST",
      body: formData,
    }),

  listMyPayments: () => request<{ payments: PaymentRecord[] }>("/payments"),

  createPaymentOrder: (bookingId: number) =>
    request<{
      payment: PaymentRecord;
      gateway?: { provider: string; razorpay_key_id: string | null; mode: string };
    }>("/payments/create-order", {
      method: "POST",
      body: JSON.stringify({ booking_id: bookingId }),
    }),

  confirmBooking: (bookingId: number) =>
    request<{ booking: Booking }>(`/bookings/${bookingId}/confirm`, { method: "POST" }),

  listNotifications: () =>
    request<{ notifications: NotificationItem[]; unread_count?: number }>("/notifications"),

  markNotificationRead: (notificationId: number) =>
    request<{ notification: NotificationItem }>(`/notifications/${notificationId}/read`, {
      method: "POST",
    }),

  markAllNotificationsRead: () =>
    request<{ message: string }>("/notifications/read-all", { method: "POST" }),

  submitContact: (payload: {
    name: string;
    email: string;
    phone?: string;
    subject: string;
    message: string;
  }) =>
    request<{ message: string }>("/contact", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getOwnerDashboard: () =>
    request<{
      stats: {
        total_venues: number;
        total_bookings: number;
        pending_approvals: number;
        confirmed_earnings: number;
      };
      halls: Hall[];
      bookings: Booking[];
    }>("/owner/dashboard"),

  createOwnerHall: (payload: {
    name: string;
    city: string;
    locality: string;
    address: string;
    description: string;
    capacity: number;
    full_day_rate: number;
    hourly_rate: number;
    event_types: string[];
    facilities: string[];
  }) =>
    request<{ hall: Hall }>("/owner/halls", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getAdminDashboard: () =>
    request<{
      stats: {
        total_users: number;
        total_owners: number;
        total_venues: number;
        pending_venue_approvals: number;
        total_bookings: number;
        verified_revenue: number;
        open_fraud_alerts: number;
        booking_status_breakdown: Record<string, number>;
      };
      recent_bookings: Booking[];
      recent_reviews: ReviewItem[];
    }>("/admin/dashboard"),

  getAdminUsers: () => request<{ users: User[] }>("/admin/users"),
  getAdminHalls: () => request<{ halls: Hall[] }>("/admin/halls"),
  setHallApproval: (hallId: number, is_active: boolean) =>
    request<{ hall: Hall }>(`/admin/halls/${hallId}/approval`, {
      method: "POST",
      body: JSON.stringify({ is_active }),
    }),
};
