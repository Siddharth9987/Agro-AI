"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { ArrowLeft, Layers } from "lucide-react";
import { Sidebar } from "@/components/layout/Sidebar";
import { TopBar } from "@/components/layout/TopBar";
import { clearAuthSession, getStoredToken, getStoredUser } from "@/lib/api";
import type { UserProfile } from "@/types/agroai";

interface ModuleFoundationViewProps {
  title: string;
  code: string;
  description: string;
  plannedCapabilities: string[];
}

export function ModuleFoundationView({
  title,
  code,
  description,
  plannedCapabilities,
}: ModuleFoundationViewProps) {
  const router = useRouter();
  const [user, setUser] = useState<UserProfile | null>(null);
  const [mobileOpen, setMobileOpen] = useState(false);

  useEffect(() => {
    const token = getStoredToken();
    if (!token) {
      router.replace("/login");
      return;
    }
    setUser(getStoredUser());
  }, [router]);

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
          title={title}
          subtitle={`${code} · Foundation Workspace`}
          isDemoData
          onOpenMobileMenu={() => setMobileOpen(true)}
        />

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-5xl w-full mx-auto">
          <Link
            href="/"
            className="inline-flex items-center gap-1.5 text-xs font-medium text-gray-500 hover:text-forest-900 mb-6"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Central Dashboard
          </Link>

          <div className="rounded-xl border border-surface-border bg-white p-6 sm:p-8 shadow-subtle">
            <div className="flex items-center gap-2 font-mono text-[11px] uppercase tracking-wider text-forest-700">
              <span className="h-2 w-2 rounded-full bg-lime-400" />
              {code} · Foundation Ready
            </div>
            <h2 className="mt-2 text-xl font-semibold tracking-tight text-forest-900">
              {title}
            </h2>
            <p className="mt-2 text-sm text-gray-600 max-w-2xl leading-relaxed">
              {description}
            </p>

            <div className="mt-6 rounded-lg border border-dashed border-surface-border bg-surface-base p-5">
              <div className="flex items-center gap-2 text-xs font-semibold text-forest-900">
                <Layers className="h-4 w-4 text-forest-700" />
                Scheduled AI Workflow Scope (Next Phase)
              </div>
              <ul className="mt-3 space-y-2 text-xs text-gray-600">
                {plannedCapabilities.map((cap) => (
                  <li key={cap} className="flex items-center gap-2">
                    <span className="h-1 w-1 rounded-full bg-forest-700" />
                    {cap}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </main>
      </div>
    </div>
  );
}
