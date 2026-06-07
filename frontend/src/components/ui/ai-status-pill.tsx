"use client";

import { Activity } from "lucide-react";

export default function AIStatusPill() {
  return (
    <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-emerald-500/10 ring-1 ring-emerald-500/25 text-emerald-200 text-sm">
      <Activity className="h-4 w-4 ai-pulse" />
      <span>Neural engine online</span>
    </div>
  );
}
