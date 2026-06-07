import type { Severity } from "@/types/medical";

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export const SEVERITY_COLORS: Record<
  Severity,
  { bg: string; text: string; ring: string }
> = {
  Critical: {
    bg: "bg-red-500/15",
    text: "text-red-300",
    ring: "ring-1 ring-red-500/25",
  },
  High: {
    bg: "bg-orange-500/15",
    text: "text-orange-300",
    ring: "ring-1 ring-orange-500/25",
  },
  Moderate: {
    bg: "bg-yellow-500/15",
    text: "text-yellow-200",
    ring: "ring-1 ring-yellow-500/25",
  },
  Mild: {
    bg: "bg-yellow-400/10",
    text: "text-yellow-100",
    ring: "ring-1 ring-yellow-400/20",
  },
  Normal: {
    bg: "bg-emerald-500/12",
    text: "text-emerald-200",
    ring: "ring-1 ring-emerald-500/20",
  },
};

