import { useMemo, useState } from "react";
import { LayoutGrid, List, Search, SlidersHorizontal } from "lucide-react";
import type { Hall } from "../types";
import { VenueCard } from "./VenueCard";

interface ExploreVenuesViewProps {
  halls: Hall[];
  loading: boolean;
  initialEventType?: string;
  initialLocation?: string;
  initialGuests?: string;
  onViewDetails: (hall: Hall) => void;
}

const FACILITY_FILTERS = ["Air Conditioning", "Parking", "Catering", "Kitchen", "Stage"];
const ITEMS_PER_PAGE = 6;

export function ExploreVenuesView({
  halls,
  loading,
  initialEventType = "",
  initialLocation = "",
  initialGuests = "",
  onViewDetails,
}: ExploreVenuesViewProps) {
  const [searchQuery, setSearchQuery] = useState(initialLocation);
  const [cityFilter, setCityFilter] = useState("");
  const [areaFilter, setAreaFilter] = useState("");
  const [venueType, setVenueType] = useState(initialEventType);
  const [minGuests, setMinGuests] = useState(initialGuests);
  const [maxPrice, setMaxPrice] = useState("");
  const [selectedFacilities, setSelectedFacilities] = useState<string[]>([]);
  const [sortBy, setSortBy] = useState<"price_asc" | "price_desc" | "capacity_desc">("price_asc");
  const [layout, setLayout] = useState<"grid" | "list">("grid");
  const [page, setPage] = useState(1);

  const cities = useMemo(() => Array.from(new Set(halls.map((h) => h.city))).sort(), [halls]);
  const areas = useMemo(() => Array.from(new Set(halls.map((h) => h.locality))).sort(), [halls]);

  function toggleFacility(name: string) {
    setPage(1);
    setSelectedFacilities((prev) =>
      prev.includes(name) ? prev.filter((f) => f !== name) : [...prev, name]
    );
  }

  function clearFilters() {
    setSearchQuery("");
    setCityFilter("");
    setAreaFilter("");
    setVenueType("");
    setMinGuests("");
    setMaxPrice("");
    setSelectedFacilities([]);
    setPage(1);
  }

  const filtered = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    const minCap = Number(minGuests) || 0;
    const priceCap = Number(maxPrice) || Infinity;

    const list = halls.filter((h) => {
      if (
        q &&
        !h.name.toLowerCase().includes(q) &&
        !h.locality.toLowerCase().includes(q) &&
        !h.city.toLowerCase().includes(q)
      ) {
        return false;
      }
      if (cityFilter && h.city !== cityFilter) return false;
      if (areaFilter && h.locality !== areaFilter) return false;
      if (venueType && !h.event_types.map((t) => t.toLowerCase()).includes(venueType.toLowerCase())) {
        return false;
      }
      if (h.capacity < minCap) return false;
      if (h.full_day_rate > priceCap) return false;
      if (selectedFacilities.length > 0) {
        const names = h.facilities.map((f) => f.name.toLowerCase());
        const ok = selectedFacilities.every((req) =>
          names.some((n) => n.includes(req.toLowerCase()))
        );
        if (!ok) return false;
      }
      return true;
    });

    return [...list].sort((a, b) => {
      if (sortBy === "price_asc") return a.full_day_rate - b.full_day_rate;
      if (sortBy === "price_desc") return b.full_day_rate - a.full_day_rate;
      return b.capacity - a.capacity;
    });
  }, [halls, searchQuery, cityFilter, areaFilter, venueType, minGuests, maxPrice, selectedFacilities, sortBy]);

  const totalPages = Math.max(1, Math.ceil(filtered.length / ITEMS_PER_PAGE));
  const paged = filtered.slice((page - 1) * ITEMS_PER_PAGE, page * ITEMS_PER_PAGE);

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="mb-8 flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <p className="text-xs font-semibold uppercase tracking-widest text-[#C6A46A]">
            Explore Venues
          </p>
          <h1 className="mt-1 font-serif text-3xl font-bold text-[#14243A] sm:text-4xl">
            Discover Community Halls & Event Spaces
          </h1>
        </div>
        <div className="flex items-center gap-2">
          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value as typeof sortBy)}
            className="rounded-xl border border-[#14243A]/15 bg-white px-3 py-2 text-xs font-medium text-[#202936]"
          >
            <option value="price_asc">Price: Low to High</option>
            <option value="price_desc">Price: High to Low</option>
            <option value="capacity_desc">Capacity: Largest First</option>
          </select>
          <button
            type="button"
            onClick={() => setLayout("grid")}
            aria-label="Grid view"
            className={`rounded-lg border p-2 ${
              layout === "grid"
                ? "border-[#14243A] bg-[#14243A] text-white"
                : "border-[#14243A]/15 bg-white text-[#667085]"
            }`}
          >
            <LayoutGrid className="h-4 w-4" />
          </button>
          <button
            type="button"
            onClick={() => setLayout("list")}
            aria-label="List view"
            className={`rounded-lg border p-2 ${
              layout === "list"
                ? "border-[#14243A] bg-[#14243A] text-white"
                : "border-[#14243A]/15 bg-white text-[#667085]"
            }`}
          >
            <List className="h-4 w-4" />
          </button>
        </div>
      </div>

      {/* Filters */}
      <div className="mb-8 rounded-2xl border border-[#14243A]/10 bg-white p-5 shadow-sm">
        <div className="mb-4 flex items-center justify-between">
          <span className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-[#14243A]">
            <SlidersHorizontal className="h-4 w-4 text-[#C6A46A]" /> Filters
          </span>
          <button
            type="button"
            onClick={clearFilters}
            className="text-xs font-medium text-[#C6A46A] hover:underline"
          >
            Clear Filters
          </button>
        </div>

        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
          <div className="relative lg:col-span-2">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-[#667085]" />
            <input
              type="text"
              placeholder="Search venue name or area..."
              value={searchQuery}
              onChange={(e) => {
                setSearchQuery(e.target.value);
                setPage(1);
              }}
              className="w-full rounded-xl border border-[#14243A]/15 py-2 pl-9 pr-3 text-sm focus:border-[#C6A46A] focus:outline-none"
            />
          </div>
          <select
            value={cityFilter}
            onChange={(e) => {
              setCityFilter(e.target.value);
              setPage(1);
            }}
            className="rounded-xl border border-[#14243A]/15 bg-white px-3 py-2 text-sm"
          >
            <option value="">All Cities</option>
            {cities.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
          <select
            value={areaFilter}
            onChange={(e) => {
              setAreaFilter(e.target.value);
              setPage(1);
            }}
            className="rounded-xl border border-[#14243A]/15 bg-white px-3 py-2 text-sm"
          >
            <option value="">All Areas</option>
            {areas.map((a) => (
              <option key={a} value={a}>
                {a}
              </option>
            ))}
          </select>
          <select
            value={venueType}
            onChange={(e) => {
              setVenueType(e.target.value);
              setPage(1);
            }}
            className="rounded-xl border border-[#14243A]/15 bg-white px-3 py-2 text-sm"
          >
            <option value="">All Types</option>
            <option value="wedding">Wedding Hall</option>
            <option value="community">Community Hall</option>
            <option value="banquet">Banquet Hall</option>
            <option value="conference">Conference Hall</option>
            <option value="birthday">Birthday Party</option>
            <option value="corporate">Corporate Event</option>
            <option value="auditorium">Auditorium</option>
            <option value="function">Function Hall</option>
          </select>
          <div className="grid grid-cols-2 gap-2">
            <input
              type="number"
              min={0}
              placeholder="Min pax"
              value={minGuests}
              onChange={(e) => {
                setMinGuests(e.target.value);
                setPage(1);
              }}
              className="rounded-xl border border-[#14243A]/15 px-2.5 py-2 text-sm"
            />
            <input
              type="number"
              min={0}
              placeholder="Max ₹"
              value={maxPrice}
              onChange={(e) => {
                setMaxPrice(e.target.value);
                setPage(1);
              }}
              className="rounded-xl border border-[#14243A]/15 px-2.5 py-2 text-sm"
            />
          </div>
        </div>

        <div className="mt-4 flex flex-wrap items-center gap-2">
          <span className="text-xs font-medium text-[#667085]">Facilities:</span>
          {FACILITY_FILTERS.map((fac) => {
            const active = selectedFacilities.includes(fac);
            return (
              <button
                key={fac}
                type="button"
                onClick={() => toggleFacility(fac)}
                className={`rounded-full px-3 py-1 text-xs font-medium transition ${
                  active
                    ? "bg-[#14243A] text-white"
                    : "border border-[#14243A]/15 bg-[#FAF8F3] text-[#202936] hover:border-[#C6A46A]"
                }`}
              >
                {fac}
              </button>
            );
          })}
        </div>
      </div>

      {/* Results */}
      {loading ? (
        <p className="py-12 text-center text-sm text-[#667085]">Loading venues from backend...</p>
      ) : paged.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-[#14243A]/20 bg-white p-12 text-center">
          <p className="font-serif text-xl text-[#14243A]">No venues match your filters</p>
          <p className="mt-1 text-sm text-[#667085]">Try adjusting your price, area, or facilities.</p>
          <button
            onClick={clearFilters}
            className="mt-4 rounded-xl bg-[#14243A] px-4 py-2 text-xs font-semibold text-white"
          >
            Reset Filters
          </button>
        </div>
      ) : (
        <div
          className={
            layout === "grid" ? "grid gap-6 sm:grid-cols-2 lg:grid-cols-3" : "flex flex-col gap-5"
          }
        >
          {paged.map((hall, idx) => (
            <VenueCard
              key={hall.id}
              hall={hall}
              index={idx}
              layout={layout}
              onViewDetails={onViewDetails}
            />
          ))}
        </div>
      )}

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="mt-10 flex items-center justify-center gap-2">
          {Array.from({ length: totalPages }, (_, i) => i + 1).map((p) => (
            <button
              key={p}
              onClick={() => setPage(p)}
              className={`h-9 w-9 rounded-lg text-xs font-semibold ${
                p === page
                  ? "bg-[#14243A] text-white"
                  : "border border-[#14243A]/15 bg-white text-[#202936]"
              }`}
            >
              {p}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
