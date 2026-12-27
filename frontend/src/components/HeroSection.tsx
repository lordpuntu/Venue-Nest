import { useEffect, useRef } from "react";
import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { ArrowDownRight } from "lucide-react";
import { HERO_IMAGE } from "./EditorialData";

gsap.registerPlugin(ScrollTrigger);

interface HeroSectionProps {
  onExplore: () => void;
}

export function HeroSection({ onExplore }: HeroSectionProps) {
  const rootRef = useRef<HTMLElement>(null);
  const bgRef = useRef<HTMLImageElement>(null);

  useEffect(() => {
    const prefersReduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (prefersReduced || !rootRef.current) return;

    const ctx = gsap.context(() => {
      gsap.from(".hero-reveal", {
        y: 64,
        opacity: 0,
        duration: 1.05,
        stagger: 0.12,
        ease: "power4.out",
      });

      if (bgRef.current) {
        gsap.to(bgRef.current, {
          yPercent: 16,
          scale: 1.08,
          ease: "none",
          scrollTrigger: {
            trigger: rootRef.current,
            start: "top top",
            end: "bottom top",
            scrub: true,
          },
        });
      }
    }, rootRef);

    return () => ctx.revert();
  }, []);

  return (
    <section
      id="top"
      ref={rootRef}
      className="relative flex min-h-screen w-full items-end overflow-hidden bg-obsidian pb-14 pt-28 sm:pb-20"
    >
      <img
        ref={bgRef}
        src={HERO_IMAGE}
        alt="Grand architectural community hall prepared for an evening event"
        className="absolute inset-0 h-full w-full object-cover opacity-45 will-change-transform"
        loading="eager"
      />
      <div className="pointer-events-none absolute inset-0 bg-gradient-to-t from-obsidian via-obsidian/65 to-obsidian/30" />

      <div className="relative z-10 mx-auto w-full max-w-[1440px] px-5 sm:px-10">
        <div className="hero-reveal mb-6 flex items-center gap-3 font-mono text-[11px] uppercase tracking-[0.24em] text-brass">
          <span className="h-px w-10 bg-brass/70" />
          <span>Curated Civic & Event Spaces • Voice-First Discovery</span>
        </div>

        <h1 className="hero-reveal max-w-6xl text-[clamp(3.1rem,8.8vw,8.6rem)] font-medium leading-[0.94] tracking-[-0.04em] text-bone">
          Spaces for <span className="font-serif italic font-normal text-brass">gathering</span>
          <br />
          without friction.
        </h1>

        <div className="hero-reveal mt-10 grid gap-8 border-t hairline pt-7 sm:grid-cols-12 sm:items-end">
          <p className="max-w-lg text-sm leading-relaxed text-stone sm:col-span-6 sm:text-base">
            Explore real-time community hall availability, speak with our ElevenLabs English voice
            assistant to prepare booking drafts, and confirm with SMS OTP, document review, and
            backend-verified payments.
          </p>

          <div className="flex flex-wrap items-center gap-4 sm:col-span-6 sm:justify-end">
            <button
              onClick={onExplore}
              className="group inline-flex items-center gap-2 rounded-full bg-bone px-6 py-3.5 text-xs font-semibold uppercase tracking-[0.16em] text-obsidian transition hover:bg-brass"
            >
              Discover Halls
              <ArrowDownRight className="h-4 w-4 transition-transform group-hover:translate-x-0.5 group-hover:translate-y-0.5" />
            </button>
            <a
              href="#process"
              className="rounded-full border hairline-strong px-6 py-3.5 font-mono text-[11px] uppercase tracking-[0.16em] text-bone transition hover:border-brass hover:text-brass"
            >
              How it works
            </a>
          </div>
        </div>
      </div>
    </section>
  );
}
