"use client";

import React, { useState } from "react";
import type { ActivityItem } from "@/types/agroai";
import { cn } from "@/lib/cn";

interface RecentActivityProps {
  items: ActivityItem[];
}

const FILTERS = ["All", "Regulatory", "Forecasting", "Field Trials", "Incidents"];

export function RecentActivity({ items }: RecentActivityProps) {
  const [filter, setFilter] = useState("All");

  const filtered =
    filter === "All"
      ? items
      : items.filter((item) => item.module === filter);

  return (
    <section className="gsap-panel rounded-xl border border-surface-border bg-white p-5 shadow-subtle">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 pb-4 border-b border-surface-border">
        <div>
          <h2 className="text-sm font-semibold tracking-tight text-forest-900">
            Recent Operational Activity
          </h2>
          <p className="text-xs text-gray-500">
            Latest events across intelligence modules
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          {FILTERS.map((f) => (
            <button
              key={f}
              type="button"
              onClick={() => setFilter(f)}
              className={cn(
                "rounded-md px-2.5 py-1 text-xs font-medium transition-colors",
                filter === f
                  ? "bg-forest-900 text-white"
                  : "bg-surface-base text-gray-600 hover:bg-surface-subtle"
              )}
            >
              {f}
            </button>
          ))}
        </div>
      </div>

      {filtered.length === 0 ? (
        <div className="py-10 text-center text-xs text-gray-500">
          No activity recorded for {filter} in this window.
        </div>
      ) : (
        <div className="divide-y divide-surface-border">
          {filtered.map((item) => (
            <div
              key={item.id}
              className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 py-3.5"
            >
              <div className="flex items-start sm:items-center gap-3 min-w-0">
                <span
                  className={cn(
                    "mt-1 sm:mt-0 h-2 w-2 shrink-0 rounded-full",
                    item.severity === "success" && "bg-lime-500",
                    item.severity === "warning" && "bg-amber-500",
                    item.severity === "info" && "bg-forest-700"
                  )}
                />
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-[11px] font-medium uppercase tracking-wider text-forest-700">
                      {item.module}
                    </span>
                    <span className="text-xs text-gray-400">·</span>
                    <span className="text-xs font-medium text-gray-900">
                      {item.action}
                    </span>
                  </div>
                  <p className="truncate text-[13px] text-gray-600 mt-0.5">
                    {item.target}
                  </p>
                </div>
              </div>

              <div className="flex items-center gap-3 pl-5 sm:pl-0 shrink-0">
                <span className="text-xs text-gray-500">{item.actor}</span>
                <span className="font-mono text-[11px] text-gray-400">
                  {item.timestamp}
                </span>
              </div>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
