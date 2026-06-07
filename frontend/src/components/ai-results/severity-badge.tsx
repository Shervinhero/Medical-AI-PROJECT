"use client";

import { SEVERITY_COLORS } from "@/lib/constants";
import { cn } from "@/lib/utils";
import type { Severity } from "@/types/medical";

export default function SeverityBadge({ severity }: { severity: Severity }) {
  const c = SEVERITY_COLORS[severity];
  return (
    <span
      className={cn(
        "inline-flex items-center px-3 py-1 rounded-full text-xs font-semibold",
        c.bg,
        c.text,
        c.ring,
      )}
    >
      {severity}
    </span>
  );
}

