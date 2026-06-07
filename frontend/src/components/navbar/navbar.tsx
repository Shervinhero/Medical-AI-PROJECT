"use client";

import { useAuth } from "@/providers/auth-provider";
import { Activity, LogOut, Menu, User, Zap } from "lucide-react";
import { useState } from "react";
import Link from "next/link";

const MOBILE_LINKS = [
  { href: "/dashboard", label: "Command Center" },
  { href: "/reports", label: "Analysis" },
  { href: "/assistant", label: "AI Assistant" },
  { href: "/radiology", label: "Radiology" },
  { href: "/login", label: "Access" },
];

export default function Navbar() {
  const [open, setOpen] = useState(false);
  const { user, logout, loading } = useAuth();

  return (
    <nav className="sticky top-0 z-40 w-full border-b border-white/10 bg-[#030508]/80 backdrop-blur-xl px-6 py-4 flex items-center justify-between">
      <div className="flex items-center gap-3">
        <button
          className="md:hidden p-2 rounded-2xl bg-white/8 ring-1 ring-white/10"
          onClick={() => setOpen((v) => !v)}
          aria-label="Toggle menu"
        >
          <Menu className="h-5 w-5 text-slate-200" />
        </button>

        <div className="p-2 rounded-2xl bg-gradient-to-br from-cyan-500/30 to-violet-500/20 ring-1 ring-cyan-500/25">
          <Activity className="h-5 w-5 text-cyan-200 ai-pulse" />
        </div>

        <div>
          <h1 className="text-base font-semibold tracking-tight">
            MEDICAL <span className="text-cyan-300">AI</span>
          </h1>
          <p className="text-[11px] uppercase tracking-widest text-slate-500">
            Autonomous clinical OS
          </p>
        </div>
      </div>

      <div className="flex items-center gap-3">
        {!loading && user ? (
          <div className="hidden sm:flex items-center gap-2 px-3 py-1.5 rounded-full bg-white/5 text-slate-200 text-xs ring-1 ring-white/10 max-w-[200px]">
            <User className="h-3.5 w-3.5 shrink-0 text-cyan-300" />
            <span className="truncate">{user.full_name || user.email}</span>
          </div>
        ) : !loading ? (
          <Link
            href="/login"
            className="hidden sm:inline-flex text-xs text-slate-400 hover:text-cyan-200 px-3 py-1.5"
          >
            Sign in
          </Link>
        ) : null}
        {user ? (
          <button
            type="button"
            onClick={() => logout()}
            className="hidden sm:inline-flex items-center gap-1.5 px-3 py-1.5 rounded-2xl text-xs text-slate-400 hover:text-red-200 hover:bg-red-500/10 ring-1 ring-white/10"
          >
            <LogOut className="h-3.5 w-3.5" />
            Log out
          </button>
        ) : null}
        <div className="hidden sm:flex items-center gap-2 px-3 py-1.5 rounded-full bg-emerald-500/10 text-emerald-200 text-xs ring-1 ring-emerald-500/20">
          <span className="h-1.5 w-1.5 rounded-full bg-emerald-400 ai-pulse" />
          Neural link active
        </div>
        <Link
          href="/reports"
          className="inline-flex items-center gap-2 px-4 py-2 rounded-2xl bg-gradient-to-r from-cyan-500/20 to-violet-500/15 hover:from-cyan-500/30 text-sm text-cyan-50 ring-1 ring-cyan-500/25 transition"
        >
          <Zap className="h-4 w-4" />
          New analysis
        </Link>
      </div>

      {open ? (
        <div className="md:hidden absolute top-full left-4 right-4 mt-2 glass rounded-3xl p-4 z-50 shadow-2xl">
          <div className="grid grid-cols-2 gap-2 text-sm">
            {MOBILE_LINKS.map((l) => (
              <Link
                key={l.href}
                href={l.href}
                className="p-3 rounded-2xl bg-white/5 ring-1 ring-white/10 hover:bg-cyan-500/10 transition"
                onClick={() => setOpen(false)}
              >
                {l.label}
              </Link>
            ))}
          </div>
        </div>
      ) : null}
    </nav>
  );
}
