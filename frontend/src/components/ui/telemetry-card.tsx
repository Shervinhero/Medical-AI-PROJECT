"use client";

import Card from "@/components/ui/card";
import { cn } from "@/lib/utils";
import { motion } from "framer-motion";
import type { LucideIcon } from "lucide-react";

export default function TelemetryCard({
  label,
  value,
  sub,
  icon: Icon,
  accent = "cyan",
  delay = 0,
}: {
  label: string;
  value: string | number;
  sub?: string;
  icon: LucideIcon;
  accent?: "cyan" | "violet" | "emerald" | "red" | "amber";
  delay?: number;
}) {
  const accents = {
    cyan: "from-cyan-500/20 to-cyan-500/5 text-cyan-200 ring-cyan-500/20",
    violet: "from-violet-500/20 to-violet-500/5 text-violet-200 ring-violet-500/20",
    emerald: "from-emerald-500/20 to-emerald-500/5 text-emerald-200 ring-emerald-500/20",
    red: "from-red-500/20 to-red-500/5 text-red-200 ring-red-500/20",
    amber: "from-amber-500/20 to-amber-500/5 text-amber-200 ring-amber-500/20",
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4, delay }}
    >
      <Card className="p-5 relative overflow-hidden group hover:bg-white/[0.08] transition-colors">
        <div
          className={cn(
            "absolute -right-8 -top-8 h-24 w-24 rounded-full bg-gradient-to-br opacity-40 blur-2xl",
            accents[accent].split(" ")[0],
            accents[accent].split(" ")[1],
          )}
        />
        <div className="relative flex items-start justify-between gap-3">
          <div>
            <div className="text-xs uppercase tracking-widest text-slate-500">
              {label}
            </div>
            <div className="mt-2 text-3xl lg:text-4xl font-semibold tabular-nums">
              {value}
            </div>
            {sub ? (
              <div className="mt-1 text-xs text-slate-400">{sub}</div>
            ) : null}
          </div>
          <div
            className={cn(
              "p-3 rounded-2xl bg-gradient-to-br ring-1",
              accents[accent],
            )}
          >
            <Icon className="h-5 w-5" />
          </div>
        </div>
      </Card>
    </motion.div>
  );
}
