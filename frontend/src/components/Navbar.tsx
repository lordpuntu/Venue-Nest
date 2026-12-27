import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { ArrowUpRight, LogOut } from "lucide-react";
import type { User } from "../types";

interface NavbarProps {
  user: User | null;
  itemCount: number;
  onOpenDrawer: () => void;
  onOpenAuth: () => void;
  onLogout: () => void;
}

export function Navbar({ user, itemCount, onOpenDrawer, onOpenAuth, onLogout }: NavbarProps) {
  const [scrolled, setScrolled] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 40);
    window.addEventListener("scroll", onScroll, { passive: true });
    onScroll();
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  return (
    <motion.header
      initial={{ y: -24, opacity: 0 }}
      animate={{ y: 0, opacity: 1 }}
      transition={{ duration: 0.65, ease: [0.22, 1, 0.36, 1] }}
      className={`fixed inset-x-0 top-0 z-40 transition-colors duration-300 ${
        scrolled
          ? "border-b hairline bg-[#080807]/85 backdrop-blur-md"
          : "border-b border-transparent bg-transparent"
      }`}
    >
      <div className="mx-auto flex max-w-[1440px] items-center justify-between px-5 py-4 sm:px-10">
        <a
          href="#top"
          className="group flex items-center gap-2.5 text-sm font-semibold tracking-[0.22em] text-bone"
        >
          <span className="h-2 w-2 rounded-full bg-brass transition-transform group-hover:scale-125" />
          <span>SABHA</span>
        </a>

        <nav className="hidden items-center gap-8 font-mono text-[11px] uppercase tracking-[0.18em] text-stone md:flex">
          <a href="#story" className="transition-colors hover:text-bone">
            Story
          </a>
          <a href="#featured" className="transition-colors hover:text-bone">
            Halls
          </a>
          <a href="#discover" className="transition-colors hover:text-bone">
            Search
          </a>
          <a href="#process" className="transition-colors hover:text-bone">
            Process
          </a>
          <a href="#faq" className="transition-colors hover:text-bone">
            FAQ
          </a>
        </nav>

        <div className="flex items-center gap-3">
          <button
            onClick={onOpenDrawer}
            className="rounded-full border hairline-strong px-3.5 py-2 font-mono text-[11px] uppercase tracking-[0.14em] text-bone transition hover:border-brass hover:text-brass"
          >
            Drafts ({itemCount})
          </button>

          {user ? (
            <button
              onClick={onLogout}
              className="inline-flex items-center gap-1.5 rounded-full bg-graphite px-3.5 py-2 font-mono text-[11px] uppercase tracking-[0.14em] text-bone transition hover:bg-bone hover:text-obsidian"
              title={user.full_name}
            >
              <LogOut className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">Logout</span>
            </button>
          ) : (
            <button
              onClick={onOpenAuth}
              className="inline-flex items-center gap-1 rounded-full bg-bone px-4 py-2 font-mono text-[11px] font-medium uppercase tracking-[0.14em] text-obsidian transition hover:bg-brass"
            >
              Sign In
              <ArrowUpRight className="h-3.5 w-3.5" />
            </button>
          )}
        </div>
      </div>
    </motion.header>
  );
}
