import { useState } from "react";
import { CheckCircle2, Eye, EyeOff, Loader2, X } from "lucide-react";
import { api, setToken } from "../api";
import type { User } from "../types";

interface AuthModalProps {
  onClose: () => void;
  onSuccess: (user: User, isNewUser: boolean) => void;
}

const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;
const PHONE_RE = /^\+?[1-9]\d{9,14}$/;

export function AuthModal({ onClose, onSuccess }: AuthModalProps) {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [role, setRole] = useState<"customer" | "owner">("customer");
  const [fullName, setFullName] = useState("");
  const [businessName, setBusinessName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  function validate(): string | null {
    const trimmedEmail = email.trim().toLowerCase();
    if (!EMAIL_RE.test(trimmedEmail)) {
      return "Please enter a valid email address.";
    }
    if (mode === "register") {
      if (fullName.trim().length < 2) {
        return "Full name must be at least 2 characters.";
      }
      const cleanedPhone = phone.replace(/[\s\-()]/g, "");
      if (!PHONE_RE.test(cleanedPhone)) {
        return "Phone number must contain 10–15 digits (optional leading +).";
      }
      if (password.length < 8) {
        return "Password must be at least 8 characters long.";
      }
      if (password !== confirmPassword) {
        return "Passwords do not match.";
      }
    } else if (!password) {
      return "Please enter your password.";
    }
    return null;
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setSuccessMsg(null);

    const validationError = validate();
    if (validationError) {
      setError(validationError);
      return;
    }

    setLoading(true);
    try {
      const cleanedEmail = email.trim().toLowerCase();
      const cleanedPhone = phone.replace(/[\s\-()]/g, "");
      const res =
        mode === "login"
          ? await api.login({ email: cleanedEmail, password })
          : await api.register({
              full_name: fullName.trim(),
              email: cleanedEmail,
              phone: cleanedPhone,
              password,
              role,
              business_name: role === "owner" ? businessName.trim() || undefined : undefined,
            });
      setToken(res.access_token);
      setSuccessMsg(
        mode === "login"
          ? `Signed in as ${res.user.full_name} (${res.user.role}). Redirecting...`
          : `Account created! Welcome to VenueNest, ${res.user.full_name}.`
      );
      onSuccess(res.user, mode === "register");
      window.setTimeout(() => {
        onClose();
      }, 350);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#14243A]/60 p-4 backdrop-blur-sm">
      <div
        role="dialog"
        aria-modal="true"
        aria-label={mode === "login" ? "Sign in to VenueNest" : "Create VenueNest account"}
        className="w-full max-w-md rounded-3xl bg-white p-6 shadow-2xl"
      >
        <div className="mb-5 flex items-center justify-between">
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-widest text-[#C6A46A]">
              VenueNest Account
            </p>
            <h2 className="font-serif text-2xl font-bold text-[#14243A]">
              {mode === "login" ? "Welcome back" : "Create your account"}
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close authentication modal"
            className="rounded-lg p-1 text-[#667085] hover:bg-[#FAF8F3]"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} noValidate className="space-y-3">
          {mode === "register" && (
            <>
              <div className="grid grid-cols-2 gap-2">
                {(["customer", "owner"] as const).map((r) => (
                  <button
                    key={r}
                    type="button"
                    onClick={() => setRole(r)}
                    className={`rounded-xl border py-2 text-xs font-semibold capitalize transition ${
                      role === r
                        ? "border-[#14243A] bg-[#14243A] text-white"
                        : "border-[#14243A]/15 bg-[#FAF8F3] text-[#202936] hover:border-[#C6A46A]"
                    }`}
                  >
                    {r === "owner" ? "Venue Owner" : "Customer"}
                  </button>
                ))}
              </div>
              <input
                type="text"
                required
                placeholder="Full name"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                autoComplete="name"
                className="w-full rounded-xl border border-[#14243A]/15 px-3.5 py-2.5 text-sm focus:border-[#C6A46A] focus:outline-none"
              />
              {role === "owner" && (
                <input
                  type="text"
                  placeholder="Business / venue group name (optional)"
                  value={businessName}
                  onChange={(e) => setBusinessName(e.target.value)}
                  className="w-full rounded-xl border border-[#14243A]/15 px-3.5 py-2.5 text-sm focus:border-[#C6A46A] focus:outline-none"
                />
              )}
              <input
                type="tel"
                required
                placeholder="Mobile number (e.g. +919876543210)"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                autoComplete="tel"
                className="w-full rounded-xl border border-[#14243A]/15 px-3.5 py-2.5 text-sm focus:border-[#C6A46A] focus:outline-none"
              />
            </>
          )}

          <input
            type="email"
            required
            placeholder="Email address"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            autoComplete="email"
            className="w-full rounded-xl border border-[#14243A]/15 px-3.5 py-2.5 text-sm focus:border-[#C6A46A] focus:outline-none"
          />

          <div className="relative">
            <input
              type={showPassword ? "text" : "password"}
              required
              placeholder={mode === "register" ? "Password (min 8 characters)" : "Password"}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete={mode === "register" ? "new-password" : "current-password"}
              className="w-full rounded-xl border border-[#14243A]/15 px-3.5 py-2.5 pr-10 text-sm focus:border-[#C6A46A] focus:outline-none"
            />
            <button
              type="button"
              onClick={() => setShowPassword((v) => !v)}
              aria-label={showPassword ? "Hide password" : "Show password"}
              className="absolute right-3 top-1/2 -translate-y-1/2 text-[#667085] hover:text-[#14243A]"
            >
              {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
            </button>
          </div>

          {mode === "register" && (
            <input
              type={showPassword ? "text" : "password"}
              required
              placeholder="Confirm password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              autoComplete="new-password"
              className="w-full rounded-xl border border-[#14243A]/15 px-3.5 py-2.5 text-sm focus:border-[#C6A46A] focus:outline-none"
            />
          )}

          {mode === "login" && (
            <p className="text-[11px] text-[#667085]">
              Supports Customer, Venue Owner, and Admin accounts. You will be redirected to your
              dashboard automatically.
            </p>
          )}

          {error && (
            <p
              role="alert"
              className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700"
            >
              {error}
            </p>
          )}

          {successMsg && (
            <p className="flex items-center gap-1.5 rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-700">
              <CheckCircle2 className="h-4 w-4 shrink-0" />
              {successMsg}
            </p>
          )}

          <button
            type="submit"
            disabled={loading}
            className="flex w-full items-center justify-center gap-2 rounded-xl bg-[#14243A] py-3 text-xs font-semibold text-white transition hover:bg-[#C6A46A] hover:text-[#14243A] disabled:opacity-60"
          >
            {loading && <Loader2 className="h-4 w-4 animate-spin" />}
            {loading ? "Please wait..." : mode === "login" ? "Sign In" : "Create Account"}
          </button>
        </form>

        <p className="mt-4 text-center text-xs text-[#667085]">
          {mode === "login" ? "New to VenueNest? " : "Already have an account? "}
          <button
            type="button"
            onClick={() => {
              setMode(mode === "login" ? "register" : "login");
              setError(null);
              setSuccessMsg(null);
            }}
            className="font-semibold text-[#14243A] hover:underline"
          >
            {mode === "login" ? "Register" : "Login"}
          </button>
        </p>
      </div>
    </div>
  );
}
