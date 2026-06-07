"use client";

import { Loader2 } from "lucide-react";

export default function Loader({ label }: { label?: string }) {
  return (
    <div className="flex items-center gap-3 text-slate-300">
      <Loader2 className="h-5 w-5 animate-spin text-cyan-300" />
      <span className="text-sm">{label ?? "Loading…"}</span>
    </div>
  );
}

