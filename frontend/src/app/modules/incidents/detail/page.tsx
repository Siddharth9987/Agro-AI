"use client";

import React, { Suspense, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
import {
  ArrowLeft,
  Download,
  Loader2,
  Paperclip,
  ShieldAlert,
  Sparkles,
} from "lucide-react";
import { Sidebar } from "@/components/layout/Sidebar";
import { TopBar } from "@/components/layout/TopBar";
import {
  addIncidentEventApi,
  clearAuthSession,
  downloadIncidentPdfReportApi,
  fetchIncidentDetail,
  generateIncidentAiEvidenceApi,
  getStoredToken,
  getStoredUser,
  updateIncidentCaseApi,
} from "@/lib/api";
import type {
  IncidentAiEvidenceResponse,
  IncidentCaseDetail,
  UserProfile,
} from "@/types/agroai";

function IncidentDetailContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const caseId = searchParams.get("id") || "";

  const [user, setUser] = useState<UserProfile | null>(null);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [detail, setDetail] = useState<IncidentCaseDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Investigation form
  const [invForm, setInvForm] = useState({
    status: "open",
    severity: "medium",
    assigned_to: "",
    root_cause: "",
    capa_actions: "",
    resolution_details: "",
    customer_communication: "",
  });
  const [savingInv, setSavingInv] = useState(false);

  // Timeline event form
  const [eventNote, setEventNote] = useState("");
  const [eventFile, setEventFile] = useState<File | null>(null);
  const [addingEvent, setAddingEvent] = useState(false);

  // AI Evidence
  const [aiLoading, setAiLoading] = useState(false);
  const [aiResult, setAiResult] = useState<IncidentAiEvidenceResponse | null>(null);

  const loadCase = async () => {
    if (!caseId) return;
    setLoading(true);
    try {
      const res = await fetchIncidentDetail(caseId);
      setDetail(res);
      setInvForm({
        status: res.status,
        severity: res.severity,
        assigned_to: res.assigned_to || "",
        root_cause: res.root_cause || "",
        capa_actions: res.capa_actions || "",
        resolution_details: res.resolution_details || "",
        customer_communication: res.customer_communication || "",
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load case.");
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
    loadCase();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [caseId, router]);

  const handleLogout = () => {
    clearAuthSession();
    router.replace("/login");
  };

  const handleSaveInvestigation = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!detail) return;
    setSavingInv(true);
    try {
      const updated = await updateIncidentCaseApi(detail.id, invForm);
      setDetail(updated);
    } finally {
      setSavingInv(false);
    }
  };

  const handleAddEvent = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!detail || !eventNote.trim()) return;
    setAddingEvent(true);
    try {
      const fd = new FormData();
      fd.append("note", eventNote.trim());
      fd.append("event_type", "investigation_note");
      if (eventFile) fd.append("file", eventFile);
      await addIncidentEventApi(detail.id, fd);
      setEventNote("");
      setEventFile(null);
      await loadCase();
    } finally {
      setAddingEvent(false);
    }
  };

  const handleAiEvidence = async () => {
    if (!detail) return;
    setAiLoading(true);
    try {
      const res = await generateIncidentAiEvidenceApi(detail.id);
      setAiResult(res);
    } finally {
      setAiLoading(false);
    }
  };

  const canModify = user?.role === "admin" || user?.role === "analyst";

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
          title={detail ? `${detail.case_number} · ${detail.category}` : "Incident Case Detail"}
          subtitle="Module 04 · Investigation, Safety Triage & CAPA"
          isDemoData={detail?.is_demo_data ?? true}
          onOpenMobileMenu={() => setMobileOpen(true)}
        />

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <Link
              href="/modules/incidents"
              className="inline-flex items-center gap-1.5 text-xs font-medium text-gray-500 hover:text-forest-900"
            >
              <ArrowLeft className="h-3.5 w-3.5" />
              Back to Incidents Overview
            </Link>

            {detail && (
              <button
                type="button"
                onClick={() => downloadIncidentPdfReportApi(detail.id, detail.case_number)}
                className="inline-flex items-center gap-1.5 rounded-lg bg-forest-900 px-4 py-1.5 text-xs font-medium text-white hover:bg-forest-800"
              >
                <Download className="h-3.5 w-3.5 text-lime-300" />
                <span>Download PDF Case Report</span>
              </button>
            )}
          </div>

          {loading && (
            <div className="h-64 animate-pulse rounded-xl border border-surface-border bg-white" />
          )}

          {!loading && error && (
            <div className="rounded-xl border border-red-200 bg-white p-8 text-center text-xs text-red-700">
              {error}
            </div>
          )}

          {!loading && detail && (
            <>
              {detail.urgent_review_required && (
                <div className="flex items-start gap-3 rounded-xl border border-red-200 bg-red-50 p-4 text-xs text-red-900">
                  <ShieldAlert className="h-5 w-5 shrink-0 text-red-600" />
                  <div>
                    <p className="font-semibold">
                      URGENT HUMAN STEWARDSHIP REVIEW REQUIRED
                    </p>
                    <p className="mt-0.5">
                      Safety flags detected: {detail.safety_flags.join(", ") || "Escalated"}. AI never clears safety or provides medical advice.
                    </p>
                  </div>
                </div>
              )}

              <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
                {/* Left: Case Details & Investigation Form */}
                <div className="lg:col-span-7 space-y-5">
                  <section className="rounded-xl border border-surface-border bg-white p-5 shadow-subtle space-y-3">
                    <h2 className="text-sm font-semibold text-forest-900">
                      {detail.summary}
                    </h2>
                    <p className="text-xs leading-relaxed text-gray-700">
                      {detail.description}
                    </p>
                    <dl className="grid grid-cols-2 sm:grid-cols-3 gap-3 pt-3 border-t border-surface-border text-xs">
                      <div>
                        <dt className="text-gray-400">Customer</dt>
                        <dd className="font-medium text-gray-900">{detail.customer_name || "—"}</dd>
                      </div>
                      <div>
                        <dt className="text-gray-400">Product / Batch</dt>
                        <dd className="font-medium text-gray-900">
                          {detail.product_name || "—"} ({detail.batch_lot_number || "N/A"})
                        </dd>
                      </div>
                      <div>
                        <dt className="text-gray-400">Region / Date</dt>
                        <dd className="font-mono text-gray-800">
                          {detail.region || "—"} · {detail.incident_date || "—"}
                        </dd>
                      </div>
                    </dl>
                    {detail.ai_reasoning && (
                      <p className="rounded bg-surface-base px-3 py-2 text-[11px] text-gray-600">
                        <strong>Triage Reasoning:</strong> {detail.ai_reasoning}
                      </p>
                    )}
                  </section>

                  <form
                    onSubmit={handleSaveInvestigation}
                    className="rounded-xl border border-surface-border bg-white p-5 shadow-subtle space-y-3"
                  >
                    <h3 className="text-sm font-semibold text-forest-900">
                      Investigation &amp; CAPA Resolution
                    </h3>
                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                      <select
                        disabled={!canModify}
                        value={invForm.status}
                        onChange={(e) => setInvForm({ ...invForm, status: e.target.value })}
                        className="rounded-lg border border-surface-border bg-white px-3 py-2 text-xs"
                      >
                        <option value="open">Open</option>
                        <option value="under_investigation">Under Investigation</option>
                        <option value="awaiting_information">Awaiting Information</option>
                        <option value="resolved">Resolved</option>
                        <option value="closed">Closed</option>
                      </select>
                      <select
                        disabled={!canModify}
                        value={invForm.severity}
                        onChange={(e) => setInvForm({ ...invForm, severity: e.target.value })}
                        className="rounded-lg border border-surface-border bg-white px-3 py-2 text-xs"
                      >
                        <option value="low">Low</option>
                        <option value="medium">Medium</option>
                        <option value="high">High</option>
                        <option value="critical">Critical</option>
                      </select>
                      <input
                        disabled={!canModify}
                        type="text"
                        value={invForm.assigned_to}
                        onChange={(e) => setInvForm({ ...invForm, assigned_to: e.target.value })}
                        placeholder="Assigned Investigator"
                        className="rounded-lg border border-surface-border px-3 py-2 text-xs"
                      />
                    </div>
                    <textarea
                      disabled={!canModify}
                      rows={2}
                      value={invForm.root_cause}
                      onChange={(e) => setInvForm({ ...invForm, root_cause: e.target.value })}
                      placeholder="Root-cause findings..."
                      className="w-full rounded-lg border border-surface-border p-2.5 text-xs"
                    />
                    <textarea
                      disabled={!canModify}
                      rows={2}
                      value={invForm.capa_actions}
                      onChange={(e) => setInvForm({ ...invForm, capa_actions: e.target.value })}
                      placeholder="Corrective & Preventive Actions (CAPA)..."
                      className="w-full rounded-lg border border-surface-border p-2.5 text-xs"
                    />
                    <textarea
                      disabled={!canModify}
                      rows={2}
                      value={invForm.resolution_details}
                      onChange={(e) => setInvForm({ ...invForm, resolution_details: e.target.value })}
                      placeholder="Resolution details & customer communication..."
                      className="w-full rounded-lg border border-surface-border p-2.5 text-xs"
                    />
                    {canModify && (
                      <div className="flex justify-end">
                        <button
                          type="submit"
                          disabled={savingInv}
                          className="inline-flex items-center gap-2 rounded-lg bg-forest-900 px-4 py-2 text-xs font-medium text-white hover:bg-forest-800 disabled:opacity-60"
                        >
                          {savingInv && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                          <span>Save Investigation</span>
                        </button>
                      </div>
                    )}
                  </form>
                </div>

                {/* Right: AI Evidence Assistant & Investigation Timeline */}
                <div className="lg:col-span-5 space-y-5">
                  <section className="rounded-xl border border-surface-border bg-white p-5 shadow-subtle space-y-3">
                    <div className="flex items-center justify-between">
                      <h3 className="text-sm font-semibold text-forest-900">
                        AI Evidence Assistant
                      </h3>
                      <button
                        type="button"
                        onClick={handleAiEvidence}
                        disabled={aiLoading}
                        className="inline-flex items-center gap-1.5 rounded-lg bg-forest-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-forest-800 disabled:opacity-60"
                      >
                        {aiLoading ? (
                          <Loader2 className="h-3.5 w-3.5 animate-spin" />
                        ) : (
                          <Sparkles className="h-3.5 w-3.5 text-lime-300" />
                        )}
                        <span>Analyze Patterns</span>
                      </button>
                    </div>
                    {aiResult && (
                      <div className="space-y-2 text-xs">
                        <span className="inline-block font-mono text-[10px] uppercase px-2 py-0.5 rounded bg-forest-50 text-forest-900">
                          {aiResult.ai_mode}
                        </span>
                        <div className="whitespace-pre-line text-gray-800 leading-relaxed">
                          {aiResult.summary}
                        </div>
                        {aiResult.recurring_patterns.length > 0 && (
                          <div className="pt-2 border-t border-surface-border">
                            <p className="font-semibold text-forest-900 mb-1">
                              Related Historical Cases:
                            </p>
                            <ul className="list-disc pl-4 space-y-0.5 text-gray-600">
                              {aiResult.recurring_patterns.map((p, idx) => (
                                <li key={idx}>{p}</li>
                              ))}
                            </ul>
                          </div>
                        )}
                        <p className="rounded bg-surface-base p-2 text-[11px] text-gray-500">
                          {aiResult.disclaimer}
                        </p>
                      </div>
                    )}
                  </section>

                  <section className="rounded-xl border border-surface-border bg-white p-5 shadow-subtle space-y-3">
                    <h3 className="text-sm font-semibold text-forest-900">
                      Investigation Timeline
                    </h3>
                    {canModify && (
                      <form onSubmit={handleAddEvent} className="space-y-2 pb-3 border-b border-surface-border">
                        <textarea
                          rows={2}
                          required
                          value={eventNote}
                          onChange={(e) => setEventNote(e.target.value)}
                          placeholder="Add investigation note or evidence update..."
                          className="w-full rounded-lg border border-surface-border p-2.5 text-xs"
                        />
                        <div className="flex items-center justify-between gap-2">
                          <input
                            type="file"
                            accept=".png,.jpg,.jpeg,.pdf,.csv,.txt"
                            onChange={(e) => setEventFile(e.target.files?.[0] || null)}
                            className="text-[11px] text-gray-500"
                          />
                          <button
                            type="submit"
                            disabled={addingEvent}
                            className="inline-flex items-center gap-1.5 rounded-lg bg-forest-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-forest-800"
                          >
                            {addingEvent && <Loader2 className="h-3 w-3 animate-spin" />}
                            <span>Add Note</span>
                          </button>
                        </div>
                      </form>
                    )}

                    <div className="space-y-3 max-h-80 overflow-y-auto">
                      {detail.events.map((ev) => (
                        <div key={ev.id} className="text-xs border-l-2 border-forest-700/30 pl-3 space-y-0.5">
                          <div className="flex items-center justify-between text-[11px] text-gray-400 font-mono">
                            <span>{ev.event_type}</span>
                            <span>{ev.created_at.slice(0, 16).replace("T", " ")}</span>
                          </div>
                          <p className="text-gray-800">{ev.note}</p>
                          {ev.has_attachment && (
                            <span className="inline-flex items-center gap-1 font-mono text-[11px] text-forest-700">
                              <Paperclip className="h-3 w-3" />
                              {ev.attachment_name}
                            </span>
                          )}
                        </div>
                      ))}
                    </div>
                  </section>
                </div>
              </div>
            </>
          )}
        </main>
      </div>
    </div>
  );
}

export default function IncidentDetailPage() {
  return (
    <Suspense
      fallback={
        <div className="min-h-screen bg-surface-base p-8 text-center text-xs text-gray-500">
          Loading incident case...
        </div>
      }
    >
      <IncidentDetailContent />
    </Suspense>
  );
}
