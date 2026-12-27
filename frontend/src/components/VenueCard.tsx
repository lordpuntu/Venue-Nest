import { MapPin, Star, Users } from "lucide-react";
import type { Hall } from "../types";
import { resolveVenueImage } from "./venuenestData";

interface VenueCardProps {
  hall: Hall;
  index: number;
  layout?: "grid" | "list";
  onViewDetails: (hall: Hall) => void;
}

export function VenueCard({ hall, index, layout = "grid", onViewDetails }: VenueCardProps) {
  const image = resolveVenueImage(hall.image_url, index);

  return (
    <article
      className={`group overflow-hidden rounded-2xl border border-[#14243A]/10 bg-white shadow-sm transition-all duration-300 hover:-translate-y-1 hover:shadow-lg ${
        layout === "list" ? "flex flex-col sm:flex-row" : "flex flex-col"
      }`}
    >
      <div
        className={`relative overflow-hidden bg-[#14243A]/5 ${
          layout === "list" ? "h-56 shrink-0 sm:h-auto sm:w-72" : "aspect-[16/10]"
        }`}
      >
        <img
          src={image}
          alt={hall.name}
          loading="lazy"
          className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-105"
        />
        {hall.is_demo && (
          <span className="absolute left-3 top-3 rounded-full bg-[#14243A]/90 px-2.5 py-1 text-[10px] font-semibold tracking-wide text-[#FAF8F3] backdrop-blur-sm">
            Sample Venue – Demonstration Data
          </span>
        )}
      </div>

      <div className="flex flex-1 flex-col justify-between p-5">
        <div>
          <div className="flex items-start justify-between gap-2">
            <h3 className="font-serif text-xl font-semibold text-[#14243A]">{hall.name}</h3>
            {hall.average_rating != null ? (
              <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-[#C6A46A]/15 px-2 py-0.5 text-xs font-semibold text-[#14243A]">
                <Star className="h-3.5 w-3.5 fill-[#C6A46A] text-[#C6A46A]" />
                {hall.average_rating}
              </span>
            ) : (
              <span className="shrink-0 rounded-full bg-[#FAF8F3] px-2 py-0.5 text-[11px] text-[#667085]">
                New
              </span>
            )}
          </div>

          <p className="mt-1.5 flex items-center gap-1.5 text-xs text-[#667085]">
            <MapPin className="h-3.5 w-3.5 text-[#C6A46A]" />
            {hall.locality}, {hall.city}
          </p>
          <p className="mt-1 flex items-center gap-1.5 text-xs text-[#667085]">
            <Users className="h-3.5 w-3.5 text-[#C6A46A]" />
            Capacity: {hall.capacity} guests
          </p>

          <div className="mt-3 flex flex-wrap gap-1.5">
            {hall.facilities.slice(0, 4).map((fac) => (
              <span
                key={fac.id}
                className="rounded-md bg-[#FAF8F3] px-2 py-1 text-[11px] font-medium text-[#202936]"
              >
                {fac.name}
              </span>
            ))}
          </div>
        </div>

        <div className="mt-5 flex items-center justify-between border-t border-[#14243A]/10 pt-4">
          <div>
            <p className="text-[11px] uppercase tracking-wider text-[#667085]">Per Day</p>
            <p className="text-lg font-bold text-[#14243A]">
              ₹{hall.full_day_rate.toLocaleString()}
            </p>
          </div>
          <button
            type="button"
            onClick={() => onViewDetails(hall)}
            className="rounded-xl bg-[#14243A] px-4 py-2.5 text-xs font-semibold text-white transition hover:bg-[#C6A46A] hover:text-[#14243A]"
          >
            View Details
          </button>
        </div>
      </div>
    </article>
  );
}
