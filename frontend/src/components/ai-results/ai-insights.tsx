"use client";

import DiagnosisCard from "@/components/ai-results/diagnosis-card";
import SummaryPanel from "@/components/ai-results/summary-panel";
import ReasoningChain from "@/components/ai-results/reasoning-chain";
import OrganRiskPanel from "@/components/ai-results/organ-risk-panel";
import EmergencyAlerts from "@/components/ai-results/emergency-alerts";
import ConfidenceMeter from "@/components/ai-results/confidence-meter";
import type { AIResult } from "@/types/medical";
import { motion } from "framer-motion";
import { FileText } from "lucide-react";

export default function AIInsights({ result }: { result: AIResult }) {
  const findings = result.findings ?? [];
  const summary = result.summary ?? {
    overall_risk: "Normal",
    critical_count: 0,
    abnormal_count: 0,
  };
  const critical = findings.filter((f) => f.severity === "Critical");
  const abnormal = findings.filter(
    (f) => f.severity !== "Normal" && f.severity !== "Mild",
  );

  return (
    <div className="space-y-6">
      {summary.emergency_flags?.length ? (
        <EmergencyAlerts flags={summary.emergency_flags} />
      ) : null}

      <SummaryPanel summary={summary} />

      {typeof summary.confidence === "number" ? (
        <div className="holographic-card rounded-2xl p-4">
          <ConfidenceMeter
            value={summary.confidence}
            label="Global interpretation confidence"
          />
          {summary.engine_version ? (
            <div className="mt-2 text-[10px] uppercase tracking-widest text-slate-600">
              Engine: {summary.engine_version} ·{" "}
              {summary.alias_variations ?? 0} alias variations ·{" "}
              {summary.markers_detected ?? findings.length} detected
            </div>
          ) : null}
        </div>
      ) : null}

      {summary.reasoning_chain?.length ? (
        <ReasoningChain steps={summary.reasoning_chain} />
      ) : null}

      {result.organ_systems ? (
        <OrganRiskPanel systems={result.organ_systems} />
      ) : null}

      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-xl bg-white/5 ring-1 ring-white/10">
            <FileText className="h-4 w-4 text-slate-300" />
          </div>
          <div>
            <div className="text-xs uppercase tracking-widest text-slate-500">
              Marker intelligence
            </div>
            <div className="mt-0.5 text-lg font-semibold">{result.filename}</div>
          </div>
        </div>
        <div className="flex gap-2 text-xs">
          <span className="px-3 py-1 rounded-full bg-red-500/15 text-red-200 ring-1 ring-red-500/20">
            {critical.length} critical
          </span>
          <span className="px-3 py-1 rounded-full bg-amber-500/15 text-amber-100 ring-1 ring-amber-500/20">
            {abnormal.length} flagged
          </span>
          <span className="px-3 py-1 rounded-full bg-white/5 text-slate-300 ring-1 ring-white/10">
            {findings.length} markers
          </span>
        </div>
      </div>

      <motion.div layout className="grid lg:grid-cols-2 gap-4">
        {findings.map((f, i) => (
          <DiagnosisCard
            key={`${f.marker}-${String(f.value)}-${i}`}
            finding={f}
            index={i}
          />
        ))}
      </motion.div>
    </div>
  );
}
