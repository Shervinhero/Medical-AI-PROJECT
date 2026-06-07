"use client";

import { cn } from "@/lib/utils";
import { motion, AnimatePresence } from "framer-motion";
import {
  Brain,
  FileSearch,
  ScanLine,
  Sparkles,
  Upload,
} from "lucide-react";
import { useEffect, useState } from "react";

const STAGES = [
  { id: "upload", label: "Securing document", icon: Upload },
  { id: "ocr", label: "Neural text extraction", icon: ScanLine },
  { id: "parse", label: "Marker detection", icon: FileSearch },
  { id: "reason", label: "Clinical reasoning", icon: Brain },
  { id: "insights", label: "Generating insights", icon: Sparkles },
] as const;

export default function AnalysisTheater({
  active,
  filename,
}: {
  active: boolean;
  filename?: string;
}) {
  const [stageIndex, setStageIndex] = useState(0);

  useEffect(() => {
    if (!active) {
      setStageIndex(0);
      return;
    }
    const interval = window.setInterval(() => {
      setStageIndex((i) => (i < STAGES.length - 1 ? i + 1 : i));
    }, 900);
    return () => window.clearInterval(interval);
  }, [active]);

  return (
    <AnimatePresence>
      {active ? (
        <motion.div
          initial={{ opacity: 0, scale: 0.98 }}
          animate={{ opacity: 1, scale: 1 }}
          exit={{ opacity: 0, scale: 0.98 }}
          className="holographic-card rounded-3xl p-8 relative overflow-hidden scan-line"
        >
          <div className="absolute inset-0 bg-gradient-to-br from-cyan-500/5 via-transparent to-violet-500/5" />

          <div className="relative">
            <div className="flex items-center gap-3 mb-6">
              <div className="p-3 rounded-2xl bg-cyan-500/20 ring-1 ring-cyan-500/30">
                <Brain className="h-6 w-6 text-cyan-300 ai-pulse" />
              </div>
              <div>
                <div className="text-xs uppercase tracking-widest text-cyan-300/80">
                  Autonomous analysis
                </div>
                <div className="text-lg font-semibold shimmer-text">
                  Clinical intelligence active
                </div>
              </div>
            </div>

            {filename ? (
              <p className="text-sm text-slate-400 mb-6 truncate">
                Processing: <span className="text-slate-200">{filename}</span>
              </p>
            ) : null}

            <div className="space-y-3">
              {STAGES.map((stage, i) => {
                const Icon = stage.icon;
                const done = i < stageIndex;
                const current = i === stageIndex;
                return (
                  <motion.div
                    key={stage.id}
                    initial={{ opacity: 0, x: -8 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: i * 0.05 }}
                    className={cn(
                      "flex items-center gap-4 p-4 rounded-2xl transition-all duration-500",
                      current &&
                        "bg-cyan-500/10 ring-1 ring-cyan-500/25 glow-cyan-ring",
                      done && !current && "bg-white/5 opacity-70",
                      !done && !current && "opacity-40",
                    )}
                  >
                    <div
                      className={cn(
                        "p-2 rounded-xl",
                        current ? "bg-cyan-500/25" : "bg-white/5",
                      )}
                    >
                      <Icon
                        className={cn(
                          "h-4 w-4",
                          current ? "text-cyan-200" : "text-slate-400",
                        )}
                      />
                    </div>
                    <div className="flex-1">
                      <div
                        className={cn(
                          "text-sm font-medium",
                          current ? "text-cyan-100" : "text-slate-300",
                        )}
                      >
                        {stage.label}
                      </div>
                      {current ? (
                        <div className="mt-2 h-1 rounded-full bg-white/10 overflow-hidden">
                          <motion.div
                            className="h-full bg-gradient-to-r from-cyan-400 to-violet-400"
                            initial={{ width: "0%" }}
                            animate={{ width: "100%" }}
                            transition={{
                              duration: 0.85,
                              repeat: Infinity,
                              ease: "linear",
                            }}
                          />
                        </div>
                      ) : null}
                    </div>
                    {done ? (
                      <span className="text-xs text-emerald-300">✓</span>
                    ) : current ? (
                      <span className="h-2 w-2 rounded-full bg-cyan-400 ai-pulse" />
                    ) : null}
                  </motion.div>
                );
              })}
            </div>
          </div>
        </motion.div>
      ) : null}
    </AnimatePresence>
  );
}
