"use client";

import React, { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import gsap from "gsap";
import { ArrowRight, Lock, Mail, AlertCircle, Moon, Sun } from "lucide-react";
import { useTheme } from "@/components/layout/ThemeProvider";
import { getStoredToken, loginRequest, saveAuthSession } from "@/lib/api";

const DEMO_ACCOUNTS = [
  { label: "Admin", email: "admin@agroai.io", pass: "AgroAdmin!2026" },
  { label: "Analyst", email: "analyst@agroai.io", pass: "AgroAnalyst!2026" },
  { label: "Viewer", email: "viewer@agroai.io", pass: "AgroViewer!2026" },
];

export default function LoginPage() {
  const router = useRouter();
  const rootRef = useRef<HTMLDivElement>(null);
  const { theme, toggleTheme } = useTheme();

  const [email, setEmail] = useState("admin@agroai.io");
  const [password, setPassword] = useState("AgroAdmin!2026");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (getStoredToken()) {
      router.replace("/");
      return;
    }

    const ctx = gsap.context(() => {
      gsap.from(".gsap-login-stagger", {
        y: 16,
        opacity: 0,
        duration: 0.6,
        stagger: 0.08,
        ease: "power3.out",
        clearProps: "transform",
      });
    }, rootRef);

    return () => ctx.revert();
  }, [router]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const result = await loginRequest(email, password);
      saveAuthSession(result);
      router.replace("/");
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to sign in. Verify API connectivity."
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      ref={rootRef}
      className="min-h-screen grid grid-cols-1 lg:grid-cols-12 bg-white"
    >
      {/* Left Architectural Brand Panel */}
      <div className="relative hidden lg:flex lg:col-span-6 flex-col justify-between bg-forest-900 p-12 text-white overflow-hidden">
        {/* Subtle Architectural Grid Lines */}
        <svg
          className="pointer-events-none absolute inset-0 h-full w-full opacity-[0.07]"
          xmlns="http://www.w3.org/2000/svg"
        >
          <defs>
            <pattern
              id="agro-grid"
              width="48"
              height="48"
              patternUnits="userSpaceOnUse"
            >
              <path
                d="M 48 0 L 0 0 0 48"
                fill="none"
                stroke="#A3E635"
                strokeWidth="1"
              />
            </pattern>
          </defs>
          <rect width="100%" height="100%" fill="url(#agro-grid)" />
        </svg>

        <div className="relative z-10 flex items-center gap-3 gsap-login-stagger">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-lime-400 text-forest-950">
            <svg
              width="20"
              height="20"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2.2"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <path d="M11 20A7 7 0 0 1 9.8 6.1C15.5 5 17 4.48 19 2c1 2 2 4.18 2 8 0 5.5-4.78 10-10 10Z" />
              <path d="M2 21c0-3 1.85-5.36 5.08-6C9.5 14.52 12 13 13 12" />
            </svg>
          </div>
          <div>
            <span className="text-lg font-semibold tracking-tight">AgroAI</span>
            <span className="ml-2 rounded border border-forest-700 bg-forest-800 px-1.5 py-0.5 font-mono text-[10px] uppercase tracking-widest text-lime-300">
              Enterprise
            </span>
          </div>
        </div>

        <div className="relative z-10 max-w-md space-y-6">
          <p className="gsap-login-stagger font-mono text-xs uppercase tracking-widest text-lime-300">
            Agrochemical Intelligence Platform
          </p>
          <h2 className="gsap-login-stagger text-3xl xl:text-4xl font-semibold tracking-tight leading-[1.15]">
            Precision evidence across regulation, supply, and stewardship.
          </h2>
          <p className="gsap-login-stagger text-sm leading-relaxed text-forest-100/80">
            Unified workspace for regulatory dossier intelligence, seasonal
            demand forecasting, multi-site field-trial analysis, and incident
            triage.
          </p>

          <div className="gsap-login-stagger grid grid-cols-2 gap-4 pt-4 border-t border-forest-800">
            <div>
              <span className="font-mono text-xl font-semibold text-white">
                4 Modules
              </span>
              <p className="text-xs text-forest-100/60 mt-0.5">
                Independent AI pipelines
              </p>
            </div>
            <div>
              <span className="font-mono text-xl font-semibold text-lime-300">
                RBAC + JWT
              </span>
              <p className="text-xs text-forest-100/60 mt-0.5">
                Audited enterprise access
              </p>
            </div>
          </div>
        </div>

        <div className="relative z-10 flex items-center justify-between text-xs text-forest-100/50 font-mono gsap-login-stagger">
          <span>v0.1 · Foundation Release</span>
          <span>PostgreSQL · FastAPI</span>
        </div>
      </div>

      {/* Right Clean Minimal Login Form */}
      <div className="relative lg:col-span-6 flex flex-col justify-center px-6 py-12 sm:px-12 lg:px-20 bg-surface-base lg:bg-white">
        <button
          type="button"
          onClick={toggleTheme}
          aria-label="Toggle dark mode"
          className="absolute right-6 top-6 inline-flex h-8 w-8 items-center justify-center rounded-lg border border-surface-border bg-surface-base text-gray-600 hover:bg-surface-subtle transition-colors"
        >
          {theme === "dark" ? (
            <Sun className="h-4 w-4 text-lime-400" />
          ) : (
            <Moon className="h-4 w-4" />
          )}
        </button>
        <div className="mx-auto w-full max-w-sm">
          {/* Mobile Brand */}
          <div className="flex lg:hidden items-center gap-2.5 mb-8 gsap-login-stagger">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-forest-900 text-lime-300">
              <span className="font-mono text-xs font-bold">A</span>
            </div>
            <span className="text-base font-semibold text-forest-900">
              AgroAI
            </span>
          </div>

          <div className="gsap-login-stagger">
            <h1 className="text-2xl font-semibold tracking-tight text-forest-900">
              Sign in to AgroAI
            </h1>
            <p className="mt-1.5 text-sm text-gray-500">
              Enter your enterprise credentials to access the command center.
            </p>
          </div>

          <form onSubmit={handleSubmit} className="mt-7 space-y-4">
            {error && (
              <div className="flex items-start gap-2.5 rounded-lg border border-red-200 bg-red-50 p-3 text-xs text-red-700">
                <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
                <span>{error}</span>
              </div>
            )}

            <div className="gsap-login-stagger space-y-1.5">
              <label
                htmlFor="email"
                className="block text-xs font-medium text-gray-700"
              >
                Work Email
              </label>
              <div className="relative">
                <Mail className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400" />
                <input
                  id="email"
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="name@company.com"
                  className="w-full rounded-lg border border-surface-border bg-white py-2.5 pl-9 pr-3 text-sm text-gray-900 placeholder:text-gray-400 focus:border-forest-700 focus:outline-none focus:ring-2 focus:ring-forest-700/10"
                />
              </div>
            </div>

            <div className="gsap-login-stagger space-y-1.5">
              <label
                htmlFor="password"
                className="block text-xs font-medium text-gray-700"
              >
                Password
              </label>
              <div className="relative">
                <Lock className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400" />
                <input
                  id="password"
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••••••"
                  className="w-full rounded-lg border border-surface-border bg-white py-2.5 pl-9 pr-3 text-sm text-gray-900 placeholder:text-gray-400 focus:border-forest-700 focus:outline-none focus:ring-2 focus:ring-forest-700/10"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="gsap-login-stagger mt-2 flex w-full items-center justify-center gap-2 rounded-lg bg-forest-900 px-4 py-2.5 text-sm font-medium text-white transition-colors hover:bg-forest-800 disabled:opacity-60"
            >
              <span>{loading ? "Authenticating..." : "Sign in"}</span>
              <ArrowRight className="h-4 w-4" />
            </button>
          </form>

          {/* Demo Role Quick-Select */}
          <div className="gsap-login-stagger mt-8 border-t border-surface-border pt-5">
            <p className="font-mono text-[10px] uppercase tracking-widest text-gray-400 mb-2.5">
              Demo Credentials (Foundation Mode)
            </p>
            <div className="grid grid-cols-3 gap-2">
              {DEMO_ACCOUNTS.map((acc) => (
                <button
                  key={acc.label}
                  type="button"
                  onClick={() => {
                    setEmail(acc.email);
                    setPassword(acc.pass);
                    setError(null);
                  }}
                  className="rounded-md border border-surface-border bg-white px-2.5 py-1.5 text-xs font-medium text-gray-700 hover:border-forest-700/40 hover:bg-forest-50 transition-colors"
                >
                  {acc.label}
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
