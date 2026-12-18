"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutGrid,
  FileText,
  TrendingUp,
  Sprout,
  AlertTriangle,
  LogOut,
  X,
  ShieldCheck,
} from "lucide-react";
import { cn } from "@/lib/cn";
import type { UserProfile } from "@/types/agroai";

interface SidebarProps {
  user: UserProfile | null;
  onLogout: () => void;
  mobileOpen: boolean;
  onCloseMobile: () => void;
}

const NAV_MAIN = [
  { label: "Overview", href: "/", icon: LayoutGrid },
];

const NAV_MODULES = [
  {
    label: "Regulatory Docs",
    href: "/modules/regulatory",
    icon: FileText,
    tag: "M1",
  },
  {
    label: "Demand Forecasting",
    href: "/modules/forecasting",
    icon: TrendingUp,
    tag: "M2",
  },
  {
    label: "Field Trials",
    href: "/modules/field-trials",
    icon: Sprout,
    tag: "M3",
  },
  {
    label: "Incident Triage",
    href: "/modules/incidents",
    icon: AlertTriangle,
    tag: "M4",
  },
];

export function Sidebar({
  user,
  onLogout,
  mobileOpen,
  onCloseMobile,
}: SidebarProps) {
  const pathname = usePathname();

  const content = (
    <div className="flex h-full flex-col bg-white border-r border-surface-border">
      {/* Brand Header */}
      <div className="flex items-center justify-between px-5 h-16 border-b border-surface-border">
        <Link href="/" className="flex items-center gap-2.5 group" onClick={onCloseMobile}>
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-forest-900 text-lime-300 transition-transform duration-200 group-hover:scale-105">
            <svg
              width="18"
              height="18"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <path d="M11 20A7 7 0 0 1 9.8 6.1C15.5 5 17 4.48 19 2c1 2 2 4.18 2 8 0 5.5-4.78 10-10 10Z" />
              <path d="M2 21c0-3 1.85-5.36 5.08-6C9.5 14.52 12 13 13 12" />
            </svg>
          </div>
          <div className="flex flex-col">
            <span className="text-[15px] font-semibold tracking-tight text-forest-900 leading-none">
              AgroAI
            </span>
            <span className="font-mono text-[10px] uppercase tracking-widest text-gray-400 mt-1">
              Intelligence
            </span>
          </div>
        </Link>

        <button
          type="button"
          onClick={onCloseMobile}
          className="lg:hidden rounded-md p-1.5 text-gray-400 hover:bg-surface-subtle hover:text-gray-700"
          aria-label="Close navigation"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      {/* Navigation */}
      <nav className="flex-1 overflow-y-auto px-3 py-5 space-y-6">
        <div>
          <p className="px-3 mb-2 font-mono text-[10px] font-medium uppercase tracking-widest text-gray-400">
            Command
          </p>
          <ul className="space-y-1">
            {NAV_MAIN.map((item) => {
              const Icon = item.icon;
              const active = pathname === item.href;
              return (
                <li key={item.href}>
                  <Link
                    href={item.href}
                    onClick={onCloseMobile}
                    className={cn(
                      "flex items-center gap-3 rounded-lg px-3 py-2 text-[13.5px] font-medium transition-colors",
                      active
                        ? "bg-forest-900 text-white"
                        : "text-gray-600 hover:bg-surface-subtle hover:text-forest-900"
                    )}
                  >
                    <Icon
                      className={cn(
                        "h-4 w-4 shrink-0",
                        active ? "text-lime-300" : "text-gray-400"
                      )}
                    />
                    <span>{item.label}</span>
                  </Link>
                </li>
              );
            })}
          </ul>
        </div>

        <div>
          <p className="px-3 mb-2 font-mono text-[10px] font-medium uppercase tracking-widest text-gray-400">
            AI Modules
          </p>
          <ul className="space-y-1">
            {NAV_MODULES.map((item) => {
              const Icon = item.icon;
              const active = pathname === item.href;
              return (
                <li key={item.href}>
                  <Link
                    href={item.href}
                    onClick={onCloseMobile}
                    className={cn(
                      "flex items-center justify-between rounded-lg px-3 py-2 text-[13.5px] font-medium transition-colors",
                      active
                        ? "bg-forest-900 text-white"
                        : "text-gray-600 hover:bg-surface-subtle hover:text-forest-900"
                    )}
                  >
                    <span className="flex items-center gap-3 min-w-0">
                      <Icon
                        className={cn(
                          "h-4 w-4 shrink-0",
                          active ? "text-lime-300" : "text-gray-400"
                        )}
                      />
                      <span className="truncate">{item.label}</span>
                    </span>
                    <span
                      className={cn(
                        "font-mono text-[10px] px-1.5 py-0.5 rounded",
                        active
                          ? "bg-forest-800 text-lime-300"
                          : "bg-surface-subtle text-gray-500"
                      )}
                    >
                      {item.tag}
                    </span>
                  </Link>
                </li>
              );
            })}
          </ul>
        </div>
      </nav>

      {/* User & Sign Out */}
      <div className="border-t border-surface-border p-3 space-y-2">
        {user && (
          <div className="flex items-center gap-2.5 rounded-lg bg-surface-base px-3 py-2.5">
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-forest-100 text-forest-900 font-semibold text-xs">
              {user.full_name
                .split(" ")
                .map((n) => n[0])
                .join("")
                .slice(0, 2)
                .toUpperCase()}
            </div>
            <div className="min-w-0 flex-1">
              <p className="truncate text-xs font-semibold text-gray-900">
                {user.full_name}
              </p>
              <div className="flex items-center gap-1.5 mt-0.5">
                <ShieldCheck className="h-3 w-3 text-lime-500 shrink-0" />
                <span className="font-mono text-[10px] uppercase tracking-wider text-gray-500">
                  {user.role}
                </span>
              </div>
            </div>
          </div>
        )}

        <button
          type="button"
          onClick={onLogout}
          className="flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-[13px] font-medium text-gray-600 hover:bg-red-50 hover:text-red-700 transition-colors"
        >
          <LogOut className="h-4 w-4" />
          <span>Sign out</span>
        </button>
      </div>
    </div>
  );

  return (
    <>
      {/* Desktop Fixed Rail */}
      <aside className="hidden lg:fixed lg:inset-y-0 lg:left-0 lg:z-30 lg:block lg:w-64">
        {content}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden">
          <div
            className="fixed inset-0 bg-forest-950/30 backdrop-blur-[1px]"
            onClick={onCloseMobile}
          />
          <aside className="fixed inset-y-0 left-0 w-64 z-50 shadow-elevated">
            {content}
          </aside>
        </div>
      )}
    </>
  );
}
