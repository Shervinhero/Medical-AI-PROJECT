"use client";

import Card from "@/components/ui/card";
import { diagnosisStyle } from "@/lib/radiology-styles";
import type { RadiologyAnalysis, RadiologyReport } from "@/types/radiology";
import { motion } from "framer-motion";
import { Activity, AlertTriangle, CheckCircle2, Scan, ShieldAlert } from "lucide-react";

export default function RadiologyReportView({
  report,
  analysis,
}: {
  report: RadiologyReport;
  analysis: RadiologyAnalysis;
}) {
  const style = diagnosisStyle(report.diagnosis);
  const probs: Record<string, number> = {
    ...(analysis.class_probabilities ?? analysis.probability_distribution ?? {}),
  };

  const Icon =
    report.diagnosis === "PNEUMONIA"
      ? AlertTriangle
      : report.diagnosis === "TUBERCULOSIS"
        ? ShieldAlert
        : CheckCircle2;

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      className="space-y-4"
    >
      <Card className="p-6 holographic-card">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <div className="text-xs uppercase tracking-widest text-slate-500">
              AI impression
            </div>
            <div className={`text-2xl font-bold mt-1 ${style.text}`}>
              {report.diagnosis}
            </div>
            <div className="text-sm text-slate-400 mt-1">
              Confidence: {report.confidence_percent}%
            </div>
          </div>
          <Icon className={`h-8 w-8 ${style.text}`} />
        </div>
        <p className="mt-4 text-sm text-slate-300 leading-relaxed">
          {report.narrative_summary}
        </p>
      </Card>

      {Object.keys(probs).length > 0 ? (
        <Card className="p-5">
          <div className="text-xs uppercase tracking-widest text-slate-500 mb-3">
            Class probabilities
          </div>
          <div className="space-y-2">
            {(["NORMAL", "PNEUMONIA", "TUBERCULOSIS"] as const).map((label) => {
              const pct = Number(probs[label] ?? 0) * 100;
              return (
                <div key={label}>
                  <div className="flex justify-between text-xs mb-1">
                    <span className="text-slate-400">{label}</span>
                    <span className="text-slate-200">{pct.toFixed(1)}%</span>
                  </div>
                  <div className="h-2 rounded-full bg-white/10 overflow-hidden">
                    <div
                      className={`h-full rounded-full transition-all ${
                        label === "PNEUMONIA"
                          ? "bg-red-400"
                          : label === "TUBERCULOSIS"
                            ? "bg-amber-400"
                            : "bg-emerald-400"
                      }`}
                      style={{ width: `${Math.min(100, pct)}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </Card>
      ) : null}

      <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-3">
        {[
          { label: "Severity", value: report.severity, icon: Activity },
          { label: "Technical quality", value: report.technical_quality, icon: Scan },
          {
            label: "Image quality score",
            value: `${analysis.image_quality_score}/100`,
            icon: Activity,
          },
          { label: "Affected side", value: report.affected_side, icon: Scan },
          { label: "Exposure", value: analysis.exposure_validation, icon: Scan },
          { label: "Risk score", value: String(analysis.risk_score), icon: Activity },
        ].map((item) => (
          <Card key={item.label} className="p-4">
            <div className="text-[10px] uppercase tracking-widest text-slate-500">
              {item.label}
            </div>
            <div className="mt-1 font-semibold text-slate-100">{item.value}</div>
          </Card>
        ))}
      </div>

      <Card className="p-5">
        <div className="text-xs uppercase tracking-widest text-slate-500 mb-2">
          Findings
        </div>
        <ul className="space-y-2 text-sm text-slate-300">
          {report.findings.map((f, i) => (
            <li key={i} className="flex gap-2">
              <span className="text-cyan-400">•</span>
              {f}
            </li>
          ))}
        </ul>
      </Card>

      <Card className="p-5 border-cyan-500/20">
        <div className="text-xs uppercase tracking-widest text-cyan-400/80 mb-2">
          Recommendation
        </div>
        <p className="text-sm text-slate-200">{report.recommendation}</p>
        <p className="mt-3 text-[11px] text-slate-500">{report.disclaimer}</p>
      </Card>
    </motion.div>
  );
}
