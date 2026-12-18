"use client";

import React from "react";
import { Menu, Database, Moon, Sun } from "lucide-react";
import { useTheme } from "@/components/layout/ThemeProvider";

interface TopBarProps {
  title: string;
  subtitle?: string;
  isDemoData?: boolean;
  onOpenMobileMenu: () => void;
}

export function TopBar({
  title,
  subtitle,
  isDemoData = true,
  onOpenMobileMenu,
}: TopBarProps) {
  const { theme, toggleTheme } = useTheme();

  return (
    <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b border-surface-border bg-white/90 backdrop-blur-sm px-4 sm:px-6 lg:px-8">
      <div className="flex items-center gap-3 min-w-0">
        <button
          type="button"
          onClick={onOpenMobileMenu}
          className="lg:hidden rounded-lg border border-surface-border p-2 text-gray-600 hover:bg-surface-subtle"
          aria-label="Open menu"
        >
          <Menu className="h-4 w-4" />
        </button>
        <div className="min-w-0">
          <h1 className="truncate text-base sm:text-lg font-semibold tracking-tight text-forest-900">
            {title}
          </h1>
          {subtitle && (
            <p className="hidden sm:block truncate text-xs text-gray-500">
              {subtitle}
            </p>
          )}
        </div>
      </div>

      <div className="flex items-center gap-2.5">
        <div className="inline-flex items-center gap-1.5 rounded-full border border-surface-border bg-surface-base px-3 py-1">
          <span
            className={`h-1.5 w-1.5 rounded-full ${
              isDemoData ? "bg-lime-500" : "bg-emerald-600"
            }`}
          />
          <Database className="h-3 w-3 text-gray-400" />
          <span className="font-mono text-[11px] font-medium text-gray-600">
            {isDemoData ? "Demo Telemetry" : "Live PostgreSQL"}
          </span>
        </div>

        <button
          type="button"
          onClick={toggleTheme}
          aria-label="Toggle dark mode"
          title={theme === "dark" ? "Switch to light mode" : "Switch to dark mode"}
          className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-surface-border bg-surface-base text-gray-600 hover:bg-surface-subtle hover:text-forest-900 transition-colors"
        >
          {theme === "dark" ? (
            <Sun className="h-4 w-4 text-lime-400" />
          ) : (
            <Moon className="h-4 w-4" />
          )}
        </button>
      </div>
    </header>
  );
}
