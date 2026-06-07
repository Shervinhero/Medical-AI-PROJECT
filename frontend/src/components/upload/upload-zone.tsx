"use client";

import { cn } from "@/lib/utils";
import { FileText, Upload } from "lucide-react";
import { useCallback, useMemo, useRef, useState } from "react";
import UploadButton from "./upload-button";
import { motion } from "framer-motion";

export default function UploadZone({
  onFile,
  loading,
  error,
  disabled,
}: {
  onFile: (file: File) => void;
  loading?: boolean;
  error?: string | null;
  disabled?: boolean;
}) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [drag, setDrag] = useState(false);

  const accept = useMemo(
    () => ".pdf,application/pdf,image/png,image/jpeg,image/webp,image/tiff",
    [],
  );

  const pick = useCallback(() => {
    if (!disabled) inputRef.current?.click();
  }, [disabled]);

  const handleFiles = useCallback(
    (files: FileList | null) => {
      const f = files?.[0];
      if (!f || disabled) return;
      onFile(f);
    },
    [onFile, disabled],
  );

  return (
    <motion.div
      className="holographic-card rounded-3xl p-6 relative overflow-hidden"
      whileHover={!disabled ? { scale: 1.005 } : undefined}
      transition={{ type: "spring", stiffness: 400, damping: 30 }}
    >
      <div
        className={cn(
          "rounded-3xl border border-dashed p-6 transition-all duration-300",
          drag && !disabled
            ? "border-cyan-400/60 bg-cyan-500/10 glow-cyan-ring"
            : "border-white/15 bg-white/5",
          disabled && "opacity-60 pointer-events-none",
        )}
        onDragEnter={(e) => {
          e.preventDefault();
          e.stopPropagation();
          if (!disabled) setDrag(true);
        }}
        onDragOver={(e) => {
          e.preventDefault();
          e.stopPropagation();
          if (!disabled) setDrag(true);
        }}
        onDragLeave={(e) => {
          e.preventDefault();
          e.stopPropagation();
          setDrag(false);
        }}
        onDrop={(e) => {
          e.preventDefault();
          e.stopPropagation();
          setDrag(false);
          handleFiles(e.dataTransfer.files);
        }}
      >
        <div className="flex items-start gap-4">
          <div className="p-3 rounded-2xl bg-gradient-to-br from-cyan-500/25 to-violet-500/15 ring-1 ring-cyan-500/25">
            <Upload className="h-5 w-5 text-cyan-200" />
          </div>
          <div className="flex-1">
            <h3 className="text-lg font-semibold">Laboratory document ingest</h3>
            <p className="text-sm text-slate-400 mt-1">
              Drop a pathology PDF. Autonomous OCR, marker extraction, and
              clinical reasoning activate instantly.
            </p>

            <div className="mt-5">
              <UploadButton onPick={pick} loading={loading} />
            </div>

            <div className="mt-4 flex items-center gap-2 text-xs text-slate-500">
              <FileText className="h-4 w-4" />
              PDF or photo (PNG/JPG) · English & German lab reports
            </div>

            {error ? (
              <div className="mt-4 text-sm text-red-200 bg-red-500/10 ring-1 ring-red-500/20 rounded-2xl p-3">
                {error}
              </div>
            ) : null}
          </div>
        </div>
      </div>

      <input
        ref={inputRef}
        type="file"
        accept={accept}
        className="hidden"
        disabled={disabled}
        onChange={(e) => handleFiles(e.target.files)}
      />
    </motion.div>
  );
}
