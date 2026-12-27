import { ArrowUpRight } from "lucide-react";
import { AnimatedCounter } from "./AnimatedCounter";
import {
  EVENT_CATEGORIES,
  PROCESS_STEPS,
  STORY_IMAGE,
  TESTIMONIALS,
  WHY_PLATFORM,
} from "./EditorialData";
import { FaqAccordion } from "./FaqAccordion";

export function StorySection() {
  return (
    <section id="story" className="mx-auto max-w-[1440px] px-5 py-24 sm:px-10 sm:py-32">
      <div className="grid gap-12 lg:grid-cols-12 lg:items-center">
        <div className="lg:col-span-7">
          <p className="reveal-up font-mono text-[11px] uppercase tracking-[0.22em] text-stone">
            01 / Introduction
          </p>
          <h2 className="reveal-up mt-4 text-4xl font-light leading-[1.08] tracking-[-0.03em] text-bone sm:text-6xl">
            Every celebration deserves{" "}
            <span className="font-serif italic text-brass">certainty</span> before the first
            invitation is sent.
          </h2>
          <p className="reveal-up mt-6 max-w-xl text-sm leading-relaxed text-stone sm:text-base">
            SABHA replaces fragmented phone calls, unverified availability sheets, and unclear
            pricing with a single architectural platform backed by Flask REST APIs, normalized MySQL
            transactions, and an English-speaking ElevenLabs voice assistant that prepares accurate
            drafts while keeping final confirmation strictly secure.
          </p>
        </div>

        <div className="lg:col-span-5">
          <div className="clip-reveal-block overflow-hidden rounded-2xl border hairline bg-charcoal">
            <img
              src={STORY_IMAGE}
              alt="Elegant evening banquet lighting inside a community hall"
              loading="lazy"
              className="aspect-[4/5] w-full object-cover opacity-85 transition-transform duration-700 hover:scale-105"
            />
          </div>
        </div>
      </div>
    </section>
  );
}

