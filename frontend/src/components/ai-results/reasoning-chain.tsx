"use client";

import Card from "@/components/ui/card";
import { motion } from "framer-motion";
import { Brain } from "lucide-react";

export default function ReasoningChain({ steps }: { steps: string[] }) {
  if (!steps?.length) return null;

  return (
    <Card className="p-6 holographic-card">
      <div className="flex items-center gap-2 mb-4">
        <Brain className="h-5 w-5 text-violet-300" />
        <div className="text-xs uppercase tracking-widest text-slate-500">
          AI reasoning chain
        </div>
      </div>
      <ol className="space-y-3">
        {steps.map((step, i) => (
          <motion.li
            key={i}
            initial={{ opacity: 0, x: -8 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: i * 0.08 }}
            className="flex gap-3 text-sm text-slate-300 leading-relaxed"
          >
            <span className="flex-shrink-0 h-6 w-6 rounded-full bg-cyan-500/15 ring-1 ring-cyan-500/25 flex items-center justify-center text-xs text-cyan-200 font-mono">
              {i + 1}
            </span>
            <span>{step}</span>
          </motion.li>
        ))}
      </ol>
    </Card>
  );
}
