"use client";

import React, { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import gsap from "gsap";
import {
  Upload,
  Search,
  FileText,
  MessageSquare,
  GitCompare,
  AlertTriangle,
  CheckCircle2,
  ArrowUpRight,
  Info,
  Loader2,
  BookOpen,
} from "lucide-react";
import { Sidebar } from "@/components/layout/Sidebar";
import { TopBar } from "@/components/layout/TopBar";
import {
  askRegulatoryQuestionApi,
  clearAuthSession,
  compareRegulatoryDocumentsApi,
  fetchAiHealth,
  fetchRegulatoryDocuments,
  getStoredToken,
  getStoredUser,
  uploadRegulatoryDocument,
} from "@/lib/api";
import { cn } from "@/lib/cn";
import type {
  AiHealthStatus,
  CompareResponse,
  RegulatoryDocumentSummary,
  RegulatoryQAResponse,
  UserProfile,
} from "@/types/agroai";

type ActiveTab = "library" | "qa" | "compare";

export default function RegulatoryModulePage() {
  const router = useRouter();
  const rootRef = useRef<HTMLDivElement>(null);

  const [user, setUser] = useState<UserProfile | null>(null);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [activeTab, setActiveTab] = useState<ActiveTab>("library");

  // Library state
  const [docs, setDocs] = useState<RegulatoryDocumentSummary[]>([]);
  const [isDemoMode, setIsDemoMode] = useState(true);
  const [aiHealth, setAiHealth] = useState<AiHealthStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [docTypeFilter, setDocTypeFilter] = useState("All");

  // Upload state
  const [showUpload, setShowUpload] = useState(false);
  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const [uploadTitle, setUploadTitle] = useState("");
  const [uploadType, setUploadType] = useState("EPA_Label");
  const [uploadJurisdiction, setUploadJurisdiction] = useState("EU / EFSA");
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [uploadSuccess, setUploadSuccess] = useState<string | null>(null);

  // Q&A state
  const [qaQuestion, setQaQuestion] = useState("");
  const [qaDocId, setQaDocId] = useState<string>("");
  const [qaLoading, setQaLoading] = useState(false);
  const [qaResult, setQaResult] = useState<RegulatoryQAResponse | null>(null);
  const [qaError, setQaError] = useState<string | null>(null);

  // Compare state
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [compareLoading, setCompareLoading] = useState(false);
  const [compareResult, setCompareResult] = useState<CompareResponse | null>(null);
  const [compareError, setCompareError] = useState<string | null>(null);

  const loadLibrary = async (q = search, dt = docTypeFilter) => {
    setLoading(true);
    try {
      const [res, health] = await Promise.all([
        fetchRegulatoryDocuments({ search: q, doc_type: dt }),
        fetchAiHealth().catch(() => null),
      ]);
      setDocs(res.items);
      setIsDemoMode(res.is_demo_mode);
      if (health) setAiHealth(health);
      if (selectedIds.length === 0 && res.items.length >= 2) {
        setSelectedIds([res.items[0].id, res.items[1].id]);
      }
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
    loadLibrary("", "All");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [router]);

  useEffect(() => {
    if (!rootRef.current) return;
    const ctx = gsap.context(() => {
      gsap.from(".gsap-reg-in", {
        y: 12,
        opacity: 0,
        duration: 0.45,
        stagger: 0.06,
        ease: "power2.out",
        clearProps: "transform",
      });
    }, rootRef);
    return () => ctx.revert();
  }, [activeTab]);

  const handleLogout = () => {
    clearAuthSession();
    router.replace("/login");
  };

  const handleUploadSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setUploadError(null);
    setUploadSuccess(null);

    if (!uploadFile) {
      setUploadError("Please select a PDF file to upload.");
      return;
    }
    if (!uploadFile.name.toLowerCase().endsWith(".pdf")) {
      setUploadError("Only PDF files (.pdf) are accepted.");
      return;
    }
    if (uploadFile.size > 15 * 1024 * 1024) {
      setUploadError("File exceeds the 15 MB limit.");
      return;
    }

    const formData = new FormData();
    formData.append("file", uploadFile);
    formData.append("title", uploadTitle.trim() || uploadFile.name.replace(/\.pdf$/i, ""));
    formData.append("doc_type", uploadType);
    formData.append("jurisdiction", uploadJurisdiction);

    setUploading(true);
    try {
      const created = await uploadRegulatoryDocument(formData);
      setUploadSuccess(`Processed "${created.title}" (${created.page_count} pages).`);
      setUploadFile(null);
      setUploadTitle("");
      setShowUpload(false);
      await loadLibrary(search, docTypeFilter);
    } catch (err) {
      setUploadError(err instanceof Error ? err.message : "Upload failed.");
    } finally {
      setUploading(false);
    }
  };

  const handleAskQuestion = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!qaQuestion.trim()) return;
    setQaLoading(true);
    setQaError(null);
    try {
      const res = await askRegulatoryQuestionApi(qaQuestion.trim(), qaDocId || undefined);
      setQaResult(res);
    } catch (err) {
      setQaError(err instanceof Error ? err.message : "Q&A request failed.");
    } finally {
      setQaLoading(false);
    }
  };

  const handleCompare = async () => {
    if (selectedIds.length < 2) {
      setCompareError("Select at least 2 documents to compare.");
      return;
    }
    setCompareLoading(true);
    setCompareError(null);
    try {
      const res = await compareRegulatoryDocumentsApi(selectedIds);
      setCompareResult(res);
    } catch (err) {
      setCompareError(err instanceof Error ? err.message : "Comparison failed.");
    } finally {
      setCompareLoading(false);
    }
  };

  const toggleSelectDoc = (id: string) => {
    setSelectedIds((prev) =>
      prev.includes(id)
        ? prev.filter((x) => x !== id)
        : prev.length < 4
        ? [...prev, id]
        : prev
    );
  };

  const canUpload = user?.role === "admin" || user?.role === "analyst";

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
          title="Regulatory & Product Document Intelligence"
          subtitle="Module 01 · SDS, EPA/EU Labels, MRL & Dossier Compliance"
          isDemoData={isDemoMode}
          onOpenMobileMenu={() => setMobileOpen(true)}
        />

        <main
          ref={rootRef}
          className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto space-y-5"
        >
          {/* Explicit AI Mode Banner */}
          {aiHealth?.connected ? (
            <div className="gsap-reg-in flex items-start sm:items-center justify-between gap-3 rounded-lg border border-forest-700/20 bg-forest-50 px-4 py-2.5 text-xs text-forest-900">
              <div className="flex items-start sm:items-center gap-2.5">
                <span className="h-2 w-2 shrink-0 rounded-full bg-lime-500 mt-1 sm:mt-0" />
                <span>
                  <strong>{aiHealth.label}</strong> — {aiHealth.message}
                </span>
              </div>
              <span className="hidden sm:inline-block shrink-0 font-mono text-[10px] uppercase tracking-wider px-2 py-0.5 rounded bg-white border border-forest-700/20 text-forest-800">
                {aiHealth.provider} · {aiHealth.model}
              </span>
            </div>
          ) : (
            <div className="gsap-reg-in flex items-start sm:items-center justify-between gap-3 rounded-lg border border-amber-200 bg-amber-50/70 px-4 py-2.5 text-xs text-amber-900">
              <div className="flex items-start sm:items-center gap-2.5">
                <Info className="h-4 w-4 shrink-0 text-amber-600 mt-0.5 sm:mt-0" />
                <span>
                  <strong>{aiHealth?.label || "AI Unavailable — DEMO MODE"}</strong> —{" "}
                  {aiHealth?.message ||
                    "Live AI provider unreachable. PDF parsing and storage remain live; extraction & Q&A use deterministic demo synthesis."}
                </span>
              </div>
              <span className="hidden sm:inline-block shrink-0 font-mono text-[10px] uppercase tracking-wider px-2 py-0.5 rounded bg-white border border-amber-200">
                {aiHealth?.status || "unavailable"}
              </span>
            </div>
          )}

          {/* Header Actions & Tabs */}
          <div className="gsap-reg-in flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="inline-flex rounded-lg border border-surface-border bg-white p-1">
              {[
                { id: "library", label: "Document Library", icon: FileText },
                { id: "qa", label: "Regulatory Q&A", icon: MessageSquare },
                { id: "compare", label: "Compare & Conflicts", icon: GitCompare },
              ].map((tab) => {
                const Icon = tab.icon;
                const active = activeTab === tab.id;
                return (
                  <button
                    key={tab.id}
                    type="button"
                    onClick={() => setActiveTab(tab.id as ActiveTab)}
                    className={cn(
                      "inline-flex items-center gap-2 rounded-md px-3 py-1.5 text-xs font-medium transition-colors",
                      active
                        ? "bg-forest-900 text-white"
                        : "text-gray-600 hover:text-forest-900"
                    )}
                  >
                    <Icon className="h-3.5 w-3.5" />
                    <span>{tab.label}</span>
                  </button>
                );
              })}
            </div>

            {canUpload && (
              <button
                type="button"
                onClick={() => setShowUpload((v) => !v)}
                className="inline-flex items-center justify-center gap-2 rounded-lg bg-forest-900 px-4 py-2 text-xs font-medium text-white hover:bg-forest-800 transition-colors"
              >
                <Upload className="h-3.5 w-3.5 text-lime-300" />
                <span>Upload Regulatory PDF</span>
              </button>
            )}
          </div>

          {/* Upload Status Messages */}
          {uploadSuccess && (
            <div className="flex items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs text-emerald-800">
              <CheckCircle2 className="h-4 w-4 shrink-0" />
              <span>{uploadSuccess}</span>
            </div>
          )}

          {/* Upload Drawer / Panel */}
          {showUpload && (
            <form
              onSubmit={handleUploadSubmit}
              className="gsap-reg-in rounded-xl border border-surface-border bg-white p-5 shadow-subtle space-y-4"
            >
              <div className="flex items-center justify-between border-b border-surface-border pb-3">
                <div>
                  <h2 className="text-sm font-semibold text-forest-900">
                    Upload PDF to Private Storage (`agroai-documents`)
                  </h2>
                  <p className="text-xs text-gray-500">
                    Validates PDF signature, extracts page text, and indexes regulatory fields.
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => setShowUpload(false)}
                  className="text-xs text-gray-400 hover:text-gray-700"
                >
                  Cancel
                </button>
              </div>

              {uploadError && (
                <div className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
                  {uploadError}
                </div>
              )}

              <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
                <div className="space-y-1">
                  <label className="block text-xs font-medium text-gray-700">
                    Document Title
                  </label>
                  <input
                    type="text"
                    required
                    value={uploadTitle}
                    onChange={(e) => setUploadTitle(e.target.value)}
                    placeholder="e.g. Azoxystrobin 250 SC — EU Label"
                    className="w-full rounded-lg border border-surface-border px-3 py-2 text-xs focus:border-forest-700 focus:outline-none"
                  />
                </div>
                <div className="space-y-1">
                  <label className="block text-xs font-medium text-gray-700">
                    Document Type
                  </label>
                  <select
                    value={uploadType}
                    onChange={(e) => setUploadType(e.target.value)}
                    className="w-full rounded-lg border border-surface-border bg-white px-3 py-2 text-xs focus:border-forest-700 focus:outline-none"
                  >
                    <option value="EPA_Label">Product Label (EPA / EU)</option>
                    <option value="SDS">Safety Data Sheet (SDS)</option>
                    <option value="MRL_Notice">MRL Notice</option>
                    <option value="Registration">Registration Dossier</option>
                  </select>
                </div>
                <div className="space-y-1">
                  <label className="block text-xs font-medium text-gray-700">
                    Jurisdiction
                  </label>
                  <input
                    type="text"
                    required
                    value={uploadJurisdiction}
                    onChange={(e) => setUploadJurisdiction(e.target.value)}
                    placeholder="EU / EFSA, US EPA, Brazil MAPA"
                    className="w-full rounded-lg border border-surface-border px-3 py-2 text-xs focus:border-forest-700 focus:outline-none"
                  />
                </div>
              </div>

              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pt-2">
                <input
                  type="file"
                  accept="application/pdf,.pdf"
                  onChange={(e) => setUploadFile(e.target.files?.[0] || null)}
                  className="text-xs text-gray-600 file:mr-3 file:rounded-md file:border file:border-surface-border file:bg-surface-base file:px-3 file:py-1.5 file:text-xs file:font-medium file:text-forest-900 hover:file:bg-surface-subtle"
                />
                <button
                  type="submit"
                  disabled={uploading}
                  className="inline-flex items-center justify-center gap-2 rounded-lg bg-forest-900 px-4 py-2 text-xs font-medium text-white hover:bg-forest-800 disabled:opacity-60"
                >
                  {uploading && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                  <span>{uploading ? "Uploading & Extracting..." : "Upload & Process"}</span>
                </button>
              </div>
            </form>
          )}

          {/* TAB 1: LIBRARY */}
          {activeTab === "library" && (
            <div className="gsap-reg-in space-y-4">
              <div className="flex flex-col sm:flex-row gap-3">
                <div className="relative flex-1">
                  <Search className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-gray-400" />
                  <input
                    type="text"
                    value={search}
                    onChange={(e) => {
                      setSearch(e.target.value);
                      loadLibrary(e.target.value, docTypeFilter);
                    }}
                    placeholder="Search by product name, title, jurisdiction, or formulation..."
                    className="w-full rounded-lg border border-surface-border bg-white py-2 pl-9 pr-3 text-xs text-gray-900 placeholder:text-gray-400 focus:border-forest-700 focus:outline-none"
                  />
                </div>

                <select
                  value={docTypeFilter}
                  onChange={(e) => {
                    setDocTypeFilter(e.target.value);
                    loadLibrary(search, e.target.value);
                  }}
                  className="rounded-lg border border-surface-border bg-white px-3 py-2 text-xs text-gray-700 focus:border-forest-700 focus:outline-none"
                >
                  <option value="All">All Types</option>
                  <option value="EPA_Label">Product Labels</option>
                  <option value="SDS">Safety Data Sheets</option>
                  <option value="MRL_Notice">MRL Notices</option>
                  <option value="Registration">Registrations</option>
                </select>
              </div>

              <div className="overflow-hidden rounded-xl border border-surface-border bg-white shadow-subtle">
                {loading ? (
                  <div className="p-8 text-center text-xs text-gray-500">
                    Loading regulatory library...
                  </div>
                ) : docs.length === 0 ? (
                  <div className="p-10 text-center text-xs text-gray-500">
                    No matching regulatory documents found.
                  </div>
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs">
                      <thead className="border-b border-surface-border bg-surface-base font-mono text-[10px] uppercase tracking-wider text-gray-500">
                        <tr>
                          <th className="px-4 py-3 w-10">Cmp</th>
                          <th className="px-4 py-3">Document &amp; Product</th>
                          <th className="px-4 py-3">Jurisdiction</th>
                          <th className="px-4 py-3">MRL / PHI</th>
                          <th className="px-4 py-3">Status</th>
                          <th className="px-4 py-3 text-right">Action</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-surface-border">
                        {docs.map((doc) => {
                          const checked = selectedIds.includes(doc.id);
                          return (
                            <tr
                              key={doc.id}
                              className="hover:bg-surface-base/70 transition-colors"
                            >
                              <td className="px-4 py-3.5">
                                <input
                                  type="checkbox"
                                  checked={checked}
                                  onChange={() => toggleSelectDoc(doc.id)}
                                  aria-label={`Select ${doc.title} for comparison`}
                                  className="h-3.5 w-3.5 rounded border-gray-300 text-forest-900 focus:ring-forest-700"
                                />
                              </td>
                              <td className="px-4 py-3.5">
                                <Link
                                  href={`/modules/regulatory/detail?id=${encodeURIComponent(doc.id)}`}
                                  className="font-semibold text-forest-900 hover:underline"
                                >
                                  {doc.title}
                                </Link>
                                <div className="mt-0.5 text-[11px] text-gray-500">
                                  {doc.product_name || "—"} · {doc.formulation || doc.doc_type} ·{" "}
                                  <span className="font-mono">{doc.page_count}p</span>
                                </div>
                              </td>
                              <td className="px-4 py-3.5 text-gray-700">
                                {doc.jurisdiction}
                              </td>
                              <td className="px-4 py-3.5">
                                <div className="text-gray-800 truncate max-w-[220px]">
                                  {doc.mrl || "—"}
                                </div>
                                <div className="font-mono text-[11px] text-gray-400 truncate max-w-[220px]">
                                  PHI: {doc.phi || "—"}
                                </div>
                              </td>
                              <td className="px-4 py-3.5">
                                <span
                                  className={cn(
                                    "inline-flex items-center gap-1 rounded-full px-2 py-0.5 font-mono text-[10px]",
                                    doc.status === "processed"
                                      ? "bg-lime-50 text-forest-900 border border-lime-400/40"
                                      : doc.status === "failed"
                                      ? "bg-red-50 text-red-700 border border-red-200"
                                      : "bg-amber-50 text-amber-700 border border-amber-200"
                                  )}
                                >
                                  {doc.status}
                                </span>
                              </td>
                              <td className="px-4 py-3.5 text-right">
                                <Link
                                  href={`/modules/regulatory/detail?id=${encodeURIComponent(doc.id)}`}
                                  className="inline-flex items-center gap-1 font-medium text-forest-700 hover:text-forest-900"
                                >
                                  <span>Inspect</span>
                                  <ArrowUpRight className="h-3.5 w-3.5" />
                                </Link>
                              </td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* TAB 2: AI Q&A */}
          {activeTab === "qa" && (
            <div className="gsap-reg-in grid grid-cols-1 gap-4 lg:grid-cols-12">
              <div className="lg:col-span-5 rounded-xl border border-surface-border bg-white p-5 shadow-subtle space-y-4">
                <div>
                  <h2 className="text-sm font-semibold text-forest-900">
                    Regulatory Question &amp; Answer
                  </h2>
                  <p className="text-xs text-gray-500">
                    Query indexed dossiers with page-level citation traceability.
                  </p>
                </div>

                <form onSubmit={handleAskQuestion} className="space-y-3">
                  <div className="space-y-1">
                    <label className="block text-xs font-medium text-gray-700">
                      Scope
                    </label>
                    <select
                      value={qaDocId}
                      onChange={(e) => setQaDocId(e.target.value)}
                      className="w-full rounded-lg border border-surface-border bg-white px-3 py-2 text-xs focus:border-forest-700 focus:outline-none"
                    >
                      <option value="">All Indexed Documents ({docs.length})</option>
                      {docs.map((d) => (
                        <option key={d.id} value={d.id}>
                          {d.title}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="space-y-1">
                    <label className="block text-xs font-medium text-gray-700">
                      Question
                    </label>
                    <textarea
                      rows={4}
                      required
                      value={qaQuestion}
                      onChange={(e) => setQaQuestion(e.target.value)}
                      placeholder="e.g. What is the MRL and PHI for Azoxystrobin on wheat grain?"
                      className="w-full rounded-lg border border-surface-border p-3 text-xs focus:border-forest-700 focus:outline-none"
                    />
                  </div>

                  <button
                    type="submit"
                    disabled={qaLoading}
                    className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-forest-900 px-4 py-2 text-xs font-medium text-white hover:bg-forest-800 disabled:opacity-60"
                  >
                    {qaLoading && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                    <span>{qaLoading ? "Searching Citations..." : "Ask Regulatory AI"}</span>
                  </button>
                </form>
              </div>

              <div className="lg:col-span-7 rounded-xl border border-surface-border bg-white p-5 shadow-subtle">
                {qaError && (
                  <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-xs text-red-700">
                    {qaError}
                  </div>
                )}

                {!qaResult ? (
                  <div className="flex h-full min-h-[220px] flex-col items-center justify-center text-center text-xs text-gray-400">
                    <BookOpen className="h-6 w-6 mb-2 text-gray-300" />
                    <p>Ask a question to inspect grounded excerpts and page citations.</p>
                  </div>
                ) : (
                  <div className="space-y-4">
                    <div className="flex items-center justify-between border-b border-surface-border pb-3">
                      <span className="font-mono text-[10px] uppercase tracking-wider text-gray-500">
                        Response ·{" "}
                        {qaResult.ai_mode === "live_local_ai"
                          ? "LIVE LOCAL AI"
                          : qaResult.ai_mode === "live_cloud_ai"
                          ? "LIVE CLOUD AI"
                          : qaResult.is_demo_mode
                          ? "DEMO MODE"
                          : "LIVE QWEN"}
                      </span>
                      <span className="font-mono text-[10px] px-2 py-0.5 rounded bg-lime-50 text-forest-900 border border-lime-400/40">
                        {qaResult.citations.length} Citation(s)
                      </span>
                    </div>

                    <div className="whitespace-pre-line text-xs leading-relaxed text-gray-800">
                      {qaResult.answer}
                    </div>

                    <p className="rounded-md bg-surface-base px-3 py-2 text-[11px] text-gray-500">
                      {qaResult.disclaimer}
                    </p>

                    {qaResult.citations.length > 0 && (
                      <div className="space-y-2 pt-2">
                        <p className="font-mono text-[10px] uppercase tracking-wider text-gray-400">
                          Source References
                        </p>
                        {qaResult.citations.map((c, idx) => (
                          <Link
                            key={`${c.document_id}-${c.page_number}-${idx}`}
                            href={`/modules/regulatory/detail?id=${encodeURIComponent(c.document_id)}`}
                            className="block rounded-lg border border-surface-border bg-surface-base p-3 hover:border-forest-700/40 transition-colors"
                          >
                            <div className="flex items-center justify-between text-[11px] font-semibold text-forest-900">
                              <span>{c.document_title}</span>
                              <span className="font-mono text-forest-700">
                                Page {c.page_number}
                              </span>
                            </div>
                            <p className="mt-1 text-[11px] text-gray-600 line-clamp-2">
                              {c.snippet}
                            </p>
                          </Link>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>
          )}

          {/* TAB 3: COMPARE */}
          {activeTab === "compare" && (
            <div className="gsap-reg-in space-y-4">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 rounded-xl border border-surface-border bg-white p-4 shadow-subtle">
                <div className="text-xs text-gray-600">
                  Selected{" "}
                  <span className="font-mono font-semibold text-forest-900">
                    {selectedIds.length}
                  </span>{" "}
                  document(s) from the Library (select 2–4 checkboxes to compare).
                </div>
                <button
                  type="button"
                  onClick={handleCompare}
                  disabled={compareLoading || selectedIds.length < 2}
                  className="inline-flex items-center justify-center gap-2 rounded-lg bg-forest-900 px-4 py-2 text-xs font-medium text-white hover:bg-forest-800 disabled:opacity-50"
                >
                  {compareLoading && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                  <span>Run Conflict Comparison</span>
                </button>
              </div>

              {compareError && (
                <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-xs text-red-700">
                  {compareError}
                </div>
              )}

              {compareResult && (
                <div className="rounded-xl border border-surface-border bg-white shadow-subtle overflow-hidden">
                  <div className="flex items-center justify-between border-b border-surface-border px-5 py-3.5 bg-surface-base">
                    <span className="text-xs font-semibold text-forest-900">
                      Side-by-Side Regulatory Matrix
                    </span>
                    <span
                      className={cn(
                        "inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 font-mono text-[11px]",
                        compareResult.conflict_count > 0
                          ? "bg-amber-50 text-amber-800 border border-amber-200"
                          : "bg-lime-50 text-forest-900 border border-lime-400/40"
                      )}
                    >
                      <AlertTriangle className="h-3 w-3" />
                      {compareResult.conflict_count} Conflict(s) Detected
                    </span>
                  </div>

                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs">
                      <thead className="border-b border-surface-border bg-white font-mono text-[10px] uppercase tracking-wider text-gray-500">
                        <tr>
                          <th className="px-4 py-3 w-48">Field</th>
                          <th className="px-4 py-3 w-32">Status</th>
                          {compareResult.documents.map((d) => (
                            <th key={d.id} className="px-4 py-3 min-w-[200px]">
                              {d.title}
                            </th>
                          ))}
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-surface-border">
                        {compareResult.comparisons.map((row) => (
                          <tr
                            key={row.field}
                            className={row.has_conflict ? "bg-amber-50/40" : ""}
                          >
                            <td className="px-4 py-3 font-medium text-forest-900">
                              {row.label}
                            </td>
                            <td className="px-4 py-3">
                              <span
                                className={cn(
                                  "inline-flex rounded px-2 py-0.5 font-mono text-[10px]",
                                  row.has_conflict
                                    ? "bg-amber-100 text-amber-800"
                                    : "bg-lime-50 text-forest-800"
                                )}
                              >
                                {row.has_conflict ? "Conflict" : "Consistent"}
                              </span>
                            </td>
                            {compareResult.documents.map((d) => (
                              <td
                                key={d.id}
                                className="px-4 py-3 text-gray-700 align-top"
                              >
                                {row.values_by_doc[d.id] || "—"}
                              </td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
