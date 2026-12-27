import { useState } from "react";
import { Building2, ChevronDown, LogOut, Menu, User as UserIcon, X } from "lucide-react";
import type { AppView, User } from "../types";

interface VenueNestNavbarProps {
  view: AppView;
  user: User | null;
  draftCount: number;
  onNavigate: (view: AppView) => void;
  onOpenAuth: () => void;
  onLogout: () => void;
}

export function VenueNestNavbar({
  view,
  user,
  draftCount,
  onNavigate,
  onOpenAuth,
  onLogout,
}: VenueNestNavbarProps) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);

  const navLinks: { label: string; view: AppView }[] = [
    { label: "Home", view: "home" },
    { label: "Explore Venues", view: "explore" },
    { label: "About Us", view: "about" },
    { label: "Contact", view: "contact" },
  ];

  function go(target: AppView) {
    onNavigate(target);
    setMobileOpen(false);
    setProfileOpen(false);
  }

  return (
    <header className="sticky top-0 z-40 border-b border-[#14243A]/10 bg-white/95 backdrop-blur-md">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3.5 sm:px-6 lg:px-8">
        {/* Brand */}
        <button
          type="button"
          onClick={() => go("home")}
          className="flex items-center gap-2.5 text-left"
        >
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#14243A] text-[#C6A46A]">
            <Building2 className="h-5 w-5" />
          </div>
          <div>
            <span className="block font-serif text-xl font-bold leading-none text-[#14243A]">
              VenueNest
            </span>
            <span className="hidden text-[10px] tracking-wide text-[#667085] sm:block">
              Find Your Perfect Space
            </span>
          </div>
        </button>

        {/* Desktop Nav */}
        <nav className="hidden items-center gap-7 lg:flex">
          {navLinks.map((item) => (
            <button
              key={item.view}
              type="button"
              onClick={() => go(item.view)}
              className={`text-sm font-medium transition ${
                view === item.view
                  ? "text-[#14243A] underline decoration-[#C6A46A] decoration-2 underline-offset-8"
                  : "text-[#667085] hover:text-[#14243A]"
              }`}
            >
              {item.label}
            </button>
          ))}
          <a
            href="#how-it-works"
            onClick={(e) => {
              if (view !== "home") {
                e.preventDefault();
                go("home");
                setTimeout(() => {
                  document.getElementById("how-it-works")?.scrollIntoView({ behavior: "smooth" });
                }, 80);
              }
            }}
            className="text-sm font-medium text-[#667085] transition hover:text-[#14243A]"
          >
            How It Works
          </a>
        </nav>

        {/* Actions */}
        <div className="hidden items-center gap-3 lg:flex">
          {user ? (
            <div className="relative">
              <button
                type="button"
                onClick={() => setProfileOpen((p) => !p)}
                className="flex items-center gap-2 rounded-xl border border-[#14243A]/15 bg-[#FAF8F3] px-3 py-2 text-xs font-semibold text-[#14243A]"
              >
                <UserIcon className="h-4 w-4 text-[#C6A46A]" />
                <span>{user.full_name}</span>
                <ChevronDown className="h-3.5 w-3.5" />
              </button>
              {profileOpen && (
                <div className="absolute right-0 mt-2 w-52 overflow-hidden rounded-xl border border-[#14243A]/10 bg-white py-1 shadow-xl">
                  <button
                    onClick={() => go("customer-dashboard")}
                    className="block w-full px-4 py-2 text-left text-xs font-medium text-[#202936] hover:bg-[#FAF8F3]"
                  >
                    My Bookings ({draftCount})
                  </button>
                  {(user.role === "owner" || user.role === "admin") && (
                    <button
                      onClick={() => go("owner-dashboard")}
                      className="block w-full px-4 py-2 text-left text-xs font-medium text-[#202936] hover:bg-[#FAF8F3]"
                    >
                      Owner Dashboard
                    </button>
                  )}
                  {user.role === "admin" && (
                    <button
                      onClick={() => go("admin-dashboard")}
                      className="block w-full px-4 py-2 text-left text-xs font-medium text-[#202936] hover:bg-[#FAF8F3]"
                    >
                      Admin Dashboard
                    </button>
                  )}
                  <button
                    onClick={() => {
                      setProfileOpen(false);
                      onLogout();
                    }}
                    className="flex w-full items-center gap-2 border-t border-[#14243A]/10 px-4 py-2 text-left text-xs font-medium text-red-600 hover:bg-red-50"
                  >
                    <LogOut className="h-3.5 w-3.5" /> Logout
                  </button>
                </div>
              )}
            </div>
          ) : (
            <button
              type="button"
              onClick={onOpenAuth}
              className="rounded-xl border border-[#14243A]/20 px-4 py-2 text-xs font-semibold text-[#14243A] transition hover:bg-[#FAF8F3]"
            >
              Login / Register
            </button>
          )}

          <button
            type="button"
            onClick={() => go("explore")}
            className="rounded-xl bg-[#C6A46A] px-4 py-2.5 text-xs font-semibold text-[#14243A] shadow-sm transition hover:bg-[#14243A] hover:text-white"
          >
            Find a Venue
          </button>
        </div>

        {/* Mobile menu button */}
        <button
          type="button"
          onClick={() => setMobileOpen((m) => !m)}
          className="rounded-lg p-2 text-[#14243A] lg:hidden"
          aria-label="Toggle menu"
        >
          {mobileOpen ? <X className="h-6 w-6" /> : <Menu className="h-6 w-6" />}
        </button>
      </div>

      {/* Mobile Nav Drawer */}
      {mobileOpen && (
        <div className="border-t border-[#14243A]/10 bg-white px-4 py-4 lg:hidden">
          <div className="flex flex-col gap-2">
            {navLinks.map((item) => (
              <button
                key={item.view}
                onClick={() => go(item.view)}
                className="rounded-lg px-3 py-2 text-left text-sm font-medium text-[#202936] hover:bg-[#FAF8F3]"
              >
                {item.label}
              </button>
            ))}
            {user ? (
              <>
                <button
                  onClick={() => go("customer-dashboard")}
                  className="rounded-lg px-3 py-2 text-left text-sm font-medium text-[#202936] hover:bg-[#FAF8F3]"
                >
                  Customer Dashboard
                </button>
                {(user.role === "owner" || user.role === "admin") && (
                  <button
                    onClick={() => go("owner-dashboard")}
                    className="rounded-lg px-3 py-2 text-left text-sm font-medium text-[#202936] hover:bg-[#FAF8F3]"
                  >
                    Owner Dashboard
                  </button>
                )}
                {user.role === "admin" && (
                  <button
                    onClick={() => go("admin-dashboard")}
                    className="rounded-lg px-3 py-2 text-left text-sm font-medium text-[#202936] hover:bg-[#FAF8F3]"
                  >
                    Admin Dashboard
                  </button>
                )}
                <button
                  onClick={onLogout}
                  className="rounded-lg px-3 py-2 text-left text-sm font-medium text-red-600 hover:bg-red-50"
                >
                  Logout
                </button>
              </>
            ) : (
              <button
                onClick={() => {
                  setMobileOpen(false);
                  onOpenAuth();
                }}
                className="rounded-lg border border-[#14243A]/20 px-3 py-2 text-sm font-semibold text-[#14243A]"
              >
                Login / Register
              </button>
            )}
            <button
              onClick={() => go("explore")}
              className="mt-1 rounded-xl bg-[#C6A46A] px-3 py-2.5 text-sm font-semibold text-[#14243A]"
            >
              Find a Venue
            </button>
          </div>
        </div>
      )}
    </header>
  );
}
