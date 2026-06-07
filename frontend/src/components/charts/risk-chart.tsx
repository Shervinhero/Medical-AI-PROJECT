"use client";

import Card from "@/components/ui/card";
import { motion } from "framer-motion";

export default function RiskChart({
  critical,
  abnormal,
}: {
  critical: number;
  abnormal: number;
}) {
  const total = Math.max(1, critical + abnormal);
  const criticalPct = Math.round((critical / total) * 100);
  const abnormalPct = 100 - criticalPct;

  return (
    <Card className="p-6 holographic-card">
      <div className="text-xs uppercase tracking-widest text-slate-500">
        Risk telemetry
      </div>
      <p className="mt-1 text-sm text-slate-400">
        Aggregate signal distribution across all stored analyses
      </p>

      <div className="mt-6 flex items-center gap-4">
        <div className="h-4 flex-1 rounded-full bg-white/8 ring-1 ring-white/10 overflow-hidden flex">
          <motion.div
            className="bg-gradient-to-r from-red-500 to-red-400/80 h-full"
            initial={{ width: 0 }}
            animate={{ width: `${criticalPct}%` }}
            transition={{ duration: 0.8 }}
          />
          <motion.div
            className="bg-gradient-to-r from-amber-500/80 to-yellow-500/60 h-full"
            initial={{ width: 0 }}
            animate={{ width: `${abnormalPct}%` }}
            transition={{ duration: 0.8, delay: 0.1 }}
          />
        </div>
      </div>

      <div className="mt-6 grid grid-cols-2 gap-4">
        <div className="rounded-2xl bg-red-500/10 ring-1 ring-red-500/20 p-4">
          <div className="text-[10px] uppercase tracking-widest text-red-300/70">
            Critical load
          </div>
          <div className="mt-2 text-3xl font-bold text-red-100 tabular-nums">
            {critical}
          </div>
          <div className="text-xs text-red-300/60 mt-1">{criticalPct}% share</div>
        </div>
        <div className="rounded-2xl bg-amber-500/10 ring-1 ring-amber-500/20 p-4">
          <div className="text-[10px] uppercase tracking-widest text-amber-200/70">
            Abnormal load
          </div>
          <div className="mt-2 text-3xl font-bold text-amber-50 tabular-nums">
            {abnormal}
          </div>
          <div className="text-xs text-amber-200/60 mt-1">{abnormalPct}% share</div>
        </div>
      </div>
    </Card>
  );
}
