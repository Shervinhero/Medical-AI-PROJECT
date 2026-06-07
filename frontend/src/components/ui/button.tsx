"use client";

import { cn } from "@/lib/utils";
import { Loader2 } from "lucide-react";

type Props = React.ButtonHTMLAttributes<HTMLButtonElement> & {
  loading?: boolean;
  variant?: "primary" | "secondary" | "ghost" | "danger";
  size?: "sm" | "md" | "lg";
};

export default function Button({
  className,
  loading,
  disabled,
  variant = "primary",
  size = "md",
  children,
  ...props
}: Props) {
  const v =
    variant === "primary"
      ? "bg-cyan-500/20 hover:bg-cyan-500/30 text-cyan-100 ring-1 ring-cyan-500/25"
      : variant === "secondary"
        ? "bg-white/8 hover:bg-white/12 text-slate-100 ring-1 ring-white/10"
        : variant === "danger"
          ? "bg-red-500/15 hover:bg-red-500/20 text-red-100 ring-1 ring-red-500/25"
          : "bg-transparent hover:bg-white/8 text-slate-100";

  const s =
    size === "sm"
      ? "h-9 px-3 text-sm rounded-xl"
      : size === "lg"
        ? "h-12 px-5 text-base rounded-2xl"
        : "h-10 px-4 text-sm rounded-2xl";

  return (
    <button
      className={cn(
        "inline-flex items-center justify-center gap-2 transition outline-none focus-visible:ring-2 focus-visible:ring-cyan-400/60 disabled:opacity-60 disabled:cursor-not-allowed",
        v,
        s,
        className,
      )}
      disabled={disabled || loading}
      {...props}
    >
      {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
      {children}
    </button>
  );
}

