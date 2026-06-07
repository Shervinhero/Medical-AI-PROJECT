export type RadiologyDiagnosis = "NORMAL" | "PNEUMONIA" | "TUBERCULOSIS";

export type RadiologyStudySummary = {
  id: string;
  filename: string;
  created_at: string;
  diagnosis: RadiologyDiagnosis;
  confidence: number;
  confidence_percent: number;
  technical_quality?: string;
  heatmap_url: string;
};

export type RadiologyUploadResponse = {
  success: boolean;
  id: string;
  created_at: string;
  diagnosis: RadiologyDiagnosis;
  confidence: number;
  confidence_percent: number;
  report: RadiologyReport;
  analysis: RadiologyAnalysis;
  heatmap_url: string;
  model?: { architecture: string; version: string };
};

export type RadiologyReport = {
  diagnosis: RadiologyDiagnosis;
  confidence_percent: number;
  findings: string[];
  findings_text: string;
  severity: string;
  technical_quality: string;
  recommendation: string;
  affected_side: string;
  narrative_summary: string;
  structured_sections: Record<string, unknown>;
  disclaimer: string;
};

export type RadiologyAnalysis = {
  image_quality_score: number;
  blur_detection: { detected: boolean; score: number; label: string };
  brightness: { mean: number; status: string };
  contrast: { std: number; label: string };
  noise_estimation: number;
  exposure_validation: string;
  resolution: { width: number; height: number; label: string };
  orientation_validation: string;
  lung_localization: { detected: boolean };
  severity: string;
  risk_score: number;
  technical_quality: string;
  abnormality_localization?: {
    method: string;
    affected_side: string;
    heatmap_available: boolean;
  };
  class_probabilities?: Record<RadiologyDiagnosis, number>;
  probability_distribution?: Record<RadiologyDiagnosis, number>;
  ai_confidence_explanation?: string;
};

export type RadiologyStatus = {
  model_loaded: boolean;
  metadata: Record<string, unknown>;
};
