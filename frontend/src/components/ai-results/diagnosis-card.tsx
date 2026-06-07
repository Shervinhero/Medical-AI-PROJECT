"use client";

import Card from "@/components/ui/card";
import SeverityBadge from "@/components/ai-results/severity-badge";
import { SEVERITY_COLORS } from "@/lib/constants";
import { cn } from "@/lib/utils";
import type { Finding } from "@/types/medical";
import { motion } from "framer-motion";

function parseRangeHint(ref?: string | null): { low?: number; high?: number } {
  if (!ref) return {};
  const nums = ref.match(/[\d.]+/g)?.map(Number) ?? [];
  if (ref.includes("<") && nums[0]) return { high: nums[0] };
  if (ref.includes(">") && nums[0]) return { low: nums[0] };
  if (nums.length >= 2) return { low: nums[0], high: nums[1] };
  if (nums.length === 1) return { high: nums[0] };
  return {};
}

function valueBarPercent(
  value: number | null,
  ref?: string | null,
): number | null {
  if (value === null || !ref) return null;
  const { low, high } = parseRangeHint(ref);
  if (low !== undefined && high !== undefined) {
    const span = high - low || 1;
    return Math.max(5, Math.min(95, ((value - low) / span) * 100));
  }
  if (high !== undefined) return Math.min(95, (value / (high * 1.5)) * 100);
  return 50;
}

export default function DiagnosisCard({
  finding,
  index = 0,
}: {
  finding: Finding;
  index?: number;
}) {
  const sev = SEVERITY_COLORS[finding.severity];
  const barPct = valueBarPercent(finding.value, finding.reference_range);

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.04, duration: 0.35 }}
    >
      <Card
        className={cn(
          "p-5 relative overflow-hidden",
          finding.severity === "Critical" && "glow-critical",
        )}
      >
        <div
          className={cn(
            "absolute left-0 top-0 bottom-0 w-1 rounded-l-3xl",
            sev.bg.replace("/15", "/60"),
          )}
        />

        <div className="flex items-start justify-between gap-4 pl-2">
          <div>
            <div className="text-xs uppercase tracking-widest text-slate-500">
              {finding.marker}
            </div>
            <div className="text-2xl font-semibold mt-1 tabular-nums">
              {finding.value ?? "—"}
              {finding.unit ? (
                <span className="text-sm text-slate-400 ml-2 font-normal">
                  {finding.unit}
                </span>
              ) : null}
            </div>
          </div>
          <SeverityBadge severity={finding.severity} />
        </div>

        {barPct !== null && finding.value !== null ? (
          <div className="mt-4 pl-2">
            <div className="h-1.5 rounded-full bg-white/8 overflow-hidden">
              <div
                className={cn(
                  "h-full rounded-full transition-all",
                  finding.severity === "Critical"
                    ? "bg-red-400/80"
                    : finding.severity === "High"
                      ? "bg-orange-400/70"
                      : "bg-cyan-400/60",
                )}
                style={{ width: `${barPct}%` }}
              />
            </div>
            {finding.reference_range ? (
              <div className="mt-1 text-[10px] text-slate-500">
                Ref: {finding.reference_range}
              </div>
            ) : null}
          </div>
        ) : null}

        <div className="mt-3 pl-2 flex flex-wrap items-center gap-2 text-sm text-slate-400">
          <span>
            Status: <span className="text-slate-200">{finding.status}</span>
          </span>
          {finding.category ? (
            <span className="px-2 py-0.5 rounded-full text-[10px] bg-white/5 ring-1 ring-white/10 text-slate-400">
              {finding.category}
            </span>
          ) : null}
          {typeof finding.confidence === "number" ? (
            <span className="px-2 py-0.5 rounded-full text-[10px] bg-cyan-500/10 text-cyan-200 ring-1 ring-cyan-500/15">
              {Math.round(finding.confidence * 100)}% match
            </span>
          ) : null}
        </div>

        {finding.possible_condition ? (
          <div className="mt-4 ml-2 text-sm text-slate-200 bg-violet-500/10 ring-1 ring-violet-500/15 rounded-2xl p-3">
            <div className="text-[10px] uppercase tracking-widest text-violet-300/80">
              Clinical signal
            </div>
            <div className="mt-1">{finding.possible_condition}</div>
          </div>
        ) : null}

        {finding.recommendation ? (
          <div className="mt-3 ml-2 text-sm text-slate-200 bg-cyan-500/8 ring-1 ring-cyan-500/12 rounded-2xl p-3">
            <div className="text-[10px] uppercase tracking-widest text-cyan-300/70">
              AI recommendation
            </div>
            <div className="mt-1 leading-relaxed">{finding.recommendation}</div>
          </div>
        ) : null}
      </Card>
    </motion.div>
  );
}
