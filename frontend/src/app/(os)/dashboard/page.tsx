"use client";

import RiskChart from "@/components/charts/risk-chart";
import HealthScore from "@/components/charts/health-score";
import PageHeader from "@/components/shell/page-header";
import AIStatusPill from "@/components/ui/ai-status-pill";
import TelemetryCard from "@/components/ui/telemetry-card";
import Loader from "@/components/ui/loader";
import {
  aggregateRiskTotals,
  computeHealthScore,
} from "@/lib/health-score";
import { useReportsContext } from "@/providers/reports-provider";
import { Activity, AlertTriangle, Brain, FileStack } from "lucide-react";
import Link from "next/link";
import { motion } from "framer-motion";

export default function DashboardPage() {
  const { reports, loading, error, criticalCount } = useReportsContext();
  const healthScore = computeHealthScore(reports);
  const { critical, abnormal } = aggregateRiskTotals(reports);
  const latest = reports[0];

  return (
    <section className="p-6 lg:p-10 max-w-7xl mx-auto">
      <div className="flex flex-col lg:flex-row lg:items-end lg:justify-between gap-4 mb-2">
        <PageHeader
          badge="Command Center"
          title="Clinical Intelligence"
          subtitle="Real-time laboratory telemetry, risk signals, and autonomous interpretation across your patient report pipeline."
        />
        <AIStatusPill />
      </div>

      <div className="grid sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <TelemetryCard
          label="Reports analyzed"
          value={loading ? "—" : reports.length}
          sub="Live from PostgreSQL"
          icon={FileStack}
          accent="cyan"
          delay={0}
        />
        <TelemetryCard
          label="Critical signals"
          value={loading ? "—" : criticalCount}
          sub="Across all reports"
          icon={AlertTriangle}
          accent="red"
          delay={0.05}
        />
        <TelemetryCard
          label="Abnormal markers"
          value={loading ? "—" : abnormal}
          sub="Aggregate count"
          icon={Activity}
          accent="amber"
          delay={0.1}
        />
        <TelemetryCard
          label="Alias intelligence"
          value={latest?.ai_result?.summary?.alias_variations ?? "500+"}
          sub={latest?.ai_result?.summary?.engine_version ?? "universal_nlp_v2"}
          icon={Brain}
          accent="violet"
          delay={0.15}
        />
      </div>

      {error ? (
        <div className="mt-4 text-sm text-red-200 bg-red-500/10 ring-1 ring-red-500/20 rounded-2xl p-4">
          {error}
        </div>
      ) : null}

      <div className="mt-8 grid xl:grid-cols-12 gap-6">
        <motion.div
          className="xl:col-span-4"
          initial={{ opacity: 0, x: -12 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ delay: 0.2 }}
        >
          <HealthScore
            score={healthScore}
            loading={loading}
            overallRisk={latest?.ai_result?.summary?.overall_risk}
          />
        </motion.div>

        <motion.div
          className="xl:col-span-8 space-y-4"
          initial={{ opacity: 0, x: 12 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ delay: 0.25 }}
        >
          {loading ? <Loader label="Syncing telemetry…" /> : null}
          <RiskChart critical={critical} abnormal={abnormal} />
        </motion.div>
      </div>

      {latest?.ai_result?.summary?.top_concerns?.length ? (
        <motion.div
          className="mt-8 holographic-card rounded-3xl p-6"
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.35 }}
        >
          <div className="text-xs uppercase tracking-widest text-slate-500 mb-4">
            Latest report — priority concerns
          </div>
          <div className="flex flex-wrap gap-2">
            {latest.ai_result.summary.top_concerns.map((c) => (
              <span
                key={c}
                className="px-4 py-2 rounded-full text-sm bg-violet-500/10 text-violet-100 ring-1 ring-violet-500/20"
              >
                {c}
              </span>
            ))}
          </div>
          <Link
            href="/reports"
            className="inline-block mt-6 text-sm text-cyan-300 hover:text-cyan-200 transition"
          >
            Open full analysis →
          </Link>
        </motion.div>
      ) : (
        <motion.div
          className="mt-8 holographic-card rounded-3xl p-8 text-center"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
        >
          <p className="text-slate-400">No reports yet.</p>
          <Link
            href="/reports"
            className="inline-block mt-4 px-6 py-3 rounded-2xl bg-cyan-500/20 text-cyan-100 ring-1 ring-cyan-500/30 hover:bg-cyan-500/30 transition"
          >
            Upload first laboratory PDF
          </Link>
        </motion.div>
      )}
    </section>
  );
}
