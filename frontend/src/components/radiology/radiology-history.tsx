"use client";

import Card from "@/components/ui/card";
import { diagnosisStyle } from "@/lib/radiology-styles";
import { formatDateTime, cn } from "@/lib/utils";
import type { RadiologyStudySummary } from "@/types/radiology";

export default function RadiologyHistory({
  studies,
  selectedId,
  onSelect,
}: {
  studies: RadiologyStudySummary[];
  selectedId: string | null;
  onSelect: (s: RadiologyStudySummary) => void;
}) {
  if (!studies.length) {
    return (
      <Card className="p-6 text-center text-sm text-slate-400">
        No imaging studies yet. Upload a chest X-ray to begin.
      </Card>
    );
  }

  return (
    <div className="space-y-2 max-h-[480px] overflow-y-auto pr-1">
      {studies.map((s) => {
        const badge = diagnosisStyle(s.diagnosis).badge;
        return (
        <button
          key={s.id}
          type="button"
          onClick={() => onSelect(s)}
          className={cn(
            "w-full text-left p-4 rounded-2xl transition-all ring-1",
            selectedId === s.id
              ? "bg-violet-500/15 ring-violet-400/40"
              : "bg-white/5 ring-white/10 hover:bg-white/[0.08]",
          )}
        >
          <div className="font-medium text-sm truncate">{s.filename}</div>
          <div className="text-xs text-slate-500 mt-1">{formatDateTime(s.created_at)}</div>
          <div className="flex gap-2 mt-2 text-xs">
            <span className={cn("px-2 py-0.5 rounded-full ring-1", badge)}>
              {s.diagnosis}
            </span>
            <span className="text-slate-400">{s.confidence_percent}%</span>
          </div>
        </button>
      );
      })}
    </div>
  );
}