export function ProcessSection() {
  return (
    <section id="process" className="border-t hairline bg-charcoal/50 py-24 sm:py-32">
      <div className="mx-auto max-w-[1440px] px-5 sm:px-10">
        <div className="mb-14 flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
          <div>
            <p className="font-mono text-[11px] uppercase tracking-[0.22em] text-stone">
              04 / How booking works
            </p>
            <h2 className="mt-3 text-4xl font-light tracking-[-0.03em] text-bone sm:text-5xl">
              Four deliberate steps.
            </h2>
          </div>
          <p className="max-w-sm text-xs leading-relaxed text-stone">
            Anonymous voice conversations can create booking drafts only. Final confirmation always
            requires authenticated verification.
          </p>
        </div>

        <div className="grid gap-px overflow-hidden rounded-2xl border hairline bg-[rgba(221,221,213,0.12)] sm:grid-cols-2 lg:grid-cols-4">
          {PROCESS_STEPS.map((step) => (
            <div key={step.index} className="reveal-up flex flex-col justify-between bg-obsidian p-7">
              <span className="font-mono text-xs text-brass">{step.index}</span>
              <div className="mt-14">
                <h3 className="text-xl font-medium text-bone">{step.title}</h3>
                <p className="mt-3 text-xs leading-relaxed text-stone">{step.description}</p>
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

interface CategoriesSectionProps {
  onSelectCategory: (eventType: string) => void;
}

export function CategoriesSection({ onSelectCategory }: CategoriesSectionProps) {
  return (
    <section id="categories" className="mx-auto max-w-[1440px] px-5 py-24 sm:px-10 sm:py-32">
      <p className="font-mono text-[11px] uppercase tracking-[0.22em] text-stone">
        05 / Event categories
      </p>
      <h2 className="mt-3 text-4xl font-light tracking-[-0.03em] text-bone sm:text-5xl">
        Built for every occasion.
      </h2>

      <div className="mt-12 divide-y divide-[rgba(221,221,213,0.14)] border-y hairline">
        {EVENT_CATEGORIES.map((cat, idx) => (
          <button
            key={cat.value}
            type="button"
            onClick={() => onSelectCategory(cat.value)}
            className="group flex w-full items-center justify-between py-6 text-left transition-colors hover:bg-charcoal/50 sm:px-4"
          >
            <div className="flex items-baseline gap-6">
              <span className="font-mono text-xs text-stone">
                {String(idx + 1).padStart(2, "0")}
              </span>
              <span className="text-2xl font-light tracking-tight text-bone transition-transform duration-300 group-hover:translate-x-2 group-hover:text-brass sm:text-4xl">
                {cat.label}
              </span>
            </div>
            <div className="flex items-center gap-4">
              <span className="hidden text-xs text-stone sm:inline">{cat.meta}</span>
              <ArrowUpRight className="h-5 w-5 text-stone transition-transform group-hover:-translate-y-0.5 group-hover:translate-x-0.5 group-hover:text-brass" />
            </div>
          </button>
        ))}
      </div>
    </section>
  );
}

export function WhySection({ hallCount }: { hallCount: number }) {
  return (
    <section className="border-t hairline bg-charcoal/40 py-24 sm:py-32">
      <div className="mx-auto max-w-[1440px] px-5 sm:px-10">
        <div className="grid gap-12 lg:grid-cols-12">
          <div className="lg:col-span-4">
            <p className="font-mono text-[11px] uppercase tracking-[0.22em] text-stone">
              06 / Why choose SABHA
            </p>
            <h2 className="mt-3 text-4xl font-light tracking-[-0.03em] text-bone">
              Engineered for trust.
            </h2>
          </div>

          <div className="grid gap-8 sm:grid-cols-2 lg:col-span-8">
            {WHY_PLATFORM.map((item) => (
              <div key={item.code} className="reveal-up border-t hairline pt-5">
                <span className="font-mono text-[11px] uppercase tracking-[0.18em] text-brass">
                  {item.code}
                </span>
                <h3 className="mt-3 text-lg font-medium text-bone">{item.title}</h3>
                <p className="mt-2 text-xs leading-relaxed text-stone">{item.description}</p>
              </div>
            ))}
          </div>
        </div>

        {/* Animated Statistics */}
        <div className="mt-24 grid gap-8 sm:grid-cols-2 lg:grid-cols-4">
          <AnimatedCounter
            value={hallCount || 2}
            suffix="+"
            label="Live database venues"
            sublabel="Fetched directly from Flask REST API"
          />
          <AnimatedCounter
            value={5}
            suffix="m"
            label="OTP expiration window"
            sublabel="Hashed 6-digit SMS codes per purpose"
          />
          <AnimatedCounter
            value={100}
            suffix="%"
            label="Server-verified pricing"
            sublabel="Client amounts are never trusted"
          />
          <AnimatedCounter
            value={0}
            suffix=""
            label="Permitted overlaps"
            sublabel="Transactional conflict protection"
          />
        </div>
      </div>
    </section>
  );
}

export function TestimonialsSection() {
  return (
    <section className="mx-auto max-w-[1440px] px-5 py-24 sm:px-10 sm:py-32">
      <p className="font-mono text-[11px] uppercase tracking-[0.22em] text-stone">
        07 / Testimonials
      </p>
      <div className="mt-10 grid gap-8 md:grid-cols-3">
        {TESTIMONIALS.map((t) => (
          <blockquote
            key={t.author}
            className="reveal-up flex flex-col justify-between border-t hairline pt-6"
          >
            <p className="font-serif text-2xl leading-snug text-bone">“{t.quote}”</p>
            <footer className="mt-8">
              <p className="text-sm font-medium text-bone">{t.author}</p>
              <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-stone">
                {t.role}
              </p>
            </footer>
          </blockquote>
        ))}
      </div>
    </section>
  );
}

export function FaqSection() {
  return (
    <section id="faq" className="mx-auto max-w-[1440px] px-5 py-24 sm:px-10 sm:py-32">
      <div className="mb-12 grid gap-4 lg:grid-cols-12">
        <div className="lg:col-span-5">
          <p className="font-mono text-[11px] uppercase tracking-[0.22em] text-stone">
            08 / FAQ
          </p>
          <h2 className="mt-3 text-4xl font-light tracking-[-0.03em] text-bone sm:text-5xl">
            Clear answers.
          </h2>
        </div>
        <div className="lg:col-span-7">
          <FaqAccordion />
        </div>
      </div>
    </section>
  );
}

export function Footer() {
  return (
    <footer className="border-t hairline bg-charcoal/60 pt-20 pb-10">
      <div className="mx-auto max-w-[1440px] px-5 sm:px-10">
        <div className="flex flex-col justify-between gap-10 border-b hairline pb-14 md:flex-row md:items-end">
          <div>
            <p className="font-mono text-[11px] uppercase tracking-[0.22em] text-brass">
              Community Hall Booking Services
            </p>
            <p className="mt-3 text-6xl font-medium tracking-[-0.05em] text-bone sm:text-8xl">
              SABHA
            </p>
          </div>
          <div className="flex flex-wrap gap-8 font-mono text-[11px] uppercase tracking-[0.16em] text-stone">
            <a href="#story" className="hover:text-bone">
              Story
            </a>
            <a href="#featured" className="hover:text-bone">
              Featured Halls
            </a>
            <a href="#discover" className="hover:text-bone">
              Discovery
            </a>
            <a href="#process" className="hover:text-bone">
              Security
            </a>
            <a href="#faq" className="hover:text-bone">
              FAQ
            </a>
          </div>
        </div>
        <div className="mt-8 flex flex-col justify-between gap-3 font-mono text-[11px] text-stone sm:flex-row">
          <span>© 2026 SABHA. Powered by Flask REST API, MySQL & ElevenLabs Conversational AI.</span>
          <span>Voice drafts are never confirmed bookings until backend verification completes.</span>
        </div>
      </div>
    </footer>
  );
}
