import type { AIResult, ReportSummary, UploadResponse } from "@/types/medical";

const DEFAULT_SUMMARY: ReportSummary = {
  overall_risk: "Normal",
  critical_count: 0,
  abnormal_count: 0,
};

export function toAIResult(
  raw: UploadResponse | Record<string, unknown>,
): AIResult {
  const summary =
    raw.summary && typeof raw.summary === "object"
      ? (raw.summary as ReportSummary)
      : DEFAULT_SUMMARY;

  return {
    filename: String(raw.filename ?? "report.pdf"),
    summary,
    findings: Array.isArray(raw.findings) ? raw.findings : [],
    organ_systems:
      raw.organ_systems && typeof raw.organ_systems === "object"
        ? (raw.organ_systems as AIResult["organ_systems"])
        : undefined,
    categories:
      raw.categories && typeof raw.categories === "object"
        ? (raw.categories as AIResult["categories"])
        : undefined,
  };
}
