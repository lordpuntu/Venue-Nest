import { useEffect, useRef, useState } from "react";
import { useInView } from "framer-motion";

interface AnimatedCounterProps {
  value: number;
  suffix?: string;
  label: string;
  sublabel: string;
}

export function AnimatedCounter({ value, suffix = "", label, sublabel }: AnimatedCounterProps) {
  const ref = useRef<HTMLDivElement>(null);
  const inView = useInView(ref, { once: true, amount: 0.4 });
  const [display, setDisplay] = useState(0);

  useEffect(() => {
    if (!inView) return;
    const prefersReduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (prefersReduced) {
      setDisplay(value);
      return;
    }

    const duration = 1200;
    const startTime = performance.now();
    let frame = 0;

    const tick = (now: number) => {
      const progress = Math.min((now - startTime) / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 3);
      setDisplay(Math.round(eased * value));
      if (progress < 1) {
        frame = requestAnimationFrame(tick);
      }
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [inView, value]);

  return (
    <div ref={ref} className="border-t hairline pt-6">
      <p className="font-mono text-[11px] uppercase tracking-[0.2em] text-stone">{label}</p>
      <p className="mt-3 text-5xl font-light tracking-tight text-bone sm:text-6xl">
        {display}
        <span className="text-brass">{suffix}</span>
      </p>
      <p className="mt-2 text-xs text-stone">{sublabel}</p>
    </div>
  );
}
