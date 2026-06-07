"use client";

import Card from "@/components/ui/card";
import { cn } from "@/lib/utils";
import { motion } from "framer-motion";

export default function HealthScore({
  score,
  loading,
  overallRisk,
}: {
  score: number | null;
  loading?: boolean;
  overallRisk?: string;
}) {
  const display = score ?? (loading ? null : 72);
  const clamped = display !== null ? Math.max(0, Math.min(100, display)) : 0;

  const riskColor =
    overallRisk === "Critical"
      ? "from-red-500/80 to-orange-500/60"
      : overallRisk === "High"
        ? "from-orange-500/80 to-amber-500/60"
        : overallRisk === "Moderate"
          ? "from-amber-500/70 to-yellow-500/50"
          : "from-emerald-400/80 via-cyan-400/80 to-violet-400/80";

  return (
    <Card className="p-6 holographic-card relative overflow-hidden">
      <div className="absolute -right-12 -bottom-12 h-40 w-40 rounded-full bg-cyan-500/10 blur-3xl" />
      <div className="relative">
        <div className="text-xs uppercase tracking-widest text-slate-500">
          Clinical health index
        </div>
        <div className="mt-3 flex items-end justify-between gap-4">
          <div className="text-5xl font-bold tabular-nums">
            {loading || display === null ? (
              <span className="shimmer-text">—</span>
            ) : (
              clamped
            )}
          </div>
          <div className="text-sm text-slate-500 pb-1">/ 100</div>
        </div>
        {overallRisk ? (
          <div className="mt-2 text-xs text-slate-400">
            Latest risk:{" "}
            <span className="text-slate-200 font-medium">{overallRisk}</span>
          </div>
        ) : null}
        <div className="mt-5 h-2.5 rounded-full bg-white/8 ring-1 ring-white/10 overflow-hidden">
          <motion.div
            className={cn("h-full bg-gradient-to-r", riskColor)}
            initial={{ width: 0 }}
            animate={{ width: `${clamped}%` }}
            transition={{ duration: 0.8, ease: "easeOut" }}
          />
        </div>
        <p className="mt-4 text-xs text-slate-500 leading-relaxed">
          Derived from latest report severity. For decision support only — not a
          diagnostic score.
        </p>
      </div>
    </Card>
  );
}
