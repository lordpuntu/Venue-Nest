export interface User {
  id: number;
  full_name: string;
  email: string;
  phone: string;
  role: "customer" | "owner" | "admin";
  mobile_verified: boolean;
}

export interface HallFacility {
  id: number;
  name: string;
  category: string;
  extra_charge: number;
  is_available: boolean;
}

export interface Hall {
  id: number;
  owner_id: number;
  name: string;
  slug: string;
  description?: string;
  owner_business_name?: string;
  city: string;
  locality: string;
  address: string;
  event_types: string[];
  capacity: number;
  hourly_rate: number;
  full_day_rate: number;
  security_deposit: number;
  cleaning_fee: number;
  tax_rate_percent: number;
  requires_owner_approval: boolean;
  is_active: boolean;
  is_demo?: boolean;
  operating_hours?: string;
  rules_policies?: string | null;
  average_rating?: number | null;
  review_count?: number;
  image_url?: string | null;
  facilities: HallFacility[];
  available_for_slot?: boolean;
  distance_km?: number | null;
  match_type?: string;
  distance_verified?: boolean;
}

export interface BookingQuote {
  hall_id: number;
  hall_name: string;
  pricing_mode: "hourly" | "full_day";
  duration_hours: number;
  base_charge: number;
  facility_total: number;
  cleaning_fee: number;
  subtotal_amount: number;
  tax_rate_percent: number;
  tax_amount: number;
  deposit_amount: number;
  total_amount: number;
}

export interface BookingDraft {
  id: number;
  draft_code: string;
  hall_id: number;
  hall_name: string;
  hall_location?: string | null;
  hall_image_url?: string | null;
  event_type: string;
  event_date: string;
  start_time: string;
  end_time: string;
  guest_count: number;
  budget: number | null;
  quoted_total: number;
  status: string;
  is_confirmed: boolean;
  confirmation_notice: string;
  source: string;
}

export interface Booking {
  id: number;
  booking_code: string;
  user_id?: number;
  customer_name?: string | null;
  customer_email?: string | null;
  customer_phone?: string | null;
  hall_id: number;
  hall_name: string;
  hall_location?: string | null;
  hall_image_url?: string | null;
  event_type: string;
  event_date: string;
  start_time: string;
  end_time: string;
  guest_count: number;
  total_amount: number;
  booking_otp_verified: boolean;
  document_otp_verified: boolean;
  payment_verified: boolean;
  owner_approval_status: string;
  status: string;
  payment_deadline?: string | null;
  expired_at?: string | null;
  confirmed_at: string | null;
}

export interface PaymentRecord {
  id: number;
  booking_id: number;
  provider: string;
  provider_order_id: string;
  provider_payment_id: string | null;
  amount: number;
  currency: string;
  status: string;
  signature_verified: boolean;
  verified_at: string | null;
  created_at: string | null;
}

export interface ReviewItem {
  id: number;
  hall_id: number;
  booking_id: number;
  author_name: string;
  rating: number;
  comment: string;
  moderation_status: string;
  created_at: string | null;
}

export interface NotificationItem {
  id: number;
  channel: string;
  title: string;
  message: string;
  category: string;
  is_read: boolean;
  created_at: string | null;
}

export interface UploadedDocument {
  id: number;
  booking_id: number | null;
  document_type: string;
  original_filename: string;
  ocr_confidence: number | null;
  ocr_engine: string | null;
  verification_status: string;
  review_notes: string | null;
}

export type AppView =
  | "home"
  | "explore"
  | "venue-detail"
  | "about"
  | "contact"
  | "customer-dashboard"
  | "owner-dashboard"
  | "admin-dashboard"
  | "privacy"
  | "terms"
  | "cancellation";
