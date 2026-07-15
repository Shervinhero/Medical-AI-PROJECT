"use client";

import PageHeader from "@/components/shell/page-header";
import RadiologyHistory from "@/components/radiology/radiology-history";
import RadiologyReportView from "@/components/radiology/radiology-report-view";
import RadiologyUploadZone from "@/components/radiology/radiology-upload-zone";
import Button from "@/components/ui/button";
import Card from "@/components/ui/card";
import { ApiError } from "@/lib/api";
import {
  fetchRadiologyHeatmapObjectUrl,
  fetchRadiologyStatus,
  fetchRadiologyStudies,
  fetchRadiologyStudy,
  uploadRadiologyImage,
} from "@/lib/radiology-api";
import type {
  RadiologyStudySummary,
  RadiologyUploadResponse,
} from "@/types/radiology";
import { motion } from "framer-motion";
import { BrainCircuit, RefreshCw } from "lucide-react";
import Image from "next/image";
import { useCallback, useEffect, useState } from "react";

export default function RadiologyPage() {
  const [studies, setStudies] = useState<RadiologyStudySummary[]>([]);
  const [active, setActive] = useState<RadiologyUploadResponse | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [modelLoaded, setModelLoaded] = useState<boolean | null>(null);
  const [heatmapSrc, setHeatmapSrc] = useState<string | null>(null);

  const loadStudies = useCallback(async () => {
    try {
      const list = await fetchRadiologyStudies();
      setStudies(list);
    } catch {
      /* optional on first load */
    }
  }, []);

  useEffect(() => {
    void loadStudies();
    void fetchRadiologyStatus()
      .then((s) => setModelLoaded(s.model_loaded))
      .catch(() => setModelLoaded(false));
  }, [loadStudies]);

  const onFile = useCallback(
    async (file: File) => {
      setUploading(true);
      setError(null);
      setNotice(null);
      try {
        const res = await uploadRadiologyImage(file);
        setActive(res);
        setSelectedId(res.id);
        setNotice(
          `Analysis complete — ${res.diagnosis} (${res.confidence_percent}% confidence).`,
        );
        void loadStudies();
      } catch (e) {
        setError(e instanceof ApiError ? e.message : "Upload failed");
        setActive(null);
      } finally {
        setUploading(false);
      }
    },
    [loadStudies],
  );

  // Load the ownership-scoped heatmap as an authenticated blob (an <img>/Image
  // element cannot attach the bearer token itself). Revoke the object URL on change.
  useEffect(() => {
    if (!selectedId) {
      setHeatmapSrc(null);
      return;
    }
    let objectUrl: string | null = null;
    let cancelled = false;
    fetchRadiologyHeatmapObjectUrl(selectedId)
      .then((url) => {
        if (cancelled) {
          URL.revokeObjectURL(url);
          return;
        }
        objectUrl = url;
        setHeatmapSrc(url);
      })
      .catch(() => setHeatmapSrc(null));
    return () => {
      cancelled = true;
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [selectedId]);

  return (
    <section className="p-6 lg:p-10 max-w-[1600px] mx-auto">
      <PageHeader
        badge="Radiology AI"
        title="Chest X-ray intelligence"
        subtitle="3-class AI: NORMAL · PNEUMONIA · TUBERCULOSIS — Grad-CAM, probability distribution, structured reports."
      />

      {modelLoaded === false ? (
        <Card className="p-4 mb-6 border-amber-500/30 bg-amber-500/10">
          <div className="flex items-center gap-3 text-sm text-amber-100">
            <BrainCircuit className="h-5 w-5 shrink-0" />
            <div>
              Model not trained yet. From <code className="text-amber-200">backend/</code> run:{" "}
              <code className="text-amber-200">pip install -r requirements-radiology.txt && python -m ai.train</code>
            </div>
          </div>
        </Card>
      ) : null}

      <div className="grid xl:grid-cols-12 gap-6">
        <div className="xl:col-span-7 space-y-6">
          <RadiologyUploadZone
            onFile={onFile}
            loading={uploading}
            error={error}
            disabled={uploading || modelLoaded === false}
          />
          {notice && !error ? (
            <div className="text-sm text-emerald-200 bg-emerald-500/10 ring-1 ring-emerald-500/20 rounded-2xl p-3">
              {notice}
            </div>
          ) : null}

          {active?.report && active.analysis ? (
            <RadiologyReportView report={active.report} analysis={active.analysis} />
          ) : (
            <Card className="p-10 text-center text-slate-400">
              Upload a chest X-ray to generate an AI radiology report with heatmap.
            </Card>
          )}
        </div>

        <div className="xl:col-span-5 space-y-4">
          <div className="flex items-center justify-between">
            <div className="text-xs uppercase tracking-widest text-slate-500">
              Imaging archive
            </div>
            <Button variant="secondary" size="sm" onClick={() => void loadStudies()}>
              <RefreshCw className="h-4 w-4" />
              Sync
            </Button>
          </div>
          <RadiologyHistory
            studies={studies}
            selectedId={selectedId}
            onSelect={(s) => {
              setSelectedId(s.id);
              void fetchRadiologyStudy(s.id)
                .then((full) => {
                  const ar = full.ai_result as RadiologyUploadResponse;
                  if (ar?.report && ar?.analysis) {
                    setActive({
                      success: true,
                      id: full.id,
                      created_at: full.created_at,
                      diagnosis: full.diagnosis,
                      confidence: full.confidence,
                      confidence_percent: full.confidence_percent,
                      report: ar.report,
                      analysis: ar.analysis,
                      heatmap_url: full.heatmap_url,
                    });
                  }
                })
                .catch(() => setActive(null));
            }}
          />

          {heatmapSrc && selectedId ? (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="holographic-card rounded-3xl p-4"
            >
              <div className="text-xs uppercase tracking-widest text-slate-500 mb-3">
                Grad-CAM heatmap
              </div>
              <div className="relative aspect-square rounded-2xl overflow-hidden ring-1 ring-white/10 bg-black/40">
                <Image
                  src={heatmapSrc}
                  alt="Grad-CAM heatmap"
                  fill
                  className="object-contain"
                  unoptimized
                />
              </div>
            </motion.div>
          ) : null}
        </div>
      </div>
    </section>
  );
}
