import { authHeaders } from "@/lib/auth";
import { API_BASE_URL } from "@/lib/constants";
import type { ReportRecord, UploadResponse } from "@/types/medical";

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

export async function parseJsonSafe(res: Response) {
  const text = await res.text();
  if (!text) return null;
  try {
    return JSON.parse(text);
  } catch {
    return null;
  }
}

function formatApiDetail(detail: unknown, fallback: string): string {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail
      .map((d) => (typeof d === "object" && d && "msg" in d ? String(d.msg) : ""))
      .filter(Boolean)
      .join(", ") || fallback;
  }
  return fallback;
}

export async function uploadReport(file: File): Promise<UploadResponse> {
  const form = new FormData();
  form.append("file", file);

  let res: Response;
  try {
    res = await fetch(`${API_BASE_URL}/upload-report`, {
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
    throw new ApiError(formatApiDetail(body?.detail, "Upload failed"), res.status);
  }
  if (!body || typeof body !== "object") {
    throw new ApiError("Invalid response from server", res.status);
  }
  const payload = body as UploadResponse & { success?: boolean; id?: string };
  if (!payload.id) {
    throw new ApiError("Upload response missing report id", res.status);
  }
  if (!Array.isArray(payload.findings)) {
    throw new ApiError("Upload response missing analysis results", res.status);
  }
  return payload;
}

export async function fetchReports(): Promise<ReportRecord[]> {
  const res = await fetch(`${API_BASE_URL}/reports`, {
    cache: "no-store",
    headers: authHeaders(),
  });
  if (!res.ok) {
    const body = await parseJsonSafe(res);
    throw new ApiError(body?.detail ?? "Failed to load reports", res.status);
  }
  return (await res.json()) as ReportRecord[];
}

export async function chatOnce(
  message: string,
  reportId?: string | null,
  history?: { role: string; content: string }[],
): Promise<string> {
  const res = await fetch(`${API_BASE_URL}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...authHeaders() },
    body: JSON.stringify({
      message,
      report_id: reportId ?? null,
      history: history ?? [],
    }),
  });
  if (!res.ok) {
    const body = await parseJsonSafe(res);
    throw new ApiError(body?.detail ?? "Chat failed", res.status);
  }
  const data = await res.json();
  return data.response as string;
}

export async function chatStream(
  message: string,
  reportId: string | null | undefined,
  history: { role: string; content: string }[],
  onToken: (token: string) => void,
  onDone?: () => void,
  onError?: (err: string) => void,
): Promise<void> {
  const res = await fetch(`${API_BASE_URL}/chat/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...authHeaders() },
    body: JSON.stringify({
      message,
      report_id: reportId ?? null,
      history,
    }),
  });

  if (!res.ok || !res.body) {
    const body = await parseJsonSafe(res);
    onError?.(body?.detail ?? "Stream failed");
    return;
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    const lines = buffer.split("\n");
    buffer = lines.pop() ?? "";

    for (const line of lines) {
      if (!line.startsWith("data: ")) continue;
      try {
        const payload = JSON.parse(line.slice(6));
        if (payload.token) onToken(payload.token);
        if (payload.done) onDone?.();
        if (payload.error) onError?.(payload.error);
      } catch {
        /* ignore partial JSON */
      }
    }
  }
  onDone?.();
}
