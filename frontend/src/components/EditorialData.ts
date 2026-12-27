export const HERO_IMAGE =
  "https://images.unsplash.com/photo-1519167758481-83f550bb49b3?auto=format&fit=crop&w=2000&q=80";

export const STORY_IMAGE =
  "https://images.unsplash.com/photo-1511795409834-ef04bbd61622?auto=format&fit=crop&w=1400&q=80";

export const FALLBACK_HALL_IMAGES = [
  "https://images.unsplash.com/photo-1519167758481-83f550bb49b3?auto=format&fit=crop&w=1200&q=80",
  "https://images.unsplash.com/photo-1464366400600-7168b8af9bc3?auto=format&fit=crop&w=1200&q=80",
  "https://images.unsplash.com/photo-1505236858219-8359eb29e329?auto=format&fit=crop&w=1200&q=80",
  "https://images.unsplash.com/photo-1540575467063-178a50c2df87?auto=format&fit=crop&w=1200&q=80",
];

export function getHallImage(imageUrl: string | null | undefined, index: number): string {
  if (imageUrl && imageUrl.trim()) return imageUrl;
  return FALLBACK_HALL_IMAGES[index % FALLBACK_HALL_IMAGES.length];
}

export const PROCESS_STEPS = [
  {
    index: "01",
    title: "Discover & Draft",
    description:
      "Speak naturally with our ElevenLabs voice assistant or filter live hall records by city, date, capacity, budget, and facilities. Save a non-confirmed draft in seconds.",
  },
  {
    index: "02",
    title: "Authenticate & Verify OTP",
    description:
      "Sign in to convert your draft. Confirm mobile ownership using a 6-digit HMAC-hashed SMS OTP with 5-minute expiry, attempt limits, and resend cooldown.",
  },
  {
    index: "03",
    title: "Documents & Backend Payment",
    description:
      "Upload ID proofs or permits for OCR extraction and manual review where needed. Payments are verified on the server using cryptographic HMAC signatures.",
  },
  {
    index: "04",
    title: "Owner Approval & Confirm",
    description:
      "Database transactions prevent overlapping slots. Once required owner approval and all verification gates pass, your booking is formally confirmed.",
  },
];

export const EVENT_CATEGORIES = [
  { label: "Weddings", value: "wedding", meta: "Grand halls & dining lawns" },
  { label: "Receptions", value: "reception", meta: "Evening stages & acoustics" },
  { label: "Conferences", value: "conference", meta: "Projectors, seating & power" },
  { label: "Cultural Galas", value: "cultural", meta: "Auditoriums & lighting rigs" },
  { label: "Engagements", value: "engagement", meta: "Intimate pavilions & decor" },
  { label: "Workshops", value: "workshop", meta: "Modular daylight spaces" },
];

export const WHY_PLATFORM = [
  {
    code: "TX-LOCK",
    title: "Zero Double-Bookings",
    description:
      "Every booking transition runs inside a database transaction checking overlapping time windows before confirming.",
  },
  {
    code: "OTP-SEP",
    title: "Purpose-Isolated OTP",
    description:
      "Booking confirmation and document verification use separate hashed 6-digit OTPs—and OTP never impersonates document authenticity.",
  },
  {
    code: "OCR-REV",
    title: "OCR + Manual Fallback",
    description:
      "Uploaded permits and ID proofs pass through Tesseract OCR; low-confidence or PDF files automatically route to human review.",
  },
  {
    code: "AI-SAFE",
    title: "Guarded Voice Assistant",
    description:
      "Our ElevenLabs assistant searches real Flask APIs and creates booking drafts only. It can never confirm a booking anonymously.",
  },
];

export const TESTIMONIALS = [
  {
    quote:
      "We compared three auditoriums by voice in two minutes, received an exact tax-inclusive draft, and finalized only after our committee reviewed the permit.",
    author: "Ananya Deshmukh",
    role: "Cultural Secretary, Bengaluru",
  },
  {
    quote:
      "No surprise fees and zero double-booking anxiety. The owner approval step gave both our family and the venue complete clarity before payment.",
    author: "Rohan Kulkarni",
    role: "Wedding Host",
  },
  {
    quote:
      "Having separate mobile OTP and document review workflows meant our civic hall finally digitized bookings without compromising compliance.",
    author: "Meera Nair",
    role: "Venue Operations Lead",
  },
];

export const FAQS = [
  {
    q: "Does creating a booking draft via the ElevenLabs voice assistant confirm my hall?",
    a: "No. Drafts are strictly non-confirmed holds for pricing and scheduling clarity. Final confirmation requires an authenticated customer session, SMS OTP verification, backend payment verification, and owner approval where required.",
  },
  {
    q: "What does the 6-digit SMS OTP verify?",
    a: "OTP verifies mobile number ownership only—never document authenticity. Booking confirmation and document verification use separate OTP purposes, each hashed securely with a 5-minute expiry, attempt limit, and resend cooldown.",
  },
  {
    q: "How are uploaded ID proofs and event permits verified?",
    a: "Files are validated by type and size, stored under UUID filenames, and analyzed with OCR. Any PDF or low-confidence scan is routed automatically to manual review by an administrator or authorized hall owner.",
  },
  {
    q: "How are hall prices calculated?",
    a: "All totals are computed on the Flask backend from live MySQL/database records—choosing hourly or full-day pricing based on duration, plus optional facilities, cleaning fee, tax percentage, and refundable security deposit.",
  },
  {
    q: "Can two customers accidentally book the same slot?",
    a: "No. Availability checks and booking confirmations execute inside database transactions with row-level locking on MySQL to reject overlapping confirmed or pending-approval time windows.",
  },
];
