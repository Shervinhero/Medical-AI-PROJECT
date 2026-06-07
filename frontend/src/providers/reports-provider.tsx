"use client";

import { buildReportRecord, useReports } from "@/hooks/useReports";
import type { ReportRecord } from "@/types/medical";
import { createContext, useContext, type ReactNode } from "react";

type ReportsContextValue = {
  reports: ReportRecord[];
  loading: boolean;
  error: string | null;
  refresh: () => Promise<void>;
  upsertReport: (record: ReportRecord) => void;
  criticalCount: number;
};

const ReportsContext = createContext<ReportsContextValue | null>(null);

export function ReportsProvider({
  children,
  autoRefreshMs = 12_000,
}: {
  children: ReactNode;
  autoRefreshMs?: number;
}) {
  const value = useReports({ autoRefreshMs });
  return (
    <ReportsContext.Provider value={value}>{children}</ReportsContext.Provider>
  );
}

export function useReportsContext() {
  const ctx = useContext(ReportsContext);
  if (!ctx) {
    throw new Error("useReportsContext must be used within ReportsProvider");
  }
  return ctx;
}

export { buildReportRecord };
