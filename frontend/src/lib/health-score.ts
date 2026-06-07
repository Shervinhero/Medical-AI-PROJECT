import type { ReportRecord } from "@/types/medical";

/**
 * Derives a 0–100 health index from the latest report summary.
 * Used for dashboard telemetry (not a clinical score).
 */
export function computeHealthScore(reports: ReportRecord[]): number | null {
  if (!reports.length) return null;

  const latest = reports[0];
  const summary = latest.ai_result?.summary;
  if (!summary) return null;

  let score = 100;
  score -= summary.critical_count * 18;
  score -= summary.abnormal_count * 6;

  if (summary.overall_risk === "Critical") score = Math.min(score, 35);
  else if (summary.overall_risk === "High") score = Math.min(score, 55);
  else if (summary.overall_risk === "Moderate") score = Math.min(score, 72);

  return Math.max(0, Math.min(100, Math.round(score)));
}

export function aggregateRiskTotals(reports: ReportRecord[]) {
  return reports.reduce(
    (acc, r) => ({
      critical:
        acc.critical + (r.ai_result?.summary?.critical_count ?? 0),
      abnormal:
        acc.abnormal + (r.ai_result?.summary?.abnormal_count ?? 0),
    }),
    { critical: 0, abnormal: 0 },
  );
}
