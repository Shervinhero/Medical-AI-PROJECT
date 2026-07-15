import { authHeaders } from "@/lib/auth";
import { API_BASE_URL } from "@/lib/constants";
import { ApiError, parseJsonSafe } from "@/lib/api";
import type {
  RadiologyStatus,
  RadiologyStudySummary,
  RadiologyUploadResponse,
} from "@/types/radiology";

export async function fetchRadiologyStatus(): Promise<RadiologyStatus> {
  const res = await fetch(`${API_BASE_URL}/radiology/status`, {
    cache: "no-store",
  });
  if (!res.ok) throw new ApiError("Failed to load radiology status", res.status);
  return res.json() as Promise<RadiologyStatus>;
}

export async function uploadRadiologyImage(file: File): Promise<RadiologyUploadResponse> {
  const form = new FormData();
  form.append("file", file);

  let res: Response;
  try {
    res = await fetch(`${API_BASE_URL}/radiology/upload`, {
      method: "POST",
      headers: authHeaders(),
      body: form,
    });
  } catch {
    throw new ApiError(
      "Could not reach the API. Ensure the backend is running on port 8000.",
      0,
    );
  }

  const body = await parseJsonSafe(res);
  if (!res.ok) {
    const detail =
      typeof body?.detail === "string" ? body.detail : "Radiology upload failed";
    throw new ApiError(detail, res.status);
  }
  return body as RadiologyUploadResponse;
}

export async function fetchRadiologyStudies(): Promise<RadiologyStudySummary[]> {
  const res = await fetch(`${API_BASE_URL}/radiology/studies`, {
    cache: "no-store",
    headers: authHeaders(),
  });
  if (!res.ok) throw new ApiError("Failed to load radiology studies", res.status);
  return res.json() as Promise<RadiologyStudySummary[]>;
}

export async function fetchRadiologyStudy(id: string) {
  const res = await fetch(`${API_BASE_URL}/radiology/studies/${id}`, {
    cache: "no-store",
    headers: authHeaders(),
  });
  if (!res.ok) throw new ApiError("Study not found", res.status);
  return res.json();
}

export function radiologyHeatmapUrl(studyId: string): string {
  return `${API_BASE_URL}/radiology/studies/${studyId}/heatmap`;
}

/**
 * The heatmap endpoint is auth-protected and ownership-scoped, so a plain
 * <img src> (which cannot send an Authorization header) would 404. Fetch the
 * image as a blob with the bearer token and return an object URL instead.
 * The caller is responsible for URL.revokeObjectURL() when done.
 */
export async function fetchRadiologyHeatmapObjectUrl(
  studyId: string,
): Promise<string> {
  const res = await fetch(radiologyHeatmapUrl(studyId), {
    cache: "no-store",
    headers: authHeaders(),
  });
  if (!res.ok) throw new ApiError("Heatmap not found", res.status);
  const blob = await res.blob();
  return URL.createObjectURL(blob);
}
