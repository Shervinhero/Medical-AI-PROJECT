import type { RadiologyDiagnosis } from "@/types/radiology";

export function diagnosisStyle(diagnosis: string): {
  text: string;
  badge: string;
} {
  const d = diagnosis as RadiologyDiagnosis;
  switch (d) {
    case "PNEUMONIA":
      return {
        text: "text-red-200",
        badge: "bg-red-500/15 text-red-200 ring-red-500/25",
      };
    case "TUBERCULOSIS":
      return {
        text: "text-amber-200",
        badge: "bg-amber-500/15 text-amber-200 ring-amber-500/25",
      };
    case "NORMAL":
    default:
      return {
        text: "text-emerald-200",
        badge: "bg-emerald-500/15 text-emerald-200 ring-emerald-500/25",
      };
  }
}
