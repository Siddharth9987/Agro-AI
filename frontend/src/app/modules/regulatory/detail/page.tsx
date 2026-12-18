"use client";

import React, { Suspense, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
import {
  ArrowLeft,
  FileText,
  Loader2,
  Send,
  ShieldAlert,
  CheckCircle2,
} from "lucide-react";
import { Sidebar } from "@/components/layout/Sidebar";
import { TopBar } from "@/components/layout/TopBar";
import {
  askRegulatoryQuestionApi,
  clearAuthSession,
  fetchRegulatoryDocumentDetail,
  fetchRegulatoryPdfBlobUrl,
  getStoredToken,
  getStoredUser,
} from "@/lib/api";
import type {
  RegulatoryDocumentDetail,
  RegulatoryQAResponse,
  UserProfile,
} from "@/types/agroai";

function RegulatoryDetailContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const docId = searchParams.get("id") || "";

  const [user, setUser] = useState<UserProfile | null>(null);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [doc, setDoc] = useState<RegulatoryDocumentDetail | null>(null);
  const [pdfUrl, setPdfUrl] = useState<string | null>(null);
  const [pdfNote, setPdfNote] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [question, setQuestion] = useState("");
  const [qaLoading, setQaLoading] = useState(false);
  const [qaResult, setQaResult] = useState<RegulatoryQAResponse | null>(null);

  useEffect(() => {
    const token = getStoredToken();
    if (!token) {
      router.replace("/login");
      return;
    }
    setUser(getStoredUser());

    if (!docId) {
      setError("No document ID specified.");
      setLoading(false);
      return;
    }

    let revokedUrl: string | null = null;

    (async () => {
      try {
        const detail = await fetchRegulatoryDocumentDetail(docId);
        setDoc(detail);
        if (detail.has_pdf_in_storage) {
          try {
            const url = await fetchRegulatoryPdfBlobUrl(docId);
            revokedUrl = url;
            setPdfUrl(url);
          } catch (pdfErr) {
            setPdfNote(
              pdfErr instanceof Error
                ? pdfErr.message
                : "PDF preview unavailable."
            );
          }
        } else {
          setPdfNote(
            "Seeded demonstration record — upload a PDF in the Library to preview live binary files from Supabase Storage."
          );
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load document.");
      } finally {
        setLoading(false);
      }
    })();

    return () => {
      if (revokedUrl) URL.revokeObjectURL(revokedUrl);
    };
  }, [docId, router]);

  const handleLogout = () => {
    clearAuthSession();
    router.replace("/login");
  };

  const handleAsk = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!question.trim() || !doc) return;
    setQaLoading(true);
    try {
      const res = await askRegulatoryQuestionApi(question.trim(), doc.id);
      setQaResult(res);
    } finally {
      setQaLoading(false);
    }
  };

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
          title={doc?.title || "Document Inspection"}
          subtitle="Module 01 · Extracted Regulatory Intelligence & PDF Preview"
          isDemoData={doc?.extraction_mode !== "live_qwen"}
          onOpenMobileMenu={() => setMobileOpen(true)}
        />

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto space-y-5">
          <Link
            href="/modules/regulatory"
            className="inline-flex items-center gap-1.5 text-xs font-medium text-gray-500 hover:text-forest-900"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Regulatory Library
          </Link>

          {loading && (
            <div className="rounded-xl border border-surface-border bg-white p-10 text-center text-xs text-gray-500">
              Loading document intelligence...
            </div>
          )}

          {!loading && error && (
            <div className="rounded-xl border border-red-200 bg-white p-8 text-center text-xs text-red-700">
              {error}
            </div>
          )}

          {!loading && doc && (
            <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
              {/* Left: PDF Preview */}
              <div className="lg:col-span-6 rounded-xl border border-surface-border bg-white overflow-hidden shadow-subtle flex flex-col min-h-[540px]">
                <div className="flex items-center justify-between border-b border-surface-border px-4 py-3 bg-surface-base">
                  <div className="flex items-center gap-2 text-xs font-semibold text-forest-900">
                    <FileText className="h-4 w-4 text-forest-700" />
                    <span>{doc.file_name || "Document Preview"}</span>
                  </div>
                  <span className="font-mono text-[11px] text-gray-500">
                    {doc.page_count} page(s)
                  </span>
                </div>

                {pdfUrl ? (
                  <iframe
                    src={pdfUrl}
                    title={doc.title}
                    className="w-full flex-1 min-h-[500px]"
                  />
                ) : (
                  <div className="flex flex-1 flex-col items-center justify-center p-8 text-center text-xs text-gray-500 space-y-2">
                    <FileText className="h-8 w-8 text-gray-300" />
                    <p className="max-w-sm">{pdfNote}</p>
                  </div>
                )}
              </div>

              {/* Right: Extracted Fields & Document Q&A */}
              <div className="lg:col-span-6 space-y-5">
                <div className="rounded-xl border border-surface-border bg-white p-5 shadow-subtle space-y-4">
                  <div className="flex items-center justify-between border-b border-surface-border pb-3">
                    <h2 className="text-sm font-semibold text-forest-900">
                      Extracted Regulatory Metadata
                    </h2>
                    <span className="font-mono text-[10px] uppercase tracking-wider px-2 py-0.5 rounded bg-lime-50 text-forest-900 border border-lime-400/40">
                      {doc.extraction_mode}
                    </span>
                  </div>

                  <dl className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
                    <div>
                      <dt className="text-gray-400">Product Name</dt>
                      <dd className="mt-0.5 font-semibold text-forest-900">
                        {doc.product_name || "—"}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-gray-400">Formulation</dt>
                      <dd className="mt-0.5 font-medium text-gray-800">
                        {doc.formulation || "—"}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-gray-400">Maximum Residue Limit (MRL)</dt>
                      <dd className="mt-0.5 font-medium text-gray-800">
                        {doc.mrl || "—"}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-gray-400">Pre-Harvest Interval (PHI)</dt>
                      <dd className="mt-0.5 font-medium text-gray-800">
                        {doc.phi || "—"}
                      </dd>
                    </div>
                  </dl>

                  <div className="pt-2 border-t border-surface-border">
                    <h3 className="text-xs font-semibold text-gray-700 mb-1.5">
                      Active Ingredients
                    </h3>
                    <div className="flex flex-wrap gap-2">
                      {doc.active_ingredients.map((ai, i) => (
                        <span
                          key={i}
                          className="rounded-md border border-surface-border bg-surface-base px-2.5 py-1 font-mono text-[11px] text-forest-900"
                        >
                          {ai.name} · {ai.concentration}
                        </span>
                      ))}
                    </div>
                  </div>

                  <div className="pt-2 border-t border-surface-border space-y-2">
                    <h3 className="flex items-center gap-1.5 text-xs font-semibold text-gray-700">
                      <ShieldAlert className="h-3.5 w-3.5 text-amber-600" />
                      Hazard Statements
                    </h3>
                    <ul className="space-y-1 text-xs text-gray-600">
                      {doc.hazard_statements.map((h, i) => (
                        <li key={i}>• {h}</li>
                      ))}
                    </ul>
                  </div>

                  <div className="pt-2 border-t border-surface-border space-y-2">
                    <h3 className="flex items-center gap-1.5 text-xs font-semibold text-gray-700">
                      <CheckCircle2 className="h-3.5 w-3.5 text-forest-700" />
                      Safety Precautions
                    </h3>
                    <ul className="space-y-1 text-xs text-gray-600">
                      {doc.safety_precautions.map((p, i) => (
                        <li key={i}>• {p}</li>
                      ))}
                    </ul>
                  </div>

                  <div className="pt-2 border-t border-surface-border">
                    <h3 className="text-xs font-semibold text-gray-700 mb-1.5">
                      Country &amp; Regulatory References
                    </h3>
                    <div className="flex flex-wrap gap-1.5">
                      {doc.regulatory_refs.map((r, i) => (
                        <span
                          key={i}
                          className="rounded bg-forest-50 px-2 py-0.5 font-mono text-[11px] text-forest-800"
                        >
                          {r}
                        </span>
                      ))}
                    </div>
                  </div>
                </div>

                {/* Scoped Document Q&A */}
                <div className="rounded-xl border border-surface-border bg-white p-5 shadow-subtle space-y-3">
                  <h2 className="text-sm font-semibold text-forest-900">
                    Ask About This Document
                  </h2>
                  <form onSubmit={handleAsk} className="flex gap-2">
                    <input
                      type="text"
                      required
                      value={question}
                      onChange={(e) => setQuestion(e.target.value)}
                      placeholder="Ask about MRL, PHI, PPE, or hazards..."
                      className="flex-1 rounded-lg border border-surface-border px-3 py-2 text-xs focus:border-forest-700 focus:outline-none"
                    />
                    <button
                      type="submit"
                      disabled={qaLoading}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-forest-900 px-3.5 py-2 text-xs font-medium text-white hover:bg-forest-800 disabled:opacity-60"
                    >
                      {qaLoading ? (
                        <Loader2 className="h-3.5 w-3.5 animate-spin" />
                      ) : (
                        <Send className="h-3.5 w-3.5" />
                      )}
                      <span>Ask</span>
                    </button>
                  </form>

                  {qaResult && (
                    <div className="rounded-lg border border-surface-border bg-surface-base p-3.5 text-xs space-y-2">
                      <div className="whitespace-pre-line text-gray-800 leading-relaxed">
                        {qaResult.answer}
                      </div>
                      <p className="text-[11px] text-gray-500">
                        {qaResult.disclaimer}
                      </p>
                    </div>
                  )}
                </div>
              </div>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}

export default function RegulatoryDetailPage() {
  return (
    <Suspense
      fallback={
        <div className="min-h-screen bg-surface-base p-8 text-center text-xs text-gray-500">
          Loading document...
        </div>
      }
    >
      <RegulatoryDetailContent />
    </Suspense>
  );
}
