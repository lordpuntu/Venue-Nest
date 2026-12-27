import { useState } from "react";
import { MessageSquare, Mic, Send, ShieldAlert, X } from "lucide-react";
import { api } from "../api";
import type { Hall } from "../types";

interface Message {
  role: "assistant" | "user";
  text: string;
}

interface ElevenLabsWidgetProps {
  onSelectHall: (hall: Hall) => void;
}

const AGENT_ID = (import.meta.env.VITE_ELEVENLABS_AGENT_ID || "").trim();
const IS_CONFIGURED =
  Boolean(AGENT_ID) && AGENT_ID !== "your-public-elevenlabs-agent-id";

export function ElevenLabsWidget({ onSelectHall }: ElevenLabsWidgetProps) {
  const [open, setOpen] = useState(false);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [matchedHalls, setMatchedHalls] = useState<Hall[]>([]);
  const [context, setContext] = useState<Record<string, unknown>>({});
  const [messages, setMessages] = useState<Message[]>([
    {
      role: "assistant",
      text: "Welcome to VenueNest! Ask me for a hall by city, event type, or guest count — for example: \"I need a wedding hall in Bengaluru for 500 people.\" I search live backend venue records and never invent availability or prices.",
    },
  ]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const text = input.trim();
    if (!text || busy) return;
    setMessages((p) => [...p, { role: "user", text }]);
    setInput("");
    setBusy(true);

    try {
      const isNearMe = /\bnear\s+me\b|\baround\s+me\b|\bclose\s+to\s+me\b/i.test(text);
      let lat: number | undefined;
      let lng: number | undefined;

      if (isNearMe) {
        if (!navigator.geolocation) {
          setMessages((p) => [
            ...p,
            {
              role: "assistant",
              text: "Location access is not available in this browser, so distance could not be verified. Please mention a locality or city.",
            },
          ]);
          return;
        }
        try {
          const pos = await new Promise<GeolocationPosition>((resolve, reject) =>
            navigator.geolocation.getCurrentPosition(resolve, reject, { timeout: 6000 })
          );
          lat = pos.coords.latitude;
          lng = pos.coords.longitude;
        } catch {
          setMessages((p) => [
            ...p,
            {
              role: "assistant",
              text: "Could not access your current location. Distance could not be verified. Please type a locality or city name.",
            },
          ]);
          return;
        }
      }

      const res = await api.assistantQuery({ query: text, context, lat, lng });
      setContext(res.context || {});
      setMatchedHalls(res.halls);
      setMessages((p) => [...p, { role: "assistant", text: res.reply }]);
    } catch (err) {
      setMessages((p) => [
        ...p,
        {
          role: "assistant",
          text:
            err instanceof Error
              ? `Could not reach the backend API: ${err.message}`
              : "Backend venue search is currently unavailable.",
        },
      ]);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="fixed bottom-4 right-4 z-40 flex flex-col items-end gap-2 sm:bottom-6 sm:right-6">
      {open && (
        <div
          role="dialog"
          aria-label="VenueNest AI Booking Assistant"
          className="flex h-[460px] w-[350px] max-w-[92vw] flex-col overflow-hidden rounded-2xl border border-[#14243A]/15 bg-white shadow-2xl"
        >
          <div className="flex items-center justify-between bg-[#14243A] px-4 py-3 text-white">
            <div>
              <p className="font-serif text-sm font-semibold">VenueNest Assistant</p>
              <p className="text-[10px] text-[#C6A46A]">
                {IS_CONFIGURED ? "Live API + ElevenLabs Ready" : "Demo API Search Mode"}
              </p>
            </div>
            <button onClick={() => setOpen(false)} className="rounded p-1 hover:bg-white/10">
              <X className="h-4 w-4" />
            </button>
          </div>

          <div className="flex items-center gap-2 border-b border-amber-200 bg-amber-50 px-3 py-1.5 text-[11px] text-amber-800">
            <ShieldAlert className="h-3.5 w-3.5 shrink-0" />
            <span>Drafts only — bookings confirm after backend verification.</span>
          </div>

          <div className="flex-1 space-y-3 overflow-y-auto p-3 text-xs">
            {messages.map((m, idx) => (
              <div
                key={idx}
                className={`rounded-xl px-3 py-2 leading-relaxed ${
                  m.role === "user"
                    ? "ml-8 bg-[#14243A] text-white"
                    : "mr-6 bg-[#FAF8F3] text-[#202936]"
                }`}
              >
                {m.text}
              </div>
            ))}
            {matchedHalls.slice(0, 3).map((h) => (
              <button
                key={h.id}
                onClick={() => {
                  onSelectHall(h);
                  setOpen(false);
                }}
                className="flex w-full items-center gap-2.5 rounded-xl border border-[#C6A46A]/40 bg-[#FAF8F3] p-2 text-left transition hover:bg-white"
              >
                {h.image_url && (
                  <img
                    src={h.image_url}
                    alt={h.name}
                    loading="lazy"
                    className="h-12 w-12 shrink-0 rounded-lg object-cover"
                  />
                )}
                <div className="min-w-0">
                  <p className="truncate font-semibold text-[#14243A]">{h.name}</p>
                  <p className="text-[11px] text-[#667085]">
                    {h.locality}, {h.city} •{" "}
                    {h.distance_km != null
                      ? `${h.distance_km} km`
                      : "distance unverified"}{" "}
                    • {h.capacity} guests • ₹{h.full_day_rate.toLocaleString()}/day
                  </p>
                </div>
              </button>
            ))}
          </div>

          <form onSubmit={handleSubmit} className="flex gap-2 border-t border-[#14243A]/10 p-2.5">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask for a hall, guests, city..."
              className="flex-1 rounded-lg border border-[#14243A]/15 px-3 py-2 text-xs focus:border-[#C6A46A] focus:outline-none"
            />
            <button
              type="submit"
              disabled={busy}
              className="rounded-lg bg-[#14243A] px-3 py-2 text-white hover:bg-[#C6A46A] hover:text-[#14243A]"
              aria-label="Send message"
            >
              <Send className="h-3.5 w-3.5" />
            </button>
          </form>
        </div>
      )}

      <button
        onClick={() => setOpen((v) => !v)}
        className="flex items-center gap-2 rounded-full bg-[#14243A] px-4 py-2.5 text-xs font-semibold text-white shadow-xl transition hover:bg-[#C6A46A] hover:text-[#14243A]"
      >
        <MessageSquare className="h-4 w-4" />
        <span>{open ? "Close Assistant" : "AI Booking Assistant"}</span>
      </button>

      {IS_CONFIGURED ? (
        <elevenlabs-convai agent-id={AGENT_ID} />
      ) : (
        <div
          className="flex items-center gap-1.5 rounded-full border border-[#14243A]/15 bg-white px-3 py-1.5 text-[10px] font-medium text-[#667085] shadow-md"
          title="Set VITE_ELEVENLABS_AGENT_ID in frontend/.env to enable ElevenLabs voice."
        >
          <Mic className="h-3.5 w-3.5 text-[#C6A46A]" />
          <span>Voice demo mode (configure Agent ID)</span>
        </div>
      )}
    </div>
  );
}
