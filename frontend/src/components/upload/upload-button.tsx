"use client";

import Button from "@/components/ui/button";
import { UploadCloud } from "lucide-react";

export default function UploadButton({
  onPick,
  loading,
  label = "Upload laboratory PDF",
}: {
  onPick: () => void;
  loading?: boolean;
  label?: string;
}) {
  return (
    <Button onClick={onPick} loading={loading} className="w-full" size="lg">
      <UploadCloud className="h-5 w-5" />
      {label}
    </Button>
  );
}

