import { useState } from "react";
import { Mic, Sparkles, X } from "lucide-react";

const DEFAULT_AGENT_ID = "agent_8301matxxv8pekbbdqt5hk8dqc4m";
const AGENT_ID = (import.meta.env.VITE_ELEVENLABS_AGENT_ID || DEFAULT_AGENT_ID).trim();

export function ElevenLabsWidget() {
  const [open, setOpen] = useState(false);

  return (
    <div className="fixed bottom-4 right-4 z-40 flex flex-col items-end gap-3 sm:bottom-6 sm:right-6">
      {open && (
        <div
          role="dialog"
          aria-label="VenueNest AI Receptionist"
          className="flex w-[calc(100vw-2rem)] max-w-[380px] flex-col overflow-hidden rounded-2xl border border-[#C6A46A]/40 bg-[#FAF8F3] shadow-2xl"
        >
          <div className="flex items-center justify-between bg-[#14243A] px-4 py-3 text-[#FAF8F3]">
            <div className="flex items-center gap-2.5">
              <div className="flex h-8 w-8 items-center justify-center rounded-full bg-[#C6A46A]/20 text-[#C6A46A]">
                <Sparkles className="h-4 w-4" />
              </div>
              <div>
                <p className="font-serif text-sm font-semibold tracking-wide">
                  VenueNest AI Receptionist
                </p>
                <p className="text-[11px] text-[#C6A46A]">
                  Voice &amp; chat venue concierge
                </p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => setOpen(false)}
              aria-label="Close VenueNest AI"
              className="rounded-lg p-1.5 text-[#FAF8F3]/80 transition hover:bg-white/10 hover:text-white"
            >
              <X className="h-4 w-4" />
            </button>
          </div>

          <div className="flex min-h-[160px] flex-col items-center justify-center gap-3 p-4 text-center">
            <p className="text-xs leading-relaxed text-[#202936]/80">
              Ask about venue availability, capacities, pricing, or event types.
            </p>
            <div className="w-full flex justify-center">
              <elevenlabs-convai agent-id={AGENT_ID} />
            </div>
          </div>
        </div>
      )}

      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        className="flex items-center gap-2.5 rounded-full border border-[#C6A46A]/50 bg-[#14243A] px-4 py-3 text-xs font-semibold text-[#FAF8F3] shadow-xl transition hover:border-[#C6A46A] hover:bg-[#1c3250] sm:px-5 sm:text-sm"
      >
        <Mic className="h-4 w-4 text-[#C6A46A]" />
        <span>{open ? "Close VenueNest AI" : "Talk to VenueNest AI"}</span>
      </button>
    </div>
  );
}
