"use client";

import React from "react";
import Link from "next/link";
import {
  ArrowUpRight,
  FileText,
  TrendingUp,
  Sprout,
  AlertTriangle,
} from "lucide-react";
import type { ModuleOverview } from "@/types/agroai";

interface ModuleGridProps {
  modules: ModuleOverview[];
}

const ICON_MAP: Record<string, React.ElementType> = {
  regulatory: FileText,
  forecasting: TrendingUp,
  "field-trials": Sprout,
  incidents: AlertTriangle,
};

export function ModuleGrid({ modules }: ModuleGridProps) {
  return (
    <section className="space-y-3">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-sm font-semibold tracking-tight text-forest-900">
            Intelligence Modules
          </h2>
          <p className="text-xs text-gray-500">
            Four independent agrochemical AI workspaces
          </p>
        </div>
        <span className="font-mono text-[11px] text-gray-400">
          Phase 1 · Foundation
        </span>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {modules.map((mod) => {
          const Icon = ICON_MAP[mod.id] || FileText;
          return (
            <Link
              key={mod.id}
              href={mod.route}
              className="gsap-module-card group flex flex-col justify-between rounded-xl border border-surface-border bg-white p-5 shadow-subtle transition-all duration-200 hover:border-forest-700/40 hover:shadow-card"
            >
              <div>
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-center gap-3">
                    <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-forest-50 text-forest-900 transition-colors group-hover:bg-forest-900 group-hover:text-lime-300">
                      <Icon className="h-4 w-4" />
                    </div>
                    <div>
                      <span className="inline-flex items-center gap-1.5 font-mono text-[10px] uppercase tracking-wider text-gray-400">
                        <span className="h-1.5 w-1.5 rounded-full bg-lime-400" />
                        {mod.status === "active"
                          ? "Active"
                          : "Foundation Ready"}
                      </span>
                      <h3 className="text-[15px] font-semibold tracking-tight text-forest-900">
                        {mod.title}
                      </h3>
                    </div>
                  </div>
                  <ArrowUpRight className="h-4 w-4 shrink-0 text-gray-300 transition-transform duration-200 group-hover:translate-x-0.5 group-hover:-translate-y-0.5 group-hover:text-forest-900" />
                </div>

                <p className="mt-3 text-[13px] leading-relaxed text-gray-600">
                  {mod.description}
                </p>
              </div>

              <div className="mt-5 flex items-center justify-between border-t border-surface-border pt-3.5">
                <div>
                  <span className="block text-[11px] text-gray-400">
                    {mod.primary_metric_label}
                  </span>
                  <span className="font-mono text-sm font-semibold text-forest-900 tabular-nums">
                    {mod.primary_metric_value}
                  </span>
                </div>
                <div className="text-right">
                  <span className="block text-[11px] text-gray-400">
                    {mod.secondary_metric_label}
                  </span>
                  <span className="font-mono text-sm font-semibold text-forest-700 tabular-nums">
                    {mod.secondary_metric_value}
                  </span>
                </div>
              </div>
            </Link>
          );
        })}
      </div>
    </section>
  );
}
