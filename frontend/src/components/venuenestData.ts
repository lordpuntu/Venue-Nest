export const HERO_BG_IMAGE =
  "https://images.unsplash.com/photo-1519167758481-83f550bb49b3?auto=format&fit=crop&w=2000&q=80";

export const FALLBACK_VENUE_IMAGES = [
  "https://images.unsplash.com/photo-1519167758481-83f550bb49b3?auto=format&fit=crop&w=1200&q=80",
  "https://images.unsplash.com/photo-1540575467063-178a50c2df87?auto=format&fit=crop&w=1200&q=80",
  "https://images.unsplash.com/photo-1464366400600-7168b8af9bc3?auto=format&fit=crop&w=1200&q=80",
  "https://images.unsplash.com/photo-1511795409834-ef04bbd61622?auto=format&fit=crop&w=1200&q=80",
  "https://images.unsplash.com/photo-1505236858219-8359eb29e329?auto=format&fit=crop&w=1200&q=80",
  "https://images.unsplash.com/photo-1517457373958-b7bdd4587205?auto=format&fit=crop&w=1200&q=80",
];

export function resolveVenueImage(imageUrl: string | null | undefined, index: number): string {
  if (imageUrl && imageUrl.trim()) return imageUrl;
  return FALLBACK_VENUE_IMAGES[index % FALLBACK_VENUE_IMAGES.length];
}

export const VENUE_CATEGORIES = [
  {
    label: "Wedding Halls",
    value: "wedding",
    image: "https://images.unsplash.com/photo-1519167758481-83f550bb49b3?auto=format&fit=crop&w=800&q=80",
  },
  {
    label: "Community Halls",
    value: "community",
    image: "https://images.unsplash.com/photo-1464366400600-7168b8af9bc3?auto=format&fit=crop&w=800&q=80",
  },
  {
    label: "Banquet Halls",
    value: "banquet",
    image: "https://images.unsplash.com/photo-1511795409834-ef04bbd61622?auto=format&fit=crop&w=800&q=80",
  },
  {
    label: "Conference Halls",
    value: "conference",
    image: "https://images.unsplash.com/photo-1540575467063-178a50c2df87?auto=format&fit=crop&w=800&q=80",
  },
  {
    label: "Birthday Party Venues",
    value: "birthday",
    image: "https://images.unsplash.com/photo-1530103862676-de8c9debad1d?auto=format&fit=crop&w=800&q=80",
  },
  {
    label: "Corporate Event Spaces",
    value: "corporate",
    image: "https://images.unsplash.com/photo-1505373877841-8d25f7d46678?auto=format&fit=crop&w=800&q=80",
  },
  {
    label: "Auditorium",
    value: "auditorium",
    image: "https://images.unsplash.com/photo-1517457373958-b7bdd4587205?auto=format&fit=crop&w=800&q=80",
  },
  {
    label: "Function Halls",
    value: "function",
    image: "https://images.unsplash.com/photo-1505236858219-8359eb29e329?auto=format&fit=crop&w=800&q=80",
  },
];

export const HOW_IT_WORKS = [
  {
    step: "01",
    title: "Discover",
    description: "Find venues according to your event type, location, budget, and guest requirements.",
  },
  {
    step: "02",
    title: "Compare",
    description: "Compare transparent pricing breakdowns, capacities, ratings, and available facilities.",
  },
  {
    step: "03",
    title: "Book",
    description: "Select dates and time slots, verify mobile OTP, and submit booking details securely.",
  },
  {
    step: "04",
    title: "Celebrate",
    description: "Receive backend-verified confirmation and host a memorable gathering.",
  },
];

export const VENUE_FAQS = [
  {
    q: "Are the listed Bengaluru venues real businesses?",
    a: "Listings displaying the 'Sample Venue – Demonstration Data' badge are fictional demonstration records created for testing and previewing VenueNest.",
  },
  {
    q: "Does the AI booking assistant confirm my booking?",
    a: "No. The assistant searches live database records and prepares booking drafts only. Confirmation requires an authenticated account, OTP verification, backend payment verification, and owner approval where required.",
  },
  {
    q: "How are payments secured?",
    a: "VenueNest is ready for Razorpay test-mode integration. Payment orders are generated on the backend, and signatures are cryptographically verified before updating booking status.",
  },
  {
    q: "Can two events accidentally book the same date and time?",
    a: "No. Our backend validates time-slot overlap inside database transactions to prevent double bookings.",
  },
  {
    q: "Who can submit a venue review?",
    a: "Only authenticated customers with eligible confirmed or completed bookings can post ratings and reviews.",
  },
];
