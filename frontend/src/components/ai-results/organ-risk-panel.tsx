"use client";

import Card from "@/components/ui/card";
import type { OrganSystemPanel } from "@/types/medical";
import { cn } from "@/lib/utils";
import { motion } from "framer-motion";

const ORGAN_LABELS: Record<string, string> = {
  Metabolic: "Metabolic",
  Cardiovascular: "Cardiovascular",
  Renal: "Renal",
  Hepatic: "Hepatic",
  Hematologic: "Hematologic",
  Thyroid: "Thyroid",
  Endocrine: "Endocrine",
  Nutritional: "Nutritional",
  Electrolyte: "Electrolyte",
};

export default function OrganRiskPanel({
  systems,
}: {
  systems: Record<string, OrganSystemPanel>;
}) {
  const entries = Object.entries(systems).filter(([, v]) => v.markers_analyzed > 0);
  if (!entries.length) return null;

  return (
    <Card className="p-6 holographic-card">
      <div className="text-xs uppercase tracking-widest text-slate-500 mb-4">
        Organ-system intelligence
      </div>
      <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
        {entries.map(([key, panel], i) => (
          <motion.div
            key={key}
            initial={{ opacity: 0, scale: 0.96 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ delay: i * 0.05 }}
            className={cn(
              "rounded-2xl p-4 ring-1",
              panel.status === "critical" && "bg-red-500/10 ring-red-500/25 glow-critical",
              panel.status === "high" && "bg-orange-500/10 ring-orange-500/20",
              panel.status === "moderate" && "bg-amber-500/10 ring-amber-500/15",
              panel.status === "normal" && "bg-emerald-500/8 ring-emerald-500/15",
              panel.status === "no_data" && "bg-white/5 ring-white/10 opacity-50",
            )}
          >
            <div className="text-sm font-medium text-slate-100">
              {ORGAN_LABELS[key] ?? key}
            </div>
            <div className="mt-2 flex items-end justify-between">
              <span className="text-2xl font-bold tabular-nums text-slate-100">
                {panel.risk_score}
              </span>
              <span className="text-[10px] uppercase text-slate-500">risk index</span>
            </div>
            <div className="mt-2 h-1 rounded-full bg-white/10 overflow-hidden">
              <div
                className={cn(
                  "h-full rounded-full",
                  panel.status === "critical" ? "bg-red-400" : panel.status === "high" ? "bg-orange-400" : panel.status === "moderate" ? "bg-amber-400" : "bg-emerald-400",
                )}
                style={{ width: `${panel.risk_score}%` }}
              />
            </div>
            <div className="mt-2 text-[10px] text-slate-500">
              {panel.markers_analyzed} markers · {panel.abnormal_count} abnormal
            </div>
          </motion.div>
        ))}
      </div>
    </Card>
  );
}
