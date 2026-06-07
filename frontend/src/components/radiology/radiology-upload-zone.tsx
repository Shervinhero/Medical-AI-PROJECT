"use client";

import UploadButton from "@/components/upload/upload-button";
import { cn } from "@/lib/utils";
import { Scan } from "lucide-react";
import { useCallback, useRef, useState } from "react";

export default function RadiologyUploadZone({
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

  const pick = useCallback(() => {
    if (!disabled) inputRef.current?.click();
  }, [disabled]);

  const handleFiles = useCallback(
    (files: FileList | null) => {
      const f = files?.[0];
      if (f && !disabled) onFile(f);
    },
    [onFile, disabled],
  );

  return (
    <div
      className={cn(
        "holographic-card rounded-3xl p-6 border border-dashed transition-all",
        drag ? "border-violet-400/60 bg-violet-500/10" : "border-white/15",
        disabled && "opacity-60",
      )}
      onDragOver={(e) => {
        e.preventDefault();
        if (!disabled) setDrag(true);
      }}
      onDragLeave={() => setDrag(false)}
      onDrop={(e) => {
        e.preventDefault();
        setDrag(false);
        handleFiles(e.dataTransfer.files);
      }}
    >
      <div className="flex items-start gap-4">
        <div className="p-3 rounded-2xl bg-violet-500/20 ring-1 ring-violet-500/30">
          <Scan className="h-5 w-5 text-violet-200" />
        </div>
        <div className="flex-1">
          <h3 className="text-lg font-semibold">Chest X-ray ingest</h3>
          <p className="text-sm text-slate-400 mt-1">
            Upload a frontal chest radiograph for AI-assisted analysis, Grad-CAM
            heatmap, and structured report.
          </p>
          <div className="mt-5">
            <UploadButton onPick={pick} loading={loading} label="Upload chest X-ray" />
          </div>
          {error ? (
            <div className="mt-4 text-sm text-red-200 bg-red-500/10 ring-1 ring-red-500/20 rounded-2xl p-3">
              {error}
            </div>
          ) : null}
        </div>
      </div>
      <input
        ref={inputRef}
        type="file"
        accept="image/png,image/jpeg,image/webp,image/tiff"
        className="hidden"
        disabled={disabled}
        onChange={(e) => handleFiles(e.target.files)}
      />
    </div>
  );
}
