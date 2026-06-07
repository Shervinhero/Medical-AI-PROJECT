import { useCallback, useEffect, useMemo, useState } from "react";
import { fetchReports } from "@/lib/api";
import type { AIResult, ReportRecord } from "@/types/medical";

type State = {
  reports: ReportRecord[];
  loading: boolean;
  error: string | null;
};

export function useReports(options?: { autoRefreshMs?: number }) {
  const autoRefreshMs = options?.autoRefreshMs ?? 0;

  const [state, setState] = useState<State>({
    reports: [],
    loading: true,
    error: null,
  });

  const refresh = useCallback(async () => {
    setState((s) => ({
      ...s,
      loading: s.reports.length === 0,
      error: null,
    }));
    try {
      const reports = await fetchReports();
      setState({ reports, loading: false, error: null });
    } catch (e) {
      const msg = e instanceof Error ? e.message : "Unknown error";
      setState((s) => ({ ...s, loading: false, error: msg }));
    }
  }, []);

  const upsertReport = useCallback((record: ReportRecord) => {
    setState((s) => {
      const rest = s.reports.filter((r) => r.id !== record.id);
      return { ...s, reports: [record, ...rest], loading: false, error: null };
    });
  }, []);

  useEffect(() => {
    const t = window.setTimeout(() => void refresh(), 0);
    return () => window.clearTimeout(t);
  }, [refresh]);

  useEffect(() => {
    if (!autoRefreshMs) return;
    const t = window.setInterval(() => void refresh(), autoRefreshMs);
    return () => window.clearInterval(t);
  }, [autoRefreshMs, refresh]);

  const criticalCount = useMemo(
    () =>
      state.reports.reduce(
        (acc, r) => acc + (r.ai_result?.summary?.critical_count ?? 0),
        0,
      ),
    [state.reports],
  );

  return { ...state, refresh, upsertReport, criticalCount };
}

export function buildReportRecord(
  id: string,
  createdAt: string,
  filename: string,
  aiResult: AIResult,
): ReportRecord {
  return { id, created_at: createdAt, filename, ai_result: aiResult };
}
