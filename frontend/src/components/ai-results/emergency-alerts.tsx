"use client";

import { AlertOctagon } from "lucide-react";
import { motion } from "framer-motion";

export default function EmergencyAlerts({ flags }: { flags: string[] }) {
  if (!flags?.length) return null;

  return (
    <motion.div
      initial={{ opacity: 0, y: -8 }}
      animate={{ opacity: 1, y: 0 }}
      className="rounded-3xl p-4 bg-red-500/15 ring-2 ring-red-500/30 glow-critical"
    >
      <div className="flex items-center gap-2 text-red-200 font-semibold text-sm">
        <AlertOctagon className="h-5 w-5" />
        Emergency clinical signals
      </div>
      <ul className="mt-3 space-y-2">
        {flags.map((f) => (
          <li key={f} className="text-sm text-red-100/90 pl-2 border-l-2 border-red-400/50">
            {f}
          </li>
        ))}
      </ul>
    </motion.div>
  );
}
