"use client";

import React from "react";
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from "recharts";
import type {
  CategoryBreakdownPoint,
  MonthlyAnalyticsPoint,
} from "@/types/agroai";

interface AnalyticsSectionProps {
  monthlyAnalytics: MonthlyAnalyticsPoint[];
  categoryBreakdown: CategoryBreakdownPoint[];
}

export function AnalyticsSection({
  monthlyAnalytics,
  categoryBreakdown,
}: AnalyticsSectionProps) {
  return (
    <section className="grid grid-cols-1 gap-4 lg:grid-cols-3">
      {/* Module Throughput Chart */}
      <div className="gsap-panel lg:col-span-2 rounded-xl border border-surface-border bg-white p-5 shadow-subtle">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 mb-5">
          <div>
            <h2 className="text-sm font-semibold tracking-tight text-forest-900">
              Module Activity Trajectory
            </h2>
            <p className="text-xs text-gray-500">
              6-month processing volume across regulatory &amp; forecasting pipelines
            </p>
          </div>
          <div className="flex items-center gap-4 text-[11px] font-mono text-gray-500">
            <span className="inline-flex items-center gap-1.5">
              <span className="h-2 w-2 rounded-full bg-forest-900" />
              Documents
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="h-2 w-2 rounded-full bg-lime-400" />
              Forecasts
            </span>
          </div>
        </div>

        <div className="h-64 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart
              data={monthlyAnalytics}
              margin={{ top: 6, right: 8, left: -20, bottom: 0 }}
            >
              <defs>
                <linearGradient id="forestFill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#0F2D1E" stopOpacity={0.14} />
                  <stop offset="95%" stopColor="#0F2D1E" stopOpacity={0.0} />
                </linearGradient>
                <linearGradient id="limeFill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#84CC16" stopOpacity={0.18} />
                  <stop offset="95%" stopColor="#84CC16" stopOpacity={0.0} />
                </linearGradient>
              </defs>
              <CartesianGrid
                strokeDasharray="3 3"
                vertical={false}
                stroke="#ECEFED"
              />
              <XAxis
                dataKey="month"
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
                  boxShadow: "0 4px 12px rgba(15, 45, 30, 0.08)",
                }}
              />
              <Area
                type="monotone"
                dataKey="documents"
                name="Documents"
                stroke="#0F2D1E"
                strokeWidth={2}
                fillOpacity={1}
                fill="url(#forestFill)"
              />
              <Area
                type="monotone"
                dataKey="forecasts"
                name="Forecasts"
                stroke="#65A30D"
                strokeWidth={2}
                fillOpacity={1}
                fill="url(#limeFill)"
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Product Portfolio Breakdown */}
      <div className="gsap-panel rounded-xl border border-surface-border bg-white p-5 shadow-subtle flex flex-col justify-between">
        <div>
          <h2 className="text-sm font-semibold tracking-tight text-forest-900">
            Active Portfolio Mix
          </h2>
          <p className="text-xs text-gray-500">
            Registered SKUs by agrochemical class
          </p>

          <div className="mt-5 space-y-4">
            {categoryBreakdown.map((item) => (
              <div key={item.category} className="space-y-1.5">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-medium text-gray-700">
                    {item.category}
                  </span>
                  <span className="font-mono text-gray-500 tabular-nums">
                    {item.records} ({item.share_pct}%)
                  </span>
                </div>
                <div className="h-2 w-full overflow-hidden rounded-full bg-surface-subtle">
                  <div
                    className="h-full rounded-full bg-forest-900 transition-all duration-500"
                    style={{ width: `${item.share_pct}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="mt-6 rounded-lg border border-surface-border bg-surface-base p-3">
          <p className="font-mono text-[11px] text-gray-500">
            Total tracked formulations across NA, EU &amp; LATAM registries.
          </p>
        </div>
      </div>
    </section>
  );
}
