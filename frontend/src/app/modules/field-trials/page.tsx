"use client";

import React, { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import gsap from "gsap";
import {
  Plus,
  Search,
  Sprout,
  ArrowUpRight,
  MapPin,
  UserCheck,
  Loader2,
  FlaskConical,
} from "lucide-react";
import { Sidebar } from "@/components/layout/Sidebar";
import { TopBar } from "@/components/layout/TopBar";
import {
  clearAuthSession,
  createFieldTrialApi,
  fetchFieldTrials,
  getStoredToken,
  getStoredUser,
} from "@/lib/api";
import { cn } from "@/lib/cn";
import type { TrialSummary, UserProfile } from "@/types/agroai";

export default function FieldTrialsModulePage() {
  const router = useRouter();
  const rootRef = useRef<HTMLDivElement>(null);

  const [user, setUser] = useState<UserProfile | null>(null);
  const [mobileOpen, setMobileOpen] = useState(false);

  const [trials, setTrials] = useState<TrialSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("All");

  // Create Trial Form
  const [showCreate, setShowCreate] = useState(false);
  const [creating, setCreating] = useState(false);
  const [createError, setCreateError] = useState<string | null>(null);
  const [form, setForm] = useState({
    trial_code: "",
    title: "",
    crop: "Soybean",
    region: "LATAM South",
    location: "",
    product_name: "",
    active_ingredient: "",
    methodology: "",
    start_date: "2026-04-01",
    responsible_researcher: "",
  });

  const loadTrials = async (q = search, st = statusFilter) => {
    setLoading(true);
    try {
      const res = await fetchFieldTrials({ search: q, status: st });
      setTrials(res.items);
    } catch (err) {
      const msg = err instanceof Error ? err.message : "";
      if (msg.toLowerCase().includes("expired") || msg.toLowerCase().includes("credentials")) {
        clearAuthSession();
        router.replace("/login");
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const token = getStoredToken();
    if (!token) {
      router.replace("/login");
      return;
    }
    setUser(getStoredUser());
    loadTrials("", "All");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [router]);

  useEffect(() => {
    if (loading || !rootRef.current) return;
    const ctx = gsap.context(() => {
      gsap.from(".gsap-ft-in", {
        y: 12,
        opacity: 0,
        duration: 0.45,
        stagger: 0.05,
        ease: "power2.out",
        clearProps: "transform",
      });
    }, rootRef);
    return () => ctx.revert();
  }, [loading, trials.length]);

  const handleLogout = () => {
    clearAuthSession();
    router.replace("/login");
  };

  const handleCreateSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setCreateError(null);
    setCreating(true);
    try {
      const created = await createFieldTrialApi({
        ...form,
        trial_code: form.trial_code.trim() || undefined,
      });
      setShowCreate(false);
      router.push(`/modules/field-trials/detail?id=${encodeURIComponent(created.id)}`);
    } catch (err) {
      setCreateError(err instanceof Error ? err.message : "Failed to create trial.");
    } finally {
      setCreating(false);
    }
  };

  const canModify = user?.role === "admin" || user?.role === "analyst";
  const hasDemo = trials.some((t) => t.is_demo_data);

  return (
    <div className="min-h-screen bg-surface-base">
      <Sidebar
        user={user}
        onLogout={handleLogout}
        mobileOpen={mobileOpen}
        onCloseMobile={() => setMobileOpen(false)}
      />

      <div className="lg:pl-64 flex flex-col min-h-screen">
        <TopBar
          title="Field-Trial Evidence Preparation"
          subtitle="Module 03 · Agronomic Trials, Observations & Efficacy Reports"
          isDemoData={hasDemo}
          onOpenMobileMenu={() => setMobileOpen(true)}
        />

        <main
          ref={rootRef}
          className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto space-y-5"
        >
          {/* Search & Actions */}
          <div className="gsap-ft-in flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="flex flex-1 gap-3">
              <div className="relative flex-1 max-w-md">
                <Search className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-gray-400" />
                <input
                  type="text"
                  value={search}
                  onChange={(e) => {
                    setSearch(e.target.value);
                    loadTrials(e.target.value, statusFilter);
                  }}
                  placeholder="Search trial code, crop, product, or active ingredient..."
                  className="w-full rounded-lg border border-surface-border bg-white py-2 pl-9 pr-3 text-xs focus:border-forest-700 focus:outline-none"
                />
              </div>

              <select
                value={statusFilter}
                onChange={(e) => {
                  setStatusFilter(e.target.value);
                  loadTrials(search, e.target.value);
                }}
                className="rounded-lg border border-surface-border bg-white px-3 py-2 text-xs text-gray-700 focus:border-forest-700 focus:outline-none"
              >
                <option value="All">All Statuses</option>
                <option value="active">Active</option>
                <option value="in_progress">In Progress</option>
                <option value="analyzed">Analyzed</option>
              </select>
            </div>

            {canModify && (
              <button
                type="button"
                onClick={() => setShowCreate((v) => !v)}
                className="inline-flex items-center justify-center gap-2 rounded-lg bg-forest-900 px-4 py-2 text-xs font-medium text-white hover:bg-forest-800 transition-colors"
              >
                <Plus className="h-3.5 w-3.5 text-lime-300" />
                <span>New Field Trial</span>
              </button>
            )}
          </div>

          {/* Create Trial Panel */}
          {showCreate && (
            <form
              onSubmit={handleCreateSubmit}
              className="rounded-xl border border-surface-border bg-white p-5 shadow-subtle space-y-4"
            >
              <div className="flex items-center justify-between border-b border-surface-border pb-3">
                <h2 className="text-sm font-semibold text-forest-900">
                  Register New Field Trial
                </h2>
                <button
                  type="button"
                  onClick={() => setShowCreate(false)}
                  className="text-xs text-gray-400 hover:text-gray-700"
                >
                  Cancel
                </button>
              </div>
              {createError && (
                <div className="rounded-lg border border-red-200 bg-red-50 p-2.5 text-xs text-red-700">
                  {createError}
                </div>
              )}

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                <input
                  type="text"
                  required
                  value={form.title}
                  onChange={(e) => setForm({ ...form, title: e.target.value })}
                  placeholder="Trial Title *"
                  className="sm:col-span-2 rounded-lg border border-surface-border px-3 py-2 text-xs focus:border-forest-700 focus:outline-none"
                />
                <input
                  type="text"
                  value={form.trial_code}
                  onChange={(e) => setForm({ ...form, trial_code: e.target.value })}
                  placeholder="Trial Code (auto if blank)"
                  className="rounded-lg border border-surface-border px-3 py-2 text-xs focus:border-forest-700 focus:outline-none"
                />
                <input
                  type="text"
                  required
                  value={form.crop}
                  onChange={(e) => setForm({ ...form, crop: e.target.value })}
                  placeholder="Crop *"
                  className="rounded-lg border border-surface-border px-3 py-2 text-xs focus:border-forest-700 focus:outline-none"
                />
                <input
                  type="text"
                  required
                  value={form.region}
                  onChange={(e) => setForm({ ...form, region: e.target.value })}
                  placeholder="Region *"
                  className="rounded-lg border border-surface-border px-3 py-2 text-xs focus:border-forest-700 focus:outline-none"
                />
                <input
                  type="text"
                  required
                  value={form.location}
                  onChange={(e) => setForm({ ...form, location: e.target.value })}
                  placeholder="Site Location *"
                  className="rounded-lg border border-surface-border px-3 py-2 text-xs focus:border-forest-700 focus:outline-none"
                />
                <input
                  type="text"
                  required
                  value={form.product_name}
                  onChange={(e) => setForm({ ...form, product_name: e.target.value })}
                  placeholder="Product Name *"
                  className="rounded-lg border border-surface-border px-3 py-2 text-xs focus:border-forest-700 focus:outline-none"
                />
                <input
                  type="text"
                  required
                  value={form.active_ingredient}
                  onChange={(e) => setForm({ ...form, active_ingredient: e.target.value })}
                  placeholder="Active Ingredient *"
                  className="rounded-lg border border-surface-border px-3 py-2 text-xs focus:border-forest-700 focus:outline-none"
                />
                <input
                  type="text"
                  required
                  value={form.responsible_researcher}
                  onChange={(e) => setForm({ ...form, responsible_researcher: e.target.value })}
                  placeholder="Responsible Researcher *"
                  className="rounded-lg border border-surface-border px-3 py-2 text-xs focus:border-forest-700 focus:outline-none"
                />
                <input
                  type="date"
                  required
                  value={form.start_date}
                  onChange={(e) => setForm({ ...form, start_date: e.target.value })}
                  className="rounded-lg border border-surface-border px-3 py-2 text-xs focus:border-forest-700 focus:outline-none"
                />
                <input
                  type="text"
                  value={form.methodology}
                  onChange={(e) => setForm({ ...form, methodology: e.target.value })}
                  placeholder="Methodology / Experimental Design (e.g. RCBD, 4 reps)"
                  className="sm:col-span-2 rounded-lg border border-surface-border px-3 py-2 text-xs focus:border-forest-700 focus:outline-none"
                />
              </div>

              <div className="flex justify-end">
                <button
                  type="submit"
                  disabled={creating}
                  className="inline-flex items-center gap-2 rounded-lg bg-forest-900 px-4 py-2 text-xs font-medium text-white hover:bg-forest-800 disabled:opacity-60"
                >
                  {creating && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                  <span>{creating ? "Creating..." : "Create Trial"}</span>
                </button>
              </div>
            </form>
          )}

          {/* Trial Cards */}
          {loading ? (
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              <div className="h-44 animate-pulse rounded-xl border border-surface-border bg-white" />
              <div className="h-44 animate-pulse rounded-xl border border-surface-border bg-white" />
            </div>
          ) : trials.length === 0 ? (
            <div className="rounded-xl border border-surface-border bg-white p-10 text-center text-xs text-gray-500">
              No field trials match your current filters.
            </div>
          ) : (
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              {trials.map((trial) => (
                <Link
                  key={trial.id}
                  href={`/modules/field-trials/detail?id=${encodeURIComponent(trial.id)}`}
                  className="gsap-ft-in group flex flex-col justify-between rounded-xl border border-surface-border bg-white p-5 shadow-subtle transition-all hover:border-forest-700/40 hover:shadow-card"
                >
                  <div>
                    <div className="flex items-start justify-between gap-3">
                      <div className="flex items-center gap-2 flex-wrap">
                        <span className="font-mono text-[11px] font-semibold text-forest-800 bg-forest-50 px-2 py-0.5 rounded">
                          {trial.trial_code}
                        </span>
                        {trial.is_demo_data && (
                          <span className="font-mono text-[10px] px-2 py-0.5 rounded bg-lime-50 text-forest-900 border border-lime-400/40">
                            Synthetic Demo
                          </span>
                        )}
                        <span
                          className={cn(
                            "font-mono text-[10px] uppercase px-2 py-0.5 rounded",
                            trial.report_status === "approved"
                              ? "bg-emerald-50 text-emerald-800"
                              : "bg-amber-50 text-amber-800"
                          )}
                        >
                          {trial.report_status}
                        </span>
                      </div>
                      <ArrowUpRight className="h-4 w-4 shrink-0 text-gray-300 group-hover:text-forest-900" />
                    </div>

                    <h3 className="mt-3 text-[15px] font-semibold tracking-tight text-forest-900">
                      {trial.title}
                    </h3>

                    <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-gray-500">
                      <span className="inline-flex items-center gap-1">
                        <Sprout className="h-3.5 w-3.5 text-forest-700" />
                        {trial.crop}
                      </span>
                      <span className="inline-flex items-center gap-1">
                        <FlaskConical className="h-3.5 w-3.5 text-forest-700" />
                        {trial.product_name}
                      </span>
                      <span className="inline-flex items-center gap-1">
                        <MapPin className="h-3.5 w-3.5 text-gray-400" />
                        {trial.region}
                      </span>
                      <span className="inline-flex items-center gap-1">
                        <UserCheck className="h-3.5 w-3.5 text-gray-400" />
                        {trial.responsible_researcher}
                      </span>
                    </div>
                  </div>

                  <div className="mt-5 flex items-center justify-between border-t border-surface-border pt-3 text-xs">
                    <div className="flex items-center gap-4 font-mono text-[11px] text-gray-500">
                      <span>{trial.plot_count} Plot(s)</span>
                      <span>{trial.observation_count} Obs</span>
                    </div>
                    <div className="font-mono text-xs font-semibold text-forest-900">
                      {trial.efficacy_pct !== null && trial.efficacy_pct !== undefined
                        ? `${trial.efficacy_pct}% Efficacy`
                        : "Baseline Pending"}
                    </div>
                  </div>
                </Link>
              ))}
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
