"use client";

import { cn } from "@/lib/utils";

export default function ConfidenceMeter({
  value,
  label = "Extraction confidence",
  size = "md",
}: {
  value: number;
  label?: string;
  size?: "sm" | "md";
}) {
  const pct = Math.round(Math.max(0, Math.min(1, value)) * 100);
  const color =
    pct >= 85 ? "from-emerald-400 to-cyan-400" : pct >= 65 ? "from-cyan-400 to-violet-400" : "from-amber-400 to-orange-400";

  return (
    <div className={cn(size === "sm" ? "text-xs" : "text-sm")}>
      <div className="flex justify-between text-slate-400 mb-1">
        <span>{label}</span>
        <span className="tabular-nums text-slate-200">{pct}%</span>
      </div>
      <div className="h-1.5 rounded-full bg-white/8 ring-1 ring-white/10 overflow-hidden">
        <div
          className={cn("h-full rounded-full bg-gradient-to-r transition-all duration-700", color)}
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
}
