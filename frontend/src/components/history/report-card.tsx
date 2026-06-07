"use client";

import Card from "@/components/ui/card";
import type { ReportRecord, Severity } from "@/types/medical";
import { formatDateTime, cn } from "@/lib/utils";
import SeverityBadge from "@/components/ai-results/severity-badge";
import { motion } from "framer-motion";

function worstSeverity(report: ReportRecord): Severity {
  const s = report.ai_result?.summary;
  if (!s) return "Normal";
  if (s.critical_count > 0) return "Critical";
  if (s.abnormal_count >= 6) return "High";
  if (s.abnormal_count >= 3) return "Moderate";
  if (s.abnormal_count > 0) return "Mild";
  return "Normal";
}

export default function ReportCard({
  report,
  onSelect,
  selected,
}: {
  report: ReportRecord;
  onSelect: (report: ReportRecord) => void;
  selected?: boolean;
}) {
  const worst = worstSeverity(report);

  return (
    <motion.button
      className="text-left w-full"
      onClick={() => onSelect(report)}
      type="button"
      whileHover={{ scale: 1.01 }}
      whileTap={{ scale: 0.99 }}
    >
      <Card
        className={cn(
          "p-5 transition-all duration-300",
          selected
            ? "ring-2 ring-cyan-400/50 bg-cyan-500/10 glow-cyan-ring"
            : "hover:bg-white/[0.08]",
          worst === "Critical" && !selected && "glow-critical",
        )}
      >
        <div className="flex items-start justify-between gap-4">
          <div className="min-w-0">
            <div className="text-sm font-semibold truncate">{report.filename}</div>
            <div className="text-xs text-slate-500 mt-1">
              {formatDateTime(report.created_at)}
            </div>
          </div>
          <SeverityBadge severity={worst} />
        </div>

        <div className="mt-4 grid grid-cols-2 gap-2 text-sm">
          <div className="rounded-xl bg-white/5 ring-1 ring-white/10 p-2.5">
            <div className="text-[10px] uppercase tracking-wide text-slate-500">
              Critical
            </div>
            <div className="mt-0.5 font-semibold text-red-200 tabular-nums">
              {report.ai_result?.summary?.critical_count ?? 0}
            </div>
          </div>
          <div className="rounded-xl bg-white/5 ring-1 ring-white/10 p-2.5">
            <div className="text-[10px] uppercase tracking-wide text-slate-500">
              Abnormal
            </div>
            <div className="mt-0.5 font-semibold text-amber-100 tabular-nums">
              {report.ai_result?.summary?.abnormal_count ?? 0}
            </div>
          </div>
        </div>
      </Card>
    </motion.button>
  );
}
