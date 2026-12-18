"use client";

import React, { Suspense, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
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
  ArrowLeft,
  Download,
  Sparkles,
  AlertTriangle,
  Plus,
  Loader2,
  CheckCircle2,
  Paperclip,
} from "lucide-react";
import { Sidebar } from "@/components/layout/Sidebar";
import { TopBar } from "@/components/layout/TopBar";
import {
  addTrialObservationApi,
  addTrialPlotApi,
  clearAuthSession,
  downloadTrialPdfReportApi,
  fetchFieldTrialDetail,
  generateTrialAiEvidenceApi,
  getStoredToken,
  getStoredUser,
  updateTrialReportStatusApi,
} from "@/lib/api";
import { cn } from "@/lib/cn";
import type { AiEvidenceResponse, TrialDetailResponse, UserProfile } from "@/types/agroai";

type DetailTab = "analysis" | "plots" | "observations" | "ai";

function FieldTrialDetailContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const trialId = searchParams.get("id") || "";

  const [user, setUser] = useState<UserProfile | null>(null);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [trial, setTrial] = useState<TrialDetailResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [tab, setTab] = useState<DetailTab>("analysis");

  // Plot form
  const [plotForm, setPlotForm] = useState({
    plot_code: "",
    group_type: "treatment" as "control" | "treatment",
    treatment_name: "",
    dosage: "",
    replicate_number: 1,
  });
  const [addingPlot, setAddingPlot] = useState(false);

  // Observation form
  const [obsForm, setObsForm] = useState({
    plot_id: "",
    observation_date: "2026-04-15",
    crop_growth_stage: "",
    pest_incidence_pct: "",
    disease_severity_pct: "",
    yield_kg_ha: "",
    weather_summary: "",
    researcher_notes: "",
  });
  const [obsFile, setObsFile] = useState<File | null>(null);
  const [addingObs, setAddingObs] = useState(false);

  // AI Evidence
  const [aiLoading, setAiLoading] = useState(false);
  const [aiResult, setAiResult] = useState<AiEvidenceResponse | null>(null);

  const loadDetail = async () => {
    if (!trialId) return;
    setLoading(true);
    try {
      const detail = await fetchFieldTrialDetail(trialId);
      setTrial(detail);
      if (detail.plots.length > 0 && !obsForm.plot_id) {
        setObsForm((prev) => ({ ...prev, plot_id: detail.plots[0].id }));
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load trial.");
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
    loadDetail();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [trialId, router]);

  const handleLogout = () => {
    clearAuthSession();
    router.replace("/login");
  };

  const handleAddPlot = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!trial) return;
    setAddingPlot(true);
    try {
      await addTrialPlotApi(trial.id, plotForm);
      setPlotForm({
        plot_code: "",
        group_type: "treatment",
        treatment_name: "",
        dosage: "",
        replicate_number: 1,
      });
      await loadDetail();
    } finally {
      setAddingPlot(false);
    }
  };

  const handleAddObservation = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!trial) return;
    setAddingObs(true);
    try {
      const fd = new FormData();
      fd.append("observation_date", obsForm.observation_date);
      if (obsForm.plot_id) fd.append("plot_id", obsForm.plot_id);
      if (obsForm.crop_growth_stage) fd.append("crop_growth_stage", obsForm.crop_growth_stage);
      if (obsForm.pest_incidence_pct) fd.append("pest_incidence_pct", obsForm.pest_incidence_pct);
      if (obsForm.disease_severity_pct) fd.append("disease_severity_pct", obsForm.disease_severity_pct);
      if (obsForm.yield_kg_ha) fd.append("yield_kg_ha", obsForm.yield_kg_ha);
      if (obsForm.weather_summary) fd.append("weather_summary", obsForm.weather_summary);
      if (obsForm.researcher_notes) fd.append("researcher_notes", obsForm.researcher_notes);
      if (obsFile) fd.append("file", obsFile);

      await addTrialObservationApi(trial.id, fd);
      setObsFile(null);
      setObsForm((prev) => ({
        ...prev,
        crop_growth_stage: "",
        pest_incidence_pct: "",
        disease_severity_pct: "",
        yield_kg_ha: "",
        weather_summary: "",
        researcher_notes: "",
      }));
      await loadDetail();
    } finally {
      setAddingObs(false);
    }
  };

  const handleGenerateAi = async () => {
    if (!trial) return;
    setAiLoading(true);
    try {
      const res = await generateTrialAiEvidenceApi(trial.id);
      setAiResult(res);
    } finally {
      setAiLoading(false);
    }
  };

  const handleReportStatus = async (status: "draft" | "reviewed" | "approved") => {
    if (!trial) return;
    const updated = await updateTrialReportStatusApi(trial.id, status);
    setTrial(updated);
  };

  const canModify = user?.role === "admin" || user?.role === "analyst";
  const isAdmin = user?.role === "admin";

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
          title={trial ? `${trial.trial_code} · ${trial.crop}` : "Field Trial Detail"}
          subtitle={trial?.title || "Module 03 · Field-Trial Evidence"}
          isDemoData={trial?.is_demo_data ?? true}
          onOpenMobileMenu={() => setMobileOpen(true)}
        />

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <Link
              href="/modules/field-trials"
              className="inline-flex items-center gap-1.5 text-xs font-medium text-gray-500 hover:text-forest-900"
            >
              <ArrowLeft className="h-3.5 w-3.5" />
              Back to Field Trials
            </Link>

            {trial && (
              <div className="flex flex-wrap items-center gap-2">
                {isAdmin && trial.report_status !== "approved" && (
                  <button
                    type="button"
                    onClick={() => handleReportStatus("approved")}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-1.5 text-xs font-medium text-emerald-800 hover:bg-emerald-100"
                  >
                    <CheckCircle2 className="h-3.5 w-3.5" />
                    <span>Approve Report</span>
                  </button>
                )}
                <button
                  type="button"
                  onClick={() => downloadTrialPdfReportApi(trial.id, trial.trial_code)}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-forest-900 px-4 py-1.5 text-xs font-medium text-white hover:bg-forest-800"
                >
                  <Download className="h-3.5 w-3.5 text-lime-300" />
                  <span>
                    Download PDF ({trial.report_status === "approved" ? "Approved" : "Draft"})
                  </span>
                </button>
              </div>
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

          {!loading && trial && (
            <>
              {/* Metadata Header Card */}
              <section className="rounded-xl border border-surface-border bg-white p-5 shadow-subtle space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h2 className="text-base font-semibold text-forest-900">{trial.title}</h2>
                  <span
                    className={cn(
                      "font-mono text-[10px] uppercase px-2.5 py-0.5 rounded-full",
                      trial.report_status === "approved"
                        ? "bg-emerald-50 text-emerald-800 border border-emerald-200"
                        : "bg-amber-50 text-amber-800 border border-amber-200"
                    )}
                  >
                    Report: {trial.report_status}
                  </span>
                </div>
                <p className="text-xs text-gray-600">{trial.methodology || "No methodology recorded."}</p>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-2 border-t border-surface-border text-xs">
                  <div>
                    <span className="text-gray-400 block">Product &amp; Active</span>
                    <span className="font-medium text-forest-900">{trial.product_name}</span>
                  </div>
                  <div>
                    <span className="text-gray-400 block">Location</span>
                    <span className="font-medium text-gray-800">{trial.location}</span>
                  </div>
                  <div>
                    <span className="text-gray-400 block">Researcher</span>
                    <span className="font-medium text-gray-800">{trial.responsible_researcher}</span>
                  </div>
                  <div>
                    <span className="text-gray-400 block">Dates</span>
                    <span className="font-mono text-gray-800">
                      {trial.start_date} → {trial.end_date || "Ongoing"}
                    </span>
                  </div>
                </div>
              </section>

              {/* Tabs */}
              <div className="inline-flex flex-wrap rounded-lg border border-surface-border bg-white p-1">
                {[
                  { id: "analysis", label: "Treatment Analysis" },
                  { id: "plots", label: `Plots (${trial.plots.length})` },
                  { id: "observations", label: `Observations (${trial.observations.length})` },
                  { id: "ai", label: "AI Evidence Assistant" },
                ].map((t) => (
                  <button
                    key={t.id}
                    type="button"
                    onClick={() => setTab(t.id as DetailTab)}
                    className={cn(
                      "rounded-md px-3 py-1.5 text-xs font-medium transition-colors",
                      tab === t.id
                        ? "bg-forest-900 text-white"
                        : "text-gray-600 hover:text-forest-900"
                    )}
                  >
                    {t.label}
                  </button>
                ))}
              </div>

              {/* TAB: TREATMENT ANALYSIS */}
              {tab === "analysis" && (
                <div className="space-y-4">
                  {(trial.analysis.missing_data_flags.length > 0 ||
                    trial.analysis.incomparable_conditions.length > 0) && (
                    <div className="rounded-xl border border-amber-200 bg-amber-50/80 p-4 text-xs text-amber-900 space-y-1">
                      <div className="flex items-center gap-2 font-semibold">
                        <AlertTriangle className="h-4 w-4 text-amber-600" />
                        <span>Data Completeness &amp; Comparability Warnings</span>
                      </div>
                      <ul className="list-disc pl-5 space-y-0.5">
                        {trial.analysis.missing_data_flags.map((f, i) => (
                          <li key={`m-${i}`}>{f}</li>
                        ))}
                        {trial.analysis.incomparable_conditions.map((f, i) => (
                          <li key={`c-${i}`}>{f}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
                    <div className="rounded-xl border border-surface-border bg-white p-5 shadow-subtle">
                      <h3 className="text-xs font-semibold text-forest-900 mb-3">
                        Mean Disease Severity (%) by Group
                      </h3>
                      <div className="h-56 w-full">
                        <ResponsiveContainer width="100%" height="100%">
                          <BarChart data={trial.analysis.comparisons}>
                            <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#ECEFED" />
                            <XAxis dataKey="group_name" tick={{ fontSize: 11 }} />
                            <YAxis tick={{ fontSize: 11 }} />
                            <Tooltip />
                            <Bar dataKey="mean_disease_severity_pct" name="Severity %" fill="#0F2D1E" radius={[4, 4, 0, 0]} />
                          </BarChart>
                        </ResponsiveContainer>
                      </div>
                    </div>

                    <div className="rounded-xl border border-surface-border bg-white p-5 shadow-subtle">
                      <h3 className="text-xs font-semibold text-forest-900 mb-3">
                        Mean Yield (kg/ha) by Group
                      </h3>
                      <div className="h-56 w-full">
                        <ResponsiveContainer width="100%" height="100%">
                          <BarChart data={trial.analysis.comparisons}>
                            <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#ECEFED" />
                            <XAxis dataKey="group_name" tick={{ fontSize: 11 }} />
                            <YAxis tick={{ fontSize: 11 }} />
                            <Tooltip />
                            <Bar dataKey="mean_yield_kg_ha" name="Yield kg/ha" fill="#65A30D" radius={[4, 4, 0, 0]} />
                          </BarChart>
                        </ResponsiveContainer>
                      </div>
                    </div>
                  </div>

                  <div className="rounded-xl border border-surface-border bg-white shadow-subtle overflow-hidden">
                    <div className="overflow-x-auto">
                      <table className="w-full text-left text-xs">
                        <thead className="border-b border-surface-border bg-surface-base font-mono text-[10px] uppercase tracking-wider text-gray-500">
                          <tr>
                            <th className="px-4 py-3">Group</th>
                            <th className="px-4 py-3">Type</th>
                            <th className="px-4 py-3">Obs</th>
                            <th className="px-4 py-3">Disease Severity</th>
                            <th className="px-4 py-3">Yield (kg/ha)</th>
                            <th className="px-4 py-3">Abbott Efficacy</th>
                            <th className="px-4 py-3">Yield Gain</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-surface-border">
                          {trial.analysis.comparisons.map((row) => (
                            <tr key={`${row.group_name}-${row.group_type}`}>
                              <td className="px-4 py-3 font-semibold text-forest-900">
                                {row.group_name}
                                {row.dosage && (
                                  <span className="block font-mono text-[11px] font-normal text-gray-400">
                                    {row.dosage}
                                  </span>
                                )}
                              </td>
                              <td className="px-4 py-3 font-mono text-[11px]">{row.group_type}</td>
                              <td className="px-4 py-3 font-mono">{row.observation_count}</td>
                              <td className="px-4 py-3 font-mono">
                                {row.mean_disease_severity_pct !== null && row.mean_disease_severity_pct !== undefined
                                  ? `${row.mean_disease_severity_pct}%`
                                  : "N/A"}
                              </td>
                              <td className="px-4 py-3 font-mono">
                                {row.mean_yield_kg_ha ?? "N/A"}
                              </td>
                              <td className="px-4 py-3 font-mono font-semibold text-forest-900">
                                {row.abbotts_efficacy_pct !== null && row.abbotts_efficacy_pct !== undefined
                                  ? `${row.abbotts_efficacy_pct}%`
                                  : "Not Calculated"}
                              </td>
                              <td className="px-4 py-3 font-mono text-lime-500">
                                {row.yield_gain_pct !== null && row.yield_gain_pct !== undefined
                                  ? `+${row.yield_gain_pct}%`
                                  : "—"}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                </div>
              )}

              {/* TAB: PLOTS */}
              {tab === "plots" && (
                <div className="space-y-4">
                  {canModify && (
                    <form
                      onSubmit={handleAddPlot}
                      className="rounded-xl border border-surface-border bg-white p-4 shadow-subtle grid grid-cols-1 sm:grid-cols-6 gap-3 items-end"
                    >
                      <input
                        type="text"
                        required
                        value={plotForm.plot_code}
                        onChange={(e) => setPlotForm({ ...plotForm, plot_code: e.target.value })}
                        placeholder="Plot Code (e.g. P3)"
                        className="rounded-lg border border-surface-border px-3 py-2 text-xs"
                      />
                      <select
                        value={plotForm.group_type}
                        onChange={(e) =>
                          setPlotForm({ ...plotForm, group_type: e.target.value as "control" | "treatment" })
                        }
                        className="rounded-lg border border-surface-border bg-white px-3 py-2 text-xs"
                      >
                        <option value="control">Control</option>
                        <option value="treatment">Treatment</option>
                      </select>
                      <input
                        type="text"
                        required
                        value={plotForm.treatment_name}
                        onChange={(e) => setPlotForm({ ...plotForm, treatment_name: e.target.value })}
                        placeholder="Treatment Name"
                        className="sm:col-span-2 rounded-lg border border-surface-border px-3 py-2 text-xs"
                      />
                      <input
                        type="text"
                        value={plotForm.dosage}
                        onChange={(e) => setPlotForm({ ...plotForm, dosage: e.target.value })}
                        placeholder="Dosage (e.g. 300 mL/ha)"
                        className="rounded-lg border border-surface-border px-3 py-2 text-xs"
                      />
                      <button
                        type="submit"
                        disabled={addingPlot}
                        className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-forest-900 px-3 py-2 text-xs font-medium text-white hover:bg-forest-800"
                      >
                        <Plus className="h-3.5 w-3.5" />
                        <span>Add Plot</span>
                      </button>
                    </form>
                  )}

                  <div className="rounded-xl border border-surface-border bg-white overflow-hidden shadow-subtle">
                    <table className="w-full text-left text-xs">
                      <thead className="border-b border-surface-border bg-surface-base font-mono text-[10px] uppercase text-gray-500">
                        <tr>
                          <th className="px-4 py-3">Plot</th>
                          <th className="px-4 py-3">Group</th>
                          <th className="px-4 py-3">Treatment</th>
                          <th className="px-4 py-3">Dosage</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-surface-border">
                        {trial.plots.map((p) => (
                          <tr key={p.id}>
                            <td className="px-4 py-3 font-mono font-semibold text-forest-900">{p.plot_code}</td>
                            <td className="px-4 py-3 font-mono">{p.group_type}</td>
                            <td className="px-4 py-3">{p.treatment_name}</td>
                            <td className="px-4 py-3 font-mono text-gray-500">{p.dosage || "—"}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}

              {/* TAB: OBSERVATIONS */}
              {tab === "observations" && (
                <div className="space-y-4">
                  {canModify && (
                    <form
                      onSubmit={handleAddObservation}
                      className="rounded-xl border border-surface-border bg-white p-5 shadow-subtle space-y-3"
                    >
                      <h3 className="text-xs font-semibold text-forest-900">
                        Record Field Observation
                      </h3>
                      <div className="grid grid-cols-1 sm:grid-cols-4 gap-3">
                        <select
                          value={obsForm.plot_id}
                          onChange={(e) => setObsForm({ ...obsForm, plot_id: e.target.value })}
                          className="rounded-lg border border-surface-border bg-white px-3 py-2 text-xs"
                        >
                          <option value="">Select Plot...</option>
                          {trial.plots.map((p) => (
                            <option key={p.id} value={p.id}>
                              {p.plot_code} ({p.treatment_name})
                            </option>
                          ))}
                        </select>
                        <input
                          type="date"
                          required
                          value={obsForm.observation_date}
                          onChange={(e) => setObsForm({ ...obsForm, observation_date: e.target.value })}
                          className="rounded-lg border border-surface-border px-3 py-2 text-xs"
                        />
                        <input
                          type="text"
                          value={obsForm.crop_growth_stage}
                          onChange={(e) => setObsForm({ ...obsForm, crop_growth_stage: e.target.value })}
                          placeholder="Growth Stage (e.g. R3)"
                          className="rounded-lg border border-surface-border px-3 py-2 text-xs"
                        />
                        <input
                          type="number"
                          step="0.1"
                          value={obsForm.disease_severity_pct}
                          onChange={(e) => setObsForm({ ...obsForm, disease_severity_pct: e.target.value })}
                          placeholder="Disease Severity %"
                          className="rounded-lg border border-surface-border px-3 py-2 text-xs"
                        />
                        <input
                          type="number"
                          step="0.1"
                          value={obsForm.yield_kg_ha}
                          onChange={(e) => setObsForm({ ...obsForm, yield_kg_ha: e.target.value })}
                          placeholder="Yield (kg/ha)"
                          className="rounded-lg border border-surface-border px-3 py-2 text-xs"
                        />
                        <input
                          type="text"
                          value={obsForm.weather_summary}
                          onChange={(e) => setObsForm({ ...obsForm, weather_summary: e.target.value })}
                          placeholder="Weather (e.g. 26C, 75% RH)"
                          className="rounded-lg border border-surface-border px-3 py-2 text-xs"
                        />
                        <input
                          type="text"
                          value={obsForm.researcher_notes}
                          onChange={(e) => setObsForm({ ...obsForm, researcher_notes: e.target.value })}
                          placeholder="Researcher Notes"
                          className="sm:col-span-2 rounded-lg border border-surface-border px-3 py-2 text-xs"
                        />
                      </div>
                      <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
                        <input
                          type="file"
                          accept=".png,.jpg,.jpeg,.pdf,.csv,.txt"
                          onChange={(e) => setObsFile(e.target.files?.[0] || null)}
                          className="text-xs text-gray-500"
                        />
                        <button
                          type="submit"
                          disabled={addingObs}
                          className="inline-flex items-center gap-2 rounded-lg bg-forest-900 px-4 py-2 text-xs font-medium text-white hover:bg-forest-800"
                        >
                          {addingObs && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                          <span>Save Observation</span>
                        </button>
                      </div>
                    </form>
                  )}

                  <div className="rounded-xl border border-surface-border bg-white divide-y divide-surface-border shadow-subtle">
                    {trial.observations.map((o) => (
                      <div key={o.id} className="p-4 text-xs space-y-1">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <div className="flex items-center gap-2">
                            <span className="font-mono font-semibold text-forest-900">
                              {o.observation_date}
                            </span>
                            <span className="font-mono text-[11px] bg-surface-base px-2 py-0.5 rounded">
                              {o.plot_code || "Unassigned"} · {o.treatment_name || "—"}
                            </span>
                          </div>
                          {o.has_attachment && (
                            <span className="inline-flex items-center gap-1 font-mono text-[11px] text-forest-700">
                              <Paperclip className="h-3 w-3" />
                              {o.attachment_name}
                            </span>
                          )}
                        </div>
                        <div className="text-gray-700">
                          Stage: {o.crop_growth_stage || "—"} · Disease Severity:{" "}
                          <span className="font-mono">{o.disease_severity_pct ?? "N/A"}%</span> · Yield:{" "}
                          <span className="font-mono">{o.yield_kg_ha ?? "N/A"} kg/ha</span>
                        </div>
                        {o.researcher_notes && (
                          <p className="text-gray-500">{o.researcher_notes}</p>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* TAB: AI EVIDENCE ASSISTANT */}
              {tab === "ai" && (
                <div className="rounded-xl border border-surface-border bg-white p-5 shadow-subtle space-y-4">
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-surface-border pb-3">
                    <div>
                      <h3 className="text-sm font-semibold text-forest-900">
                        AI Field-Trial Evidence Assistant (Qwen3 1.7B)
                      </h3>
                      <p className="text-xs text-gray-500">
                        Synthesizes recorded observations &amp; calculated efficacy without inventing missing data.
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={handleGenerateAi}
                      disabled={aiLoading}
                      className="inline-flex items-center gap-2 rounded-lg bg-forest-900 px-4 py-2 text-xs font-medium text-white hover:bg-forest-800 disabled:opacity-60"
                    >
                      {aiLoading ? (
                        <Loader2 className="h-3.5 w-3.5 animate-spin" />
                      ) : (
                        <Sparkles className="h-3.5 w-3.5 text-lime-300" />
                      )}
                      <span>{aiLoading ? "Synthesizing..." : "Generate Draft Evidence"}</span>
                    </button>
                  </div>

                  {aiResult && (
                    <div className="space-y-3">
                      <span className="inline-block font-mono text-[10px] uppercase px-2 py-0.5 rounded bg-forest-50 text-forest-900">
                        Mode: {aiResult.ai_mode}
                      </span>
                      <div className="whitespace-pre-line text-xs leading-relaxed text-gray-800">
                        {aiResult.summary}
                      </div>
                      <p className="rounded bg-surface-base px-3 py-2 text-[11px] text-gray-500">
                        {aiResult.disclaimer}
                      </p>
                    </div>
                  )}
                </div>
              )}
            </>
          )}
        </main>
      </div>
    </div>
  );
}

export default function FieldTrialDetailPage() {
  return (
    <Suspense
      fallback={
        <div className="min-h-screen bg-surface-base p-8 text-center text-xs text-gray-500">
          Loading field trial...
        </div>
      }
    >
      <FieldTrialDetailContent />
    </Suspense>
  );
}
