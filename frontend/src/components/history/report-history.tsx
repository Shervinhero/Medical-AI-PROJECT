"use client";

import ReportCard from "@/components/history/report-card";
import Loader from "@/components/ui/loader";
import type { ReportRecord } from "@/types/medical";

export default function ReportHistory({
  reports,
  loading,
  error,
  onSelect,
  selectedId,
}: {
  reports: ReportRecord[];
  loading: boolean;
  error: string | null;
  onSelect: (r: ReportRecord) => void;
  selectedId?: string | null;
}) {
  if (loading && !reports.length) {
    return <Loader label="Syncing archive…" />;
  }

  if (error) {
    return (
      <div className="text-sm text-red-200 bg-red-500/10 ring-1 ring-red-500/20 rounded-2xl p-4">
        {error}
      </div>
    );
  }

  if (!reports.length) {
    return (
      <div className="holographic-card rounded-3xl p-6 text-sm text-slate-400 text-center">
        No analyses yet. Upload a PDF to populate the archive.
      </div>
    );
  }

  return (
    <div className="space-y-3 max-h-[calc(100vh-220px)] overflow-y-auto pr-1">
      {reports.map((r) => (
        <ReportCard
          key={r.id}
          report={r}
          onSelect={onSelect}
          selected={selectedId === r.id}
        />
      ))}
    </div>
  );
}
