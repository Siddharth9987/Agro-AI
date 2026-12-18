"use client";

import React from "react";
import {
  FileCheck2,
  Package,
  LineChart,
  Sprout,
  AlertCircle,
} from "lucide-react";
import type { KpiSummary } from "@/types/agroai";

interface KpiGridProps {
  kpis: KpiSummary;
}

export function KpiGrid({ kpis }: KpiGridProps) {
  const items = [
    {
      label: "Documents Processed",
      value: kpis.documents_processed.toLocaleString(),
      meta: "Regulatory & SDS",
      icon: FileCheck2,
      accent: "text-forest-700 bg-forest-50",
    },
    {
      label: "Active Product Records",
      value: kpis.active_products.toLocaleString(),
      meta: "Registered SKUs",
      icon: Package,
      accent: "text-forest-700 bg-forest-50",
    },
    {
      label: "Forecasts Generated",
      value: kpis.forecasts_generated.toLocaleString(),
      meta: "Regional & Seasonal",
      icon: LineChart,
      accent: "text-lime-500 bg-lime-50",
    },
    {
      label: "Field Trials Analyzed",
      value: kpis.field_trials_analyzed.toLocaleString(),
      meta: "Multi-site cohorts",
      icon: Sprout,
      accent: "text-forest-700 bg-forest-50",
    },
    {
      label: "Open Incident Cases",
      value: kpis.open_incident_cases.toLocaleString(),
      meta: "Stewardship queue",
      icon: AlertCircle,
      accent: "text-amber-700 bg-amber-50",
    },
  ];

  return (
    <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
      {items.map((item) => {
        const Icon = item.icon;
        return (
          <div
            key={item.label}
            className="gsap-kpi-card rounded-xl border border-surface-border bg-white p-4 shadow-subtle transition-colors hover:border-forest-600/30"
          >
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-gray-500">
                {item.label}
              </span>
              <span
                className={`flex h-7 w-7 items-center justify-center rounded-lg ${item.accent}`}
              >
                <Icon className="h-3.5 w-3.5" />
              </span>
            </div>
            <div className="mt-3 flex items-baseline justify-between">
              <span className="font-mono text-2xl font-semibold tracking-tight text-forest-900 tabular-nums">
                {item.value}
              </span>
            </div>
            <p className="mt-1 font-mono text-[11px] text-gray-400">
              {item.meta}
            </p>
          </div>
        );
      })}
    </section>
  );
}
