"use client";

import { motion } from "framer-motion";

export default function PageHeader({
  title,
  subtitle,
  badge,
}: {
  title: string;
  subtitle: string;
  badge?: string;
}) {
  return (
    <motion.header
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.45 }}
      className="mb-8"
    >
      {badge ? (
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs uppercase tracking-widest bg-cyan-500/10 text-cyan-200 ring-1 ring-cyan-500/25 mb-4">
          <span className="h-1.5 w-1.5 rounded-full bg-cyan-400 ai-pulse" />
          {badge}
        </div>
      ) : null}
      <h1 className="text-4xl lg:text-5xl font-bold tracking-tight bg-gradient-to-r from-white via-slate-100 to-slate-400 bg-clip-text text-transparent">
        {title}
      </h1>
      <p className="mt-3 text-slate-400 text-base lg:text-lg max-w-2xl leading-relaxed">
        {subtitle}
      </p>
    </motion.header>
  );
}
