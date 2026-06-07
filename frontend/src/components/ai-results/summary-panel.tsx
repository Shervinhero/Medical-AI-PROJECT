"use client";

import Card from "@/components/ui/card";
import type { ReportSummary } from "@/types/medical";
import { cn } from "@/lib/utils";
import { motion } from "framer-motion";
import {
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  TriangleAlert,
} from "lucide-react";

export default function SummaryPanel({
  summary,
}: {
  summary: ReportSummary;
}) {
  const icon =
    summary.critical_count > 0 ? (
      <ShieldAlert className="h-6 w-6 text-red-300" />
    ) : summary.abnormal_count > 0 ? (
      <TriangleAlert className="h-6 w-6 text-amber-200" />
    ) : (
      <ShieldCheck className="h-6 w-6 text-emerald-300" />
    );

  const riskGlow =
    summary.overall_risk === "Critical"
      ? "glow-critical"
      : summary.overall_risk === "High"
        ? "ring-orange-500/25"
        : "glow-cyan-ring";

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.98 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ duration: 0.4 }}
    >
      <Card className={cn("p-6 holographic-card relative overflow-hidden", riskGlow)}>
        <div className="absolute inset-0 bg-gradient-to-br from-cyan-500/5 via-transparent to-violet-500/8 pointer-events-none" />

        <div className="relative flex items-start justify-between gap-4">
          <div>
            <div className="text-xs uppercase tracking-widest text-slate-500">
              Autonomous summary
            </div>
            <div
              className={cn(
                "mt-2 text-3xl font-bold",
                summary.overall_risk === "Critical" && "text-red-200",
                summary.overall_risk === "High" && "text-orange-200",
                summary.overall_risk === "Moderate" && "text-amber-100",
                summary.overall_risk === "Normal" && "text-emerald-200",
              )}
            >
              {summary.overall_risk}
            </div>
            <p className="mt-2 text-sm text-slate-400 max-w-md">
              Clinical decision support only. Correlate with symptoms, history,
              and clinician judgment.
            </p>
          </div>
          <div className="p-4 rounded-2xl bg-white/5 ring-1 ring-white/10">
            {icon}
          </div>
        </div>

        <div className="relative mt-6 grid grid-cols-2 gap-4">
          <div className="rounded-2xl bg-red-500/10 ring-1 ring-red-500/20 p-4">
            <div className="text-[10px] uppercase tracking-widest text-red-300/80">
              Critical
            </div>
            <div className="mt-2 text-3xl font-bold text-red-100 tabular-nums">
              {summary.critical_count}
            </div>
          </div>
          <div className="rounded-2xl bg-amber-500/10 ring-1 ring-amber-500/20 p-4">
            <div className="text-[10px] uppercase tracking-widest text-amber-200/80">
              Abnormal
            </div>
            <div className="mt-2 text-3xl font-bold text-amber-50 tabular-nums">
              {summary.abnormal_count}
            </div>
          </div>
        </div>

        {summary.top_concerns?.length ? (
          <div className="relative mt-6 rounded-2xl bg-white/5 ring-1 ring-white/10 p-4">
            <div className="flex items-center gap-2 text-[10px] uppercase tracking-widest text-slate-500">
              <Sparkles className="h-3.5 w-3.5 text-cyan-300" />
              Top clinical concerns
            </div>
            <div className="mt-3 flex flex-wrap gap-2">
              {summary.top_concerns.map((c) => (
                <span
                  key={c}
                  className="px-3 py-1.5 rounded-full text-xs bg-gradient-to-r from-cyan-500/15 to-violet-500/15 text-cyan-50 ring-1 ring-cyan-500/20"
                >
                  {c}
                </span>
              ))}
            </div>
          </div>
        ) : null}
      </Card>
    </motion.div>
  );
}
