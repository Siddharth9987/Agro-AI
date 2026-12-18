"use client";

import React, { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import gsap from "gsap";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from "recharts";
import {
  Plus,
  Search,
  AlertTriangle,
  ShieldAlert,
  ArrowUpRight,
  Loader2,
  Sparkles,
} from "lucide-react";
import { Sidebar } from "@/components/layout/Sidebar";
import { TopBar } from "@/components/layout/TopBar";
import {
  clearAuthSession,
  fetchIncidentsOverview,
  getStoredToken,
  getStoredUser,
  registerIncidentApi,
} from "@/lib/api";
import { cn } from "@/lib/cn";
import type { IncidentOverviewResponse, UserProfile } from "@/types/agroai";

export default function IncidentsModulePage() {
  const router = useRouter();
  const rootRef = useRef<HTMLDivElement>(null);

  const [user, setUser] = useState<UserProfile | null>(null);
  const [mobileOpen, setMobileOpen] = useState(false);

  const [data, setData] = useState<IncidentOverviewResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("All");
  const [severityFilter, setSeverityFilter] = useState("All");
  const [statusFilter, setStatusFilter] = useState("All");

  // Register complaint form
  const [showCreate, setShowCreate] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [form, setForm] = useState({
    customer_name: "",
    customer_contact: "",
    product_name: "",
    batch_lot_number: "",
    crop: "",
    region: "EU Central",
    incident_date: "2026-04-12",
    category: "auto",
    description: "",
    run_ai_classification: true,
  });
  const [attachFile, setAttachFile] = useState<File | null>(null);

  const loadData = async (
    q = search,
    cat = categoryFilter,
    sev = severityFilter,
    st = statusFilter
  ) => {
    setLoading(true);
    try {
      const res = await fetchIncidentsOverview({
        search: q,
        category: cat,
        severity: sev,
        status: st,
      });
      setData(res);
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
    if (!getStoredToken()) {
      router.replace("/login");
      return;
    }
    setUser(getStoredUser());
    loadData("", "All", "All", "All");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [router]);

  useEffect(() => {
    if (loading || !rootRef.current) return;
    const ctx = gsap.context(() => {
      gsap.from(".gsap-inc-in", {
        y: 12,
        opacity: 0,
        duration: 0.45,
        stagger: 0.05,
        ease: "power2.out",
        clearProps: "transform",
      });
    }, rootRef);
    return () => ctx.revert();
  }, [loading, data?.items.length]);

  const handleLogout = () => {
    clearAuthSession();
    router.replace("/login");
  };

  const handleCreateSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitError(null);
    setSubmitting(true);
    try {
      const fd = new FormData();
      fd.append("customer_name", form.customer_name);
      if (form.customer_contact) fd.append("customer_contact", form.customer_contact);
      fd.append("product_name", form.product_name);
      if (form.batch_lot_number) fd.append("batch_lot_number", form.batch_lot_number);
      if (form.crop) fd.append("crop", form.crop);
      fd.append("region", form.region);
      fd.append("incident_date", form.incident_date);
      fd.append("category", form.category);
      fd.append("description", form.description);
      fd.append("run_ai_classification", String(form.run_ai_classification));
      if (attachFile) fd.append("file", attachFile);

      const created = await registerIncidentApi(fd);
      setShowCreate(false);
      router.push(`/modules/incidents/detail?id=${encodeURIComponent(created.id)}`);
    } catch (err) {
      setSubmitError(err instanceof Error ? err.message : "Failed to register complaint.");
    } finally {
      setSubmitting(false);
    }
  };

  const canModify = user?.role === "admin" || user?.role === "analyst";
  const hasDemo = (data?.items || []).some((c) => c.is_demo_data);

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
          title="Customer Complaints & Incident Management"
          subtitle="Module 04 · Stewardship Intake, AI Triage & CAPA Resolution"
          isDemoData={hasDemo}
          onOpenMobileMenu={() => setMobileOpen(true)}
        />

        <main
          ref={rootRef}
          className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto space-y-5"
        >
          {/* KPI Summary */}
          {data && (
            <section className="gsap-inc-in grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <div className="rounded-xl border border-surface-border bg-white p-4 shadow-subtle">
                <span className="text-xs text-gray-500">Open Cases</span>
                <p className="mt-2 font-mono text-2xl font-semibold text-forest-900">
                  {data.open_count}
                </p>
                <span className="font-mono text-[11px] text-gray-400">Active Queue</span>
              </div>
              <div className="rounded-xl border border-surface-border bg-white p-4 shadow-subtle">
                <span className="text-xs text-gray-500">Urgent Safety Reviews</span>
                <p className="mt-2 font-mono text-2xl font-semibold text-red-700">
                  {data.urgent_safety_count}
                </p>
                <span className="font-mono text-[11px] text-gray-400">Human / Env / Animal</span>
              </div>
              <div className="rounded-xl border border-surface-border bg-white p-4 shadow-subtle">
                <span className="text-xs text-gray-500">Critical &amp; High Severity</span>
                <p className="mt-2 font-mono text-2xl font-semibold text-amber-700">
                  {data.critical_high_count}
                </p>
                <span className="font-mono text-[11px] text-gray-400">Priority Triage</span>
              </div>
              <div className="rounded-xl border border-surface-border bg-white p-4 shadow-subtle">
                <span className="text-xs text-gray-500">Resolved / Closed</span>
                <p className="mt-2 font-mono text-2xl font-semibold text-lime-500">
                  {data.resolved_count}
                </p>
                <span className="font-mono text-[11px] text-gray-400">Completed CAPA</span>
              </div>
            </section>
          )}

          {/* Trend Charts */}
          {data && (
            <section className="gsap-inc-in grid grid-cols-1 gap-4 lg:grid-cols-2">
              <div className="rounded-xl border border-surface-border bg-white p-5 shadow-subtle">
                <h2 className="text-xs font-semibold text-forest-900 mb-3">
                  Complaints by Category
                </h2>
                <div className="h-48 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={data.by_category}>
                      <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#ECEFED" />
                      <XAxis dataKey="label" tick={{ fontSize: 10 }} />
                      <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Bar dataKey="count" name="Cases" fill="#0F2D1E" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="rounded-xl border border-surface-border bg-white p-5 shadow-subtle">
                <h2 className="text-xs font-semibold text-forest-900 mb-3">
                  Cases by Severity &amp; Region
                </h2>
                <div className="h-48 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={data.by_severity}>
                      <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#ECEFED" />
                      <XAxis dataKey="label" tick={{ fontSize: 11 }} />
                      <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Bar dataKey="count" name="Cases" fill="#65A30D" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </section>
          )}

          {/* Search, Filters & Register Button */}
          <div className="gsap-inc-in flex flex-col lg:flex-row lg:items-center justify-between gap-3">
            <div className="flex flex-wrap flex-1 gap-2.5">
              <div className="relative flex-1 min-w-[200px]">
                <Search className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-gray-400" />
                <input
                  type="text"
                  value={search}
                  onChange={(e) => {
                    setSearch(e.target.value);
                    loadData(e.target.value, categoryFilter, severityFilter, statusFilter);
                  }}
                  placeholder="Search case #, product, batch/lot, or customer..."
                  className="w-full rounded-lg border border-surface-border bg-white py-2 pl-9 pr-3 text-xs focus:border-forest-700 focus:outline-none"
                />
              </div>

              <select
                value={categoryFilter}
                onChange={(e) => {
                  setCategoryFilter(e.target.value);
                  loadData(search, e.target.value, severityFilter, statusFilter);
                }}
                className="rounded-lg border border-surface-border bg-white px-3 py-2 text-xs text-gray-700"
              >
                <option value="All">All Categories</option>
                <option value="product_quality">Product Quality</option>
                <option value="product_performance">Product Performance</option>
                <option value="packaging">Packaging</option>
                <option value="delivery">Delivery</option>
                <option value="application_issue">Application Issue</option>
                <option value="adverse_event">Adverse Event</option>
                <option value="environmental_concern">Environmental Concern</option>
              </select>

              <select
                value={severityFilter}
                onChange={(e) => {
                  setSeverityFilter(e.target.value);
                  loadData(search, categoryFilter, e.target.value, statusFilter);
                }}
                className="rounded-lg border border-surface-border bg-white px-3 py-2 text-xs text-gray-700"
              >
                <option value="All">All Severities</option>
                <option value="critical">Critical</option>
                <option value="high">High</option>
                <option value="medium">Medium</option>
                <option value="low">Low</option>
              </select>

              <select
                value={statusFilter}
                onChange={(e) => {
                  setStatusFilter(e.target.value);
                  loadData(search, categoryFilter, severityFilter, e.target.value);
                }}
                className="rounded-lg border border-surface-border bg-white px-3 py-2 text-xs text-gray-700"
              >
                <option value="All">All Statuses</option>
                <option value="open">Open</option>
                <option value="under_investigation">Under Investigation</option>
                <option value="awaiting_information">Awaiting Info</option>
                <option value="resolved">Resolved</option>
                <option value="closed">Closed</option>
              </select>
            </div>

            {canModify && (
              <button
                type="button"
                onClick={() => setShowCreate((v) => !v)}
                className="inline-flex items-center justify-center gap-2 rounded-lg bg-forest-900 px-4 py-2 text-xs font-medium text-white hover:bg-forest-800"
              >
                <Plus className="h-3.5 w-3.5 text-lime-300" />
                <span>Register Complaint</span>
              </button>
            )}
          </div>

          {/* Register Complaint Form */}
          {showCreate && (
            <form
              onSubmit={handleCreateSubmit}
              className="rounded-xl border border-surface-border bg-white p-5 shadow-subtle space-y-4"
            >
              <div className="flex items-center justify-between border-b border-surface-border pb-3">
                <h2 className="text-sm font-semibold text-forest-900">
                  Register Customer Complaint / Incident
                </h2>
                <button
                  type="button"
                  onClick={() => setShowCreate(false)}
                  className="text-xs text-gray-400 hover:text-gray-700"
                >
                  Cancel
                </button>
              </div>
              {submitError && (
                <div className="rounded-lg border border-red-200 bg-red-50 p-2.5 text-xs text-red-700">
                  {submitError}
                </div>
              )}

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <input
                  type="text"
                  required
                  value={form.customer_name}
                  onChange={(e) => setForm({ ...form, customer_name: e.target.value })}
                  placeholder="Customer / Account Name *"
                  className="rounded-lg border border-surface-border px-3 py-2 text-xs"
                />
                <input
                  type="text"
                  value={form.customer_contact}
                  onChange={(e) => setForm({ ...form, customer_contact: e.target.value })}
                  placeholder="Contact Email / Phone"
                  className="rounded-lg border border-surface-border px-3 py-2 text-xs"
                />
                <input
                  type="text"
                  required
                  value={form.product_name}
                  onChange={(e) => setForm({ ...form, product_name: e.target.value })}
                  placeholder="Product Name *"
                  className="rounded-lg border border-surface-border px-3 py-2 text-xs"
                />
                <input
                  type="text"
                  value={form.batch_lot_number}
                  onChange={(e) => setForm({ ...form, batch_lot_number: e.target.value })}
                  placeholder="Batch / Lot Number"
                  className="rounded-lg border border-surface-border px-3 py-2 text-xs"
                />
                <input
                  type="text"
                  value={form.crop}
                  onChange={(e) => setForm({ ...form, crop: e.target.value })}
                  placeholder="Affected Crop"
                  className="rounded-lg border border-surface-border px-3 py-2 text-xs"
                />
                <input
                  type="text"
                  required
                  value={form.region}
                  onChange={(e) => setForm({ ...form, region: e.target.value })}
                  placeholder="Region *"
                  className="rounded-lg border border-surface-border px-3 py-2 text-xs"
                />
                <input
                  type="date"
                  required
                  value={form.incident_date}
                  onChange={(e) => setForm({ ...form, incident_date: e.target.value })}
                  className="rounded-lg border border-surface-border px-3 py-2 text-xs"
                />
                <select
                  value={form.category}
                  onChange={(e) => setForm({ ...form, category: e.target.value })}
                  className="rounded-lg border border-surface-border bg-white px-3 py-2 text-xs"
                >
                  <option value="auto">Auto-Classify (AI)</option>
                  <option value="product_quality">Product Quality</option>
                  <option value="product_performance">Product Performance</option>
                  <option value="packaging">Packaging</option>
                  <option value="delivery">Delivery</option>
                  <option value="application_issue">Application Issue</option>
                  <option value="adverse_event">Adverse Event</option>
                  <option value="environmental_concern">Environmental Concern</option>
                </select>
                <input
                  type="file"
                  accept=".png,.jpg,.jpeg,.pdf,.csv,.txt"
                  onChange={(e) => setAttachFile(e.target.files?.[0] || null)}
                  className="text-xs text-gray-500"
                />
                <textarea
                  rows={3}
                  required
                  value={form.description}
                  onChange={(e) => setForm({ ...form, description: e.target.value })}
                  placeholder="Detailed complaint description, symptoms, and field context *"
                  className="sm:col-span-3 rounded-lg border border-surface-border p-3 text-xs"
                />
              </div>

              <div className="flex flex-wrap items-center justify-between gap-3">
                <label className="inline-flex items-center gap-2 text-xs text-gray-600 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={form.run_ai_classification}
                    onChange={(e) => setForm({ ...form, run_ai_classification: e.target.checked })}
                    className="h-3.5 w-3.5 rounded border-gray-300 text-forest-900"
                  />
                  <Sparkles className="h-3.5 w-3.5 text-lime-500" />
                  <span>Run Qwen3 1.7B classification &amp; safety risk assessment</span>
                </label>

                <button
                  type="submit"
                  disabled={submitting}
                  className="inline-flex items-center gap-2 rounded-lg bg-forest-900 px-4 py-2 text-xs font-medium text-white hover:bg-forest-800 disabled:opacity-60"
                >
                  {submitting && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                  <span>{submitting ? "Submitting..." : "Submit Case"}</span>
                </button>
              </div>
            </form>
          )}

          {/* Cases List */}
          <div className="gsap-inc-in space-y-3">
            {loading ? (
              <div className="h-44 animate-pulse rounded-xl border border-surface-border bg-white" />
            ) : !data || data.items.length === 0 ? (
              <div className="rounded-xl border border-surface-border bg-white p-10 text-center text-xs text-gray-500">
                No complaint cases match your filters.
              </div>
            ) : (
              data.items.map((c) => (
                <Link
                  key={c.id}
                  href={`/modules/incidents/detail?id=${encodeURIComponent(c.id)}`}
                  className="group block rounded-xl border border-surface-border bg-white p-5 shadow-subtle transition-all hover:border-forest-700/40 hover:shadow-card"
                >
                  <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
                    <div className="space-y-1.5 min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-mono text-xs font-semibold text-forest-900">
                          {c.case_number}
                        </span>
                        <span
                          className={cn(
                            "font-mono text-[10px] uppercase px-2 py-0.5 rounded-full",
                            c.severity === "critical" && "bg-red-100 text-red-800",
                            c.severity === "high" && "bg-amber-100 text-amber-800",
                            c.severity === "medium" && "bg-yellow-50 text-yellow-800",
                            c.severity === "low" && "bg-surface-subtle text-gray-600"
                          )}
                        >
                          {c.severity}
                        </span>
                        <span className="font-mono text-[10px] px-2 py-0.5 rounded bg-surface-base text-gray-600">
                          {c.category}
                        </span>
                        <span className="font-mono text-[10px] px-2 py-0.5 rounded bg-forest-50 text-forest-800">
                          {c.status}
                        </span>
                        {c.is_demo_data && (
                          <span className="font-mono text-[10px] px-2 py-0.5 rounded bg-lime-50 text-forest-900 border border-lime-400/40">
                            Synthetic Demo
                          </span>
                        )}
                        {c.urgent_review_required && (
                          <span className="inline-flex items-center gap-1 font-mono text-[10px] px-2 py-0.5 rounded bg-red-50 text-red-700 border border-red-200">
                            <ShieldAlert className="h-3 w-3" />
                            Urgent Safety Review
                          </span>
                        )}
                      </div>

                      <p className="text-sm font-medium text-forest-900">{c.summary}</p>
                      <p className="text-xs text-gray-500">
                        {c.customer_name || "—"} · {c.product_name || "—"} (Lot:{" "}
                        <span className="font-mono">{c.batch_lot_number || "N/A"}</span>) · {c.region || "—"}
                      </p>
                    </div>

                    <div className="flex items-center gap-2 shrink-0 text-xs font-medium text-forest-700 group-hover:text-forest-900">
                      <span>Open Case</span>
                      <ArrowUpRight className="h-4 w-4" />
                    </div>
                  </div>
                </Link>
              ))
            )}
          </div>
        </main>
      </div>
    </div>
  );
}
