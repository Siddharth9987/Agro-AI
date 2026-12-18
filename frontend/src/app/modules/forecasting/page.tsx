"use client";

import React, { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import gsap from "gsap";
import {
  ResponsiveContainer,
  ComposedChart,
  Line,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from "recharts";
import {
  TrendingUp,
  Upload,
  Download,
  AlertTriangle,
  CheckCircle2,
  Package,
  Info,
  Loader2,
  Sparkles,
} from "lucide-react";
import { Sidebar } from "@/components/layout/Sidebar";
import { TopBar } from "@/components/layout/TopBar";
import {
  clearAuthSession,
  downloadForecastReportApi,
  fetchForecastingOverview,
  generateForecastsApi,
  getStoredToken,
  getStoredUser,
  importSalesFileApi,
} from "@/lib/api";
import { cn } from "@/lib/cn";
import type { ForecastingOverviewResponse, UserProfile } from "@/types/agroai";

export default function ForecastingModulePage() {
  const router = useRouter();
  const rootRef = useRef<HTMLDivElement>(null);

  const [user, setUser] = useState<UserProfile | null>(null);
  const [mobileOpen, setMobileOpen] = useState(false);

  const [data, setData] = useState<ForecastingOverviewResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Filters
  const [sku, setSku] = useState("All");
  const [region, setRegion] = useState("All");
  const [crop, setCrop] = useState("All");
  const [horizon, setHorizon] = useState(6);

  // Actions
  const [generating, setGenerating] = useState(false);
  const [includeAi, setIncludeAi] = useState(false);
  const [aiExplanation, setAiExplanation] = useState<string | null>(null);
  const [aiMode, setAiMode] = useState<string>("statistical_only");

  // Import state
  const [showImport, setShowImport] = useState(false);
  const [importFile, setImportFile] = useState<File | null>(null);
  const [importing, setImporting] = useState(false);
  const [importMessage, setImportMessage] = useState<string | null>(null);
  const [importError, setImportError] = useState<string | null>(null);

  const loadData = async (
    nextSku = sku,
    nextRegion = region,
    nextCrop = crop,
    nextHorizon = horizon
  ) => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetchForecastingOverview({
        product_sku: nextSku,
        region: nextRegion,
        crop: nextCrop,
        horizon_months: nextHorizon,
      });
      setData(res);
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to load forecasts.";
      if (msg.toLowerCase().includes("expired") || msg.toLowerCase().includes("credentials")) {
        clearAuthSession();
        router.replace("/login");
        return;
      }
      setError(msg);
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
    loadData();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [router]);

  useEffect(() => {
    if (!data || !rootRef.current) return;
    const ctx = gsap.context(() => {
      gsap.from(".gsap-fc-in", {
        y: 12,
        opacity: 0,
        duration: 0.45,
        stagger: 0.05,
        ease: "power2.out",
        clearProps: "transform",
      });
    }, rootRef);
    return () => ctx.revert();
  }, [data]);

  const handleLogout = () => {
    clearAuthSession();
    router.replace("/login");
  };

  const handleGenerate = async () => {
    setGenerating(true);
    setAiExplanation(null);
    try {
      const res = await generateForecastsApi({
        product_sku: sku === "All" ? undefined : sku,
        region: region === "All" ? undefined : region,
        crop: crop === "All" ? undefined : crop,
        horizon_months: horizon,
        include_ai_explanation: includeAi,
      });
      setData(res.overview);
      setAiExplanation(res.ai_explanation || null);
      setAiMode(res.ai_mode);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Forecast generation failed.");
    } finally {
      setGenerating(false);
    }
  };

  const handleImportSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setImportError(null);
    setImportMessage(null);
    if (!importFile) {
      setImportError("Select a .csv or .xlsx file first.");
      return;
    }
    setImporting(true);
    try {
      const res = await importSalesFileApi(importFile);
      setImportMessage(res.message);
      setImportFile(null);
      setShowImport(false);
      await loadData();
    } catch (err) {
      setImportError(err instanceof Error ? err.message : "Import failed.");
    } finally {
      setImporting(false);
    }
  };

  const handleDownloadTemplate = () => {
    const sample =
      "product_sku,product_name,crop,region,season,period_month,actual_volume_mt,current_inventory_mt,lead_time_days\n" +
      "SKU-AZX-250,Azoxystrobin 250 SC,Wheat & Soybeans,EU Central,Kharif / Summer,2026-06,192.5,185,28\n";
    const blob = new Blob([sample], { type: "text/csv" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "agroai-sales-import-template.csv";
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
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
          title="Seasonal Demand & Inventory Forecasting"
          subtitle="Module 02 · Statistical Seasonal Projections & Safety-Stock Planning"
          isDemoData={data?.is_demo_data ?? true}
          onOpenMobileMenu={() => setMobileOpen(true)}
        />

        <main
          ref={rootRef}
          className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto space-y-5"
        >
          {data && (
            <div className="gsap-fc-in flex items-start sm:items-center justify-between gap-3 rounded-lg border border-lime-400/40 bg-lime-50/70 px-4 py-2.5 text-xs text-forest-900">
              <div className="flex items-start sm:items-center gap-2.5">
                <Info className="h-4 w-4 shrink-0 text-lime-500 mt-0.5 sm:mt-0" />
                <span>{data.data_notice}</span>
              </div>
              <span className="hidden sm:inline-block shrink-0 font-mono text-[10px] uppercase tracking-wider px-2 py-0.5 rounded bg-white border border-lime-400/40">
                {data.metrics.forecast_method}
              </span>
            </div>
          )}

          {importMessage && (
            <div className="flex items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs text-emerald-800">
              <CheckCircle2 className="h-4 w-4 shrink-0" />
              <span>{importMessage}</span>
            </div>
          )}

          {/* Controls Bar */}
          <div className="gsap-fc-in rounded-xl border border-surface-border bg-white p-4 shadow-subtle space-y-3">
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <select
                value={sku}
                onChange={(e) => {
                  setSku(e.target.value);
                  loadData(e.target.value, region, crop, horizon);
                }}
                className="rounded-lg border border-surface-border bg-white px-3 py-2 text-xs text-gray-700 focus:border-forest-700 focus:outline-none"
              >
                <option value="All">All Product SKUs</option>
                {(data?.available_skus || []).map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>

              <select
                value={region}
                onChange={(e) => {
                  setRegion(e.target.value);
                  loadData(sku, e.target.value, crop, horizon);
                }}
                className="rounded-lg border border-surface-border bg-white px-3 py-2 text-xs text-gray-700 focus:border-forest-700 focus:outline-none"
              >
                <option value="All">All Regions</option>
                {(data?.available_regions || []).map((r) => (
                  <option key={r} value={r}>
                    {r}
                  </option>
                ))}
              </select>

              <select
                value={crop}
                onChange={(e) => {
                  setCrop(e.target.value);
                  loadData(sku, region, e.target.value, horizon);
                }}
                className="rounded-lg border border-surface-border bg-white px-3 py-2 text-xs text-gray-700 focus:border-forest-700 focus:outline-none"
              >
                <option value="All">All Crops</option>
                {(data?.available_crops || []).map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>

              <select
                value={horizon}
                onChange={(e) => {
                  const h = Number(e.target.value);
                  setHorizon(h);
                  loadData(sku, region, crop, h);
                }}
                className="rounded-lg border border-surface-border bg-white px-3 py-2 text-xs text-gray-700 focus:border-forest-700 focus:outline-none"
              >
                <option value={3}>Forecast Horizon: 3 Months</option>
                <option value={6}>Forecast Horizon: 6 Months</option>
                <option value={12}>Forecast Horizon: 12 Months</option>
              </select>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-surface-border">
              <label className="inline-flex items-center gap-2 text-xs text-gray-600 cursor-pointer">
                <input
                  type="checkbox"
                  checked={includeAi}
                  onChange={(e) => setIncludeAi(e.target.checked)}
                  className="h-3.5 w-3.5 rounded border-gray-300 text-forest-900"
                />
                <Sparkles className="h-3.5 w-3.5 text-lime-500" />
                <span>Include Qwen3 1.7B executive summary</span>
              </label>

              <div className="flex flex-wrap items-center gap-2">
                {canModify && (
                  <button
                    type="button"
                    onClick={() => setShowImport((v) => !v)}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-surface-border bg-white px-3 py-1.5 text-xs font-medium text-gray-700 hover:bg-surface-subtle"
                  >
                    <Upload className="h-3.5 w-3.5" />
                    <span>Import CSV / Excel</span>
                  </button>
                )}

                <button
                  type="button"
                  onClick={() =>
                    downloadForecastReportApi({
                      product_sku: sku,
                      region,
                      crop,
                      horizon_months: horizon,
                    })
                  }
                  className="inline-flex items-center gap-1.5 rounded-lg border border-surface-border bg-white px-3 py-1.5 text-xs font-medium text-gray-700 hover:bg-surface-subtle"
                >
                  <Download className="h-3.5 w-3.5" />
                  <span>Download Report</span>
                </button>

                {canModify && (
                  <button
                    type="button"
                    onClick={handleGenerate}
                    disabled={generating}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-forest-900 px-4 py-1.5 text-xs font-medium text-white hover:bg-forest-800 disabled:opacity-60"
                  >
                    {generating ? (
                      <Loader2 className="h-3.5 w-3.5 animate-spin" />
                    ) : (
                      <TrendingUp className="h-3.5 w-3.5 text-lime-300" />
                    )}
                    <span>{generating ? "Forecasting..." : "Run & Save Forecast"}</span>
                  </button>
                )}
              </div>
            </div>
          </div>

          {/* Import Panel */}
          {showImport && (
            <form
              onSubmit={handleImportSubmit}
              className="rounded-xl border border-surface-border bg-white p-5 shadow-subtle space-y-3"
            >
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="text-sm font-semibold text-forest-900">
                    Import Historical Sales (.csv or .xlsx)
                  </h2>
                  <p className="text-xs text-gray-500">
                    Required columns: product_sku, product_name, crop, region, season, period_month (YYYY-MM), actual_volume_mt
                  </p>
                </div>
                <button
                  type="button"
                  onClick={handleDownloadTemplate}
                  className="text-xs font-medium text-forest-700 hover:underline"
                >
                  Download CSV Template
                </button>
              </div>
              {importError && (
                <div className="rounded-lg border border-red-200 bg-red-50 p-2.5 text-xs text-red-700">
                  {importError}
                </div>
              )}
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <input
                  type="file"
                  accept=".csv,.xlsx"
                  onChange={(e) => setImportFile(e.target.files?.[0] || null)}
                  className="text-xs text-gray-600 file:mr-3 file:rounded-md file:border file:border-surface-border file:bg-surface-base file:px-3 file:py-1.5 file:text-xs file:font-medium file:text-forest-900"
                />
                <button
                  type="submit"
                  disabled={importing}
                  className="inline-flex items-center gap-2 rounded-lg bg-forest-900 px-4 py-2 text-xs font-medium text-white hover:bg-forest-800 disabled:opacity-60"
                >
                  {importing && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                  <span>{importing ? "Validating..." : "Import Records"}</span>
                </button>
              </div>
            </form>
          )}

          {loading && (
            <div className="h-64 animate-pulse rounded-xl border border-surface-border bg-white" />
          )}

          {!loading && error && (
            <div className="rounded-xl border border-red-200 bg-white p-6 text-center text-xs text-red-700">
              {error}
            </div>
          )}

          {!loading && data && (
            <>
              {/* Summary KPIs */}
              <section className="gsap-fc-in grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
                <div className="rounded-xl border border-surface-border bg-white p-4 shadow-subtle">
                  <span className="text-xs text-gray-500">Historical Actual Volume</span>
                  <p className="mt-2 font-mono text-2xl font-semibold text-forest-900 tabular-nums">
                    {data.metrics.total_historical_mt.toLocaleString()} MT
                  </p>
                  <span className="font-mono text-[11px] text-gray-400">Actuals</span>
                </div>

                <div className="rounded-xl border border-surface-border bg-white p-4 shadow-subtle">
                  <span className="text-xs text-gray-500">Next 3M Predicted Demand</span>
                  <p className="mt-2 font-mono text-2xl font-semibold text-lime-500 tabular-nums">
                    {data.metrics.next_3m_predicted_mt.toLocaleString()} MT
                  </p>
                  <span className="font-mono text-[11px] text-gray-400">Statistical Forecast</span>
                </div>

                <div className="rounded-xl border border-surface-border bg-white p-4 shadow-subtle">
                  <span className="text-xs text-gray-500">Stockout Risk SKUs</span>
                  <p className="mt-2 font-mono text-2xl font-semibold text-amber-700 tabular-nums">
                    {data.metrics.stockout_risk_count}
                  </p>
                  <span className="font-mono text-[11px] text-gray-400">Reorder Required</span>
                </div>

                <div className="rounded-xl border border-surface-border bg-white p-4 shadow-subtle">
                  <span className="text-xs text-gray-500">Excess Inventory SKUs</span>
                  <p className="mt-2 font-mono text-2xl font-semibold text-forest-700 tabular-nums">
                    {data.metrics.excess_inventory_count}
                  </p>
                  <span className="font-mono text-[11px] text-gray-400">Overstock Alert</span>
                </div>
              </section>

              {/* Optional Qwen3 Narrative */}
              {aiExplanation && (
                <div className="gsap-fc-in rounded-xl border border-forest-700/20 bg-white p-5 shadow-subtle space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-forest-900">
                      <Sparkles className="h-3.5 w-3.5 text-lime-500" />
                      Executive Forecast Summary
                    </span>
                    <span className="font-mono text-[10px] uppercase tracking-wider px-2 py-0.5 rounded bg-forest-50 text-forest-800">
                      {aiMode}
                    </span>
                  </div>
                  <div className="whitespace-pre-line text-xs leading-relaxed text-gray-700">
                    {aiExplanation}
                  </div>
                </div>
              )}

              {/* Actual vs Predicted Chart */}
              <section className="gsap-fc-in rounded-xl border border-surface-border bg-white p-5 shadow-subtle">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-4">
                  <div>
                    <h2 className="text-sm font-semibold text-forest-900">
                      Historical Actuals vs. Statistical Forecast (MT)
                    </h2>
                    <p className="text-xs text-gray-500">
                      Solid dark line = actual historical demand · Dashed lime line = predicted demand with confidence band
                    </p>
                  </div>
                  <div className="flex items-center gap-4 font-mono text-[11px] text-gray-500">
                    <span className="inline-flex items-center gap-1.5">
                      <span className="h-2 w-2 rounded-full bg-forest-900" />
                      Actual (MT)
                    </span>
                    <span className="inline-flex items-center gap-1.5">
                      <span className="h-2 w-2 rounded-full bg-lime-500" />
                      Predicted (MT)
                    </span>
                  </div>
                </div>

                <div className="h-72 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <ComposedChart
                      data={data.time_series}
                      margin={{ top: 8, right: 12, left: -16, bottom: 0 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#ECEFED" />
                      <XAxis
                        dataKey="period"
                        axisLine={false}
                        tickLine={false}
                        tick={{ fill: "#6B7280", fontSize: 11, fontFamily: "var(--font-mono)" }}
                      />
                      <YAxis
                        axisLine={false}
                        tickLine={false}
                        tick={{ fill: "#9CA3AF", fontSize: 11, fontFamily: "var(--font-mono)" }}
                      />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "#FFFFFF",
                          border: "1px solid #E3E6E3",
                          borderRadius: "8px",
                          fontSize: "12px",
                        }}
                      />
                      <Area
                        type="monotone"
                        dataKey="upper_bound_mt"
                        name="Upper Bound (MT)"
                        stroke="none"
                        fill="#ECFCCB"
                        fillOpacity={0.6}
                      />
                      <Line
                        type="monotone"
                        dataKey="actual_volume_mt"
                        name="Actual Demand (MT)"
                        stroke="#0F2D1E"
                        strokeWidth={2.5}
                        dot={{ r: 3, fill: "#0F2D1E" }}
                        connectNulls={false}
                      />
                      <Line
                        type="monotone"
                        dataKey="predicted_volume_mt"
                        name="Predicted Demand (MT)"
                        stroke="#65A30D"
                        strokeWidth={2.5}
                        strokeDasharray="5 4"
                        dot={{ r: 3, fill: "#65A30D" }}
                        connectNulls={false}
                      />
                    </ComposedChart>
                  </ResponsiveContainer>
                </div>
              </section>

              {/* Inventory Requirements & Risk Alerts Table */}
              <section className="gsap-fc-in rounded-xl border border-surface-border bg-white shadow-subtle overflow-hidden">
                <div className="flex items-center justify-between border-b border-surface-border px-5 py-3.5 bg-surface-base">
                  <div className="flex items-center gap-2">
                    <Package className="h-4 w-4 text-forest-700" />
                    <h2 className="text-xs font-semibold text-forest-900">
                      Inventory Requirements &amp; Risk Alerts
                    </h2>
                  </div>
                  <span className="font-mono text-[11px] text-gray-500">
                    {data.inventory_alerts.length} SKU-Region Plan(s)
                  </span>
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="border-b border-surface-border bg-white font-mono text-[10px] uppercase tracking-wider text-gray-500">
                      <tr>
                        <th className="px-4 py-3">Product &amp; Region</th>
                        <th className="px-4 py-3">3M Forecast</th>
                        <th className="px-4 py-3">On-Hand</th>
                        <th className="px-4 py-3">Safety Stock</th>
                        <th className="px-4 py-3">Coverage</th>
                        <th className="px-4 py-3">Rec. Order</th>
                        <th className="px-4 py-3">Risk Status</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-surface-border">
                      {data.inventory_alerts.map((al) => (
                        <tr key={`${al.product_sku}-${al.region}`} className="hover:bg-surface-base/60">
                          <td className="px-4 py-3.5">
                            <div className="font-semibold text-forest-900">{al.product_name}</div>
                            <div className="font-mono text-[11px] text-gray-400">
                              {al.product_sku} · {al.region} · {al.crop}
                            </div>
                          </td>
                          <td className="px-4 py-3.5 font-mono tabular-nums text-gray-800">
                            {al.next_3m_forecast_mt} MT
                          </td>
                          <td className="px-4 py-3.5 font-mono tabular-nums text-gray-800">
                            {al.current_inventory_mt} MT
                          </td>
                          <td className="px-4 py-3.5 font-mono tabular-nums text-gray-600">
                            {al.safety_stock_mt} MT
                          </td>
                          <td className="px-4 py-3.5 font-mono tabular-nums text-gray-600">
                            {al.coverage_days}d
                          </td>
                          <td className="px-4 py-3.5 font-mono font-semibold tabular-nums text-forest-900">
                            {al.recommended_order_mt} MT
                          </td>
                          <td className="px-4 py-3.5">
                            <span
                              className={cn(
                                "inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 font-mono text-[10px]",
                                al.risk_status === "stockout_risk" &&
                                  "bg-amber-50 text-amber-800 border border-amber-200",
                                al.risk_status === "excess_inventory" &&
                                  "bg-blue-50 text-blue-800 border border-blue-200",
                                al.risk_status === "optimal" &&
                                  "bg-lime-50 text-forest-900 border border-lime-400/40"
                              )}
                            >
                              {al.risk_status === "stockout_risk" && (
                                <AlertTriangle className="h-3 w-3" />
                              )}
                              {al.risk_status}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>
            </>
          )}
        </main>
      </div>
    </div>
  );
}
