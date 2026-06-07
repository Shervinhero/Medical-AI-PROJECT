"use client";

import {
  LayoutDashboard,
  FileText,
  ScanSearch,
  LogIn,
  Brain,
  MessageSquare,
} from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { cn } from "@/lib/utils";

const NAV = [
  { href: "/dashboard", title: "Command Center", icon: LayoutDashboard },
  { href: "/reports", title: "Lab Analysis", icon: FileText },
  { href: "/assistant", title: "AI Assistant", icon: MessageSquare },
  { href: "/radiology", title: "Radiology", icon: ScanSearch },
  { href: "/login", title: "Access", icon: LogIn },
];

export default function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="w-[260px] min-h-screen border-r border-white/10 bg-black/40 backdrop-blur-2xl p-5 hidden md:flex flex-col">
      <div className="mb-8">
        <div className="flex items-center gap-2">
          <div className="p-2 rounded-xl bg-cyan-500/20 ring-1 ring-cyan-500/25">
            <Brain className="h-5 w-5 text-cyan-300" />
          </div>
          <div>
            <h2 className="text-lg font-bold tracking-tight">
              MEDICAL<span className="text-cyan-400">AI</span>
            </h2>
            <p className="text-[10px] uppercase tracking-widest text-slate-500">
              Clinical OS v1
            </p>
          </div>
        </div>
      </div>

      <nav className="space-y-1.5 flex-1">
        {NAV.map((item) => {
          const active = pathname?.startsWith(item.href);
          const Icon = item.icon;
          return (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "flex items-center gap-3 px-4 py-3.5 rounded-2xl text-sm transition-all duration-300",
                active
                  ? "bg-gradient-to-r from-cyan-500/20 to-violet-500/10 text-cyan-50 ring-1 ring-cyan-500/30 shadow-[0_0_24px_rgba(34,211,238,0.12)]"
                  : "text-slate-400 hover:text-slate-100 hover:bg-white/5",
              )}
            >
              <Icon
                size={18}
                className={cn(active ? "text-cyan-300" : "text-slate-500")}
              />
              {item.title}
            </Link>
          );
        })}
      </nav>

      <div className="mt-auto pt-6 text-[10px] text-slate-600 uppercase tracking-widest">
        Decision support only
      </div>
    </aside>
  );
}
