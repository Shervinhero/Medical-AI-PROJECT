"use client";

export default function AmbientBackground() {
  return (
    <div className="pointer-events-none fixed inset-0 overflow-hidden -z-10">
      <div className="absolute -top-32 left-1/4 h-96 w-96 rounded-full bg-cyan-500/20 blur-[120px] ai-pulse" />
      <div
        className="absolute top-1/3 right-0 h-80 w-80 rounded-full bg-violet-500/15 blur-[100px] ai-pulse"
        style={{ animationDelay: "1s" }}
      />
      <div
        className="absolute bottom-0 left-1/3 h-64 w-64 rounded-full bg-emerald-500/10 blur-[90px] ai-pulse"
        style={{ animationDelay: "2s" }}
      />
      <div className="absolute inset-0 grid-glow opacity-30" />
    </div>
  );
}
