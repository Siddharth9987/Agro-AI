"use client";

import React, { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import gsap from "gsap";
import { RefreshCw, Info } from "lucide-react";
import { Sidebar } from "@/components/layout/Sidebar";
import { TopBar } from "@/components/layout/TopBar";
import { KpiGrid } from "@/components/dashboard/KpiGrid";
import { ModuleGrid } from "@/components/dashboard/ModuleGrid";
import { AnalyticsSection } from "@/components/dashboard/AnalyticsSection";
import { RecentActivity } from "@/components/dashboard/RecentActivity";
import {
  clearAuthSession,
  fetchDashboardOverview,
  getStoredToken,
  getStoredUser,
} from "@/lib/api";
import type { DashboardOverviewResponse, UserProfile } from "@/types/agroai";

export default function DashboardPage() {
  const router = useRouter();
  const contentRef = useRef<HTMLDivElement>(null);

  const [user, setUser] = useState<UserProfile | null>(null);
  const [data, setData] = useState<DashboardOverviewResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [mobileOpen, setMobileOpen] = useState(false);

  const loadDashboard = async () => {
    setLoading(true);
    setError(null);
    try {
      const overview = await fetchDashboardOverview();
      setData(overview);
    } catch (err) {
      const message =
        err instanceof Error ? err.message : "Failed to load dashboard.";
      if (message.toLowerCase().includes("expired") || message.toLowerCase().includes("credentials")) {
        clearAuthSession();
        router.replace("/login");
        return;
      }
      setError(message);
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
    loadDashboard();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [router]);

  useEffect(() => {
    if (!data || !contentRef.current) return;
    const ctx = gsap.context(() => {
      gsap.from(".gsap-kpi-card", {
        y: 12,
        opacity: 0,
        duration: 0.45,
        stagger: 0.05,
        ease: "power2.out",
        clearProps: "transform",
      });
      gsap.from(".gsap-module-card", {
        y: 14,
        opacity: 0,
        duration: 0.5,
        stagger: 0.06,
        delay: 0.1,
        ease: "power2.out",
        clearProps: "transform",
      });
      gsap.from(".gsap-panel", {
        y: 14,
        opacity: 0,
        duration: 0.5,
        stagger: 0.08,
        delay: 0.2,
        ease: "power2.out",
        clearProps: "transform",
      });
    }, contentRef);

    return () => ctx.revert();
  }, [data]);

  const handleLogout = () => {
    clearAuthSession();
    router.replace("/login");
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
          title="Enterprise Overview"
          subtitle="Unified agrochemical operational intelligence"
          isDemoData={data?.is_demo_data ?? true}
          onOpenMobileMenu={() => setMobileOpen(true)}
        />

        <main
          ref={contentRef}
          className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto space-y-6"
        >
          {loading && (
            <div className="space-y-4">
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
                {Array.from({ length: 5 }).map((_, idx) => (
                  <div
                    key={idx}
                    className="h-28 animate-pulse rounded-xl border border-surface-border bg-white"
                  />
                ))}
              </div>
              <div className="h-64 animate-pulse rounded-xl border border-surface-border bg-white" />
            </div>
          )}

          {!loading && error && (
            <div className="rounded-xl border border-red-200 bg-white p-6 text-center space-y-3">
              <p className="text-sm font-medium text-red-700">{error}</p>
              <p className="text-xs text-gray-500">
                Ensure the FastAPI backend is running on{" "}
                <code className="font-mono">
                  {process.env.NEXT_PUBLIC_API_BASE_URL ||
                    "http://localhost:8000/api/v1"}
                </code>
              </p>
              <button
                type="button"
                onClick={loadDashboard}
                className="inline-flex items-center gap-2 rounded-lg bg-forest-900 px-4 py-2 text-xs font-medium text-white hover:bg-forest-800"
              >
                <RefreshCw className="h-3.5 w-3.5" />
                Retry Connection
              </button>
            </div>
          )}

          {!loading && data && (
            <>
              {data.is_demo_data && (
                <div className="flex items-center gap-2.5 rounded-lg border border-lime-400/40 bg-lime-50/70 px-4 py-2.5 text-xs text-forest-900">
                  <Info className="h-4 w-4 shrink-0 text-lime-500" />
                  <span>{data.data_notice}</span>
                </div>
              )}

              <KpiGrid kpis={data.kpis} />

              <ModuleGrid modules={data.modules} />

              <AnalyticsSection
                monthlyAnalytics={data.monthly_analytics}
                categoryBreakdown={data.category_breakdown}
              />

              <RecentActivity items={data.recent_activity} />
            </>
          )}
        </main>
      </div>
    </div>
  );
}
