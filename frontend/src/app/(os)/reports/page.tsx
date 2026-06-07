"use client";

import AnalysisTheater from "@/components/analysis/analysis-theater";
import AIInsights from "@/components/ai-results/ai-insights";
import ReportHistory from "@/components/history/report-history";
import PageHeader from "@/components/shell/page-header";
import UploadZone from "@/components/upload/upload-zone";
import Button from "@/components/ui/button";
import { ApiError, uploadReport } from "@/lib/api";
import { toAIResult } from "@/lib/medical-utils";
import {
  buildReportRecord,
  useReportsContext,
} from "@/providers/reports-provider";
import type { AIResult, ReportRecord } from "@/types/medical";
import { motion, AnimatePresence } from "framer-motion";
import { RefreshCw, Sparkles } from "lucide-react";
import { useCallback, useState } from "react";

export default function ReportsPage() {
  const { reports, loading, error, refresh, upsertReport } = useReportsContext();

  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [uploadNotice, setUploadNotice] = useState<string | null>(null);
  const [active, setActive] = useState<AIResult | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [processingFile, setProcessingFile] = useState<string | undefined>();

  const onFile = useCallback(
    async (file: File) => {
      setUploading(true);
      setUploadError(null);
      setUploadNotice(null);
      setProcessingFile(file.name);
      try {
        const res = await uploadReport(file);
        const result = toAIResult(res);
        setActive(result);
        setSelectedId(res.id);
        const count =
          (res as { markers_detected?: number }).markers_detected ??
          result.findings.length;
        setUploadNotice(
          `Analysis complete — ${count} markers detected (${result.summary.critical_count} critical).`,
        );
        upsertReport(
          buildReportRecord(res.id, res.created_at, result.filename, result),
        );
        void refresh();
      } catch (e) {
        const msg =
          e instanceof ApiError
            ? e.message
            : e instanceof Error
              ? e.message
              : "Upload failed";
        setUploadError(msg);
        setActive(null);
      } finally {
        setUploading(false);
        setProcessingFile(undefined);
      }
    },
    [refresh, upsertReport],
  );

  const onSelect = useCallback((r: ReportRecord) => {
    setActive(r.ai_result ? toAIResult(r.ai_result) : null);
    setSelectedId(r.id);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }, []);

  return (
    <section className="p-6 lg:p-10 max-w-[1600px] mx-auto">
      <PageHeader
        badge="Analysis Theater"
        title="Laboratory Intelligence"
        subtitle="Upload pathology PDFs. Watch autonomous OCR, marker detection, and clinical reasoning unfold in real time."
      />

      <div className="grid xl:grid-cols-12 gap-6">
        <div className="xl:col-span-7 space-y-6">
          <UploadZone
            onFile={onFile}
            loading={uploading}
            error={uploadError}
            disabled={uploading}
          />
          {uploadNotice && !uploadError ? (
            <div className="text-sm text-emerald-200 bg-emerald-500/10 ring-1 ring-emerald-500/20 rounded-2xl p-3">
              {uploadNotice}
            </div>
          ) : null}

          <AnalysisTheater active={uploading} filename={processingFile} />

          <AnimatePresence mode="wait">
            {!uploading && active ? (
              <motion.div
                key={selectedId ?? active.filename}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -10 }}
                transition={{ duration: 0.45 }}
              >
                <AIInsights result={active} />
              </motion.div>
            ) : !uploading ? (
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                className="holographic-card rounded-3xl p-10 text-center"
              >
                <div className="inline-flex p-4 rounded-3xl bg-violet-500/15 ring-1 ring-violet-500/25 mb-4">
                  <Sparkles className="h-8 w-8 text-violet-200" />
                </div>
                <div className="text-lg font-semibold text-slate-100">
                  Awaiting laboratory document
                </div>
                <p className="mt-2 text-sm text-slate-400 max-w-md mx-auto">
                  Drop a PDF to activate the clinical intelligence pipeline.
                  Results appear with severity classification and AI recommendations.
                </p>
              </motion.div>
            ) : null}
          </AnimatePresence>
        </div>

        <div className="xl:col-span-5 space-y-4">
          <div className="flex items-center justify-between sticky top-0 z-10 py-2 backdrop-blur-md">
            <div>
              <div className="text-xs uppercase tracking-widest text-slate-500">
                Report archive
              </div>
              <div className="text-sm text-slate-300 mt-1">
                {reports.length} analyses stored
              </div>
            </div>
            <Button
              variant="secondary"
              onClick={() => void refresh()}
              loading={loading}
              size="sm"
            >
              <RefreshCw className="h-4 w-4" />
              Sync
            </Button>
          </div>

          <ReportHistory
            reports={reports}
            loading={loading}
            error={error}
            onSelect={onSelect}
            selectedId={selectedId}
          />
        </div>
      </div>
    </section>
  );
}
