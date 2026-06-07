"use client";

import ChatPanel from "@/components/ai-chat/chat-panel";
import PageHeader from "@/components/shell/page-header";
import { useReportsContext } from "@/providers/reports-provider";
import { useMemo, useState } from "react";

export default function AssistantPage() {
  const { reports } = useReportsContext();
  const [selectedId, setSelectedId] = useState<string | null>(
    reports[0]?.id ?? null,
  );

  const selected = useMemo(
    () => reports.find((r) => r.id === selectedId),
    [reports, selectedId],
  );

  return (
    <section className="p-6 lg:p-10 max-w-6xl mx-auto">
      <PageHeader
        badge="Phase 3 · RAG + Chat"
        title="AI Doctor Assistant"
        subtitle="Retrieval-augmented clinical dialogue grounded in your laboratory reports, reasoning chains, and organ-system intelligence."
      />

      <div className="grid lg:grid-cols-12 gap-6">
        <div className="lg:col-span-4 space-y-3">
          <div className="text-xs uppercase tracking-widest text-slate-500">
            Report context
          </div>
          <div className="max-h-[420px] overflow-y-auto space-y-2 pr-1">
            {reports.length === 0 ? (
              <p className="text-sm text-slate-500 p-4 holographic-card rounded-2xl">
                Upload a report first to enable grounded chat.
              </p>
            ) : (
              reports.map((r) => (
                <button
                  key={r.id}
                  type="button"
                  onClick={() => setSelectedId(r.id)}
                  className={`w-full text-left p-3 rounded-2xl text-sm transition ring-1 ${
                    selectedId === r.id
                      ? "bg-cyan-500/15 ring-cyan-500/30 text-cyan-50"
                      : "bg-white/5 ring-white/10 text-slate-300 hover:bg-white/8"
                  }`}
                >
                  <div className="font-medium truncate">{r.filename}</div>
                  <div className="text-xs text-slate-500 mt-1">
                    {r.ai_result.summary.overall_risk} ·{" "}
                    {r.ai_result.summary.markers_detected ?? 0} markers
                  </div>
                </button>
              ))
            )}
          </div>
        </div>

        <div className="lg:col-span-8">
          <ChatPanel
            reportId={selectedId}
            reportName={selected?.filename}
          />
        </div>
      </div>
    </section>
  );
}
