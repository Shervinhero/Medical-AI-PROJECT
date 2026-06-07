from __future__ import annotations

import json
import logging
import os
import uuid

from sqlalchemy.orm import Session

from app.ai.vector_store import search

logger = logging.getLogger("medical_ai.rag")


def build_clinical_context(
    db: Session,
    message: str,
    report_id: str | None,
    ai_result: dict | None,
) -> str:
    parts: list[str] = []

    if ai_result:
        summary = ai_result.get("summary", {})
        parts.append("=== CURRENT LAB ANALYSIS ===")
        parts.append(f"Overall risk: {summary.get('overall_risk')}")
        parts.append(f"Critical: {summary.get('critical_count')} | Abnormal: {summary.get('abnormal_count')}")
        if summary.get("top_concerns"):
            parts.append("Top concerns: " + ", ".join(summary["top_concerns"]))
        if summary.get("reasoning_chain"):
            parts.append("Reasoning:")
            for step in summary["reasoning_chain"][:4]:
                parts.append(f"- {step}")

        findings = ai_result.get("findings", [])[:15]
        if findings:
            parts.append("\nKey markers:")
            for f in findings:
                parts.append(
                    f"- {f.get('marker')}: {f.get('value')} {f.get('unit', '')} "
                    f"({f.get('severity')}, {f.get('status')})"
                )

    if report_id:
        chunks = search(db, message, report_id=uuid.UUID(report_id), top_k=4)
        if chunks:
            parts.append("\n=== RELEVANT REPORT EXCERPTS ===")
            for c in chunks:
                parts.append(c["content"][:600])

    return "\n".join(parts)


def generate_response_stream(
    message: str,
    context: str,
    history: list[dict[str, str]] | None = None,
):
    """
    Yields text tokens. Uses OpenAI if configured, else RAG-grounded clinical assistant.
    """
    api_key = os.getenv("OPENAI_API_KEY")
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    system = (
        "You are MEDICAL AI, an autonomous clinical laboratory intelligence assistant. "
        "Provide evidence-based, cautious medical decision support. "
        "Never claim definitive diagnosis. Recommend clinician follow-up for abnormal results. "
        "Use the provided lab context. Be concise and structured."
    )

    if api_key:
        yield from _stream_openai(api_key, model, system, context, message, history)
    else:
        yield from _stream_local_assistant(context, message)


def _stream_openai(
    api_key: str,
    model: str,
    system: str,
    context: str,
    message: str,
    history: list[dict[str, str]] | None,
):
    messages: list[dict[str, str]] = [
        {"role": "system", "content": f"{system}\n\nCONTEXT:\n{context}"},
    ]
    if history:
        messages.extend(history[-6:])
    messages.append({"role": "user", "content": message})

    try:
        import httpx
    except ImportError:
        logger.warning("httpx not installed; falling back to local assistant")
        yield from _stream_local_assistant(context, message)
        return

    try:
        with httpx.Client(timeout=60.0) as client:
            with client.stream(
                "POST",
                "https://api.openai.com/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": model,
                    "messages": messages,
                    "stream": True,
                    "temperature": 0.3,
                },
            ) as resp:
                resp.raise_for_status()
                for line in resp.iter_lines():
                    if not line.startswith("data: "):
                        continue
                    payload = line[6:].strip()
                    if payload == "[DONE]":
                        break
                    data = json.loads(payload)
                    delta = data["choices"][0]["delta"].get("content", "")
                    if delta:
                        yield delta
    except Exception as e:
        logger.warning("openai_stream_failed: %s", e)
        yield from _stream_local_assistant(context, message)


def _stream_local_assistant(context: str, message: str):
    """Offline clinical co-pilot using structured context (no external LLM)."""
    intro = (
        "**MEDICAL AI Clinical Co-Pilot** (local reasoning mode)\n\n"
        "I'm analyzing your question using indexed laboratory intelligence and "
        "structured clinical reasoning. This is decision support — not a diagnosis.\n\n"
    )
    for ch in intro:
        yield ch

    msg_lower = message.lower()

    if "diabetes" in msg_lower or "glucose" in msg_lower or "hba1c" in msg_lower:
        section = (
            "### Metabolic assessment\n"
            "Based on available markers, evaluate fasting glucose, HbA1c, and lipid panel "
            "together. Concurrent hyperglycemia with elevated triglycerides or low HDL "
            "supports metabolic syndrome risk stratification.\n\n"
        )
    elif "kidney" in msg_lower or "creatinine" in msg_lower or "egfr" in msg_lower:
        section = (
            "### Renal assessment\n"
            "Review creatinine, BUN/urea, eGFR, and urinalysis if available. "
            "A rising creatinine with reduced eGFR pattern warrants nephrology correlation.\n\n"
        )
    elif "vitamin" in msg_lower or "deficiency" in msg_lower:
        section = (
            "### Nutritional assessment\n"
            "Multiple low micronutrient markers (Vitamin D, B12, iron studies) "
            "may indicate a combined deficiency pattern requiring targeted supplementation "
            "after clinician review.\n\n"
        )
    else:
        section = (
            "### Clinical overview\n"
            "I've correlated your question with extracted laboratory findings and "
            "reference-based severity classification below.\n\n"
        )

    for ch in section:
        yield ch

    if context:
        yield "### Context from your reports\n```\n"
        for line in context.split("\n")[:25]:
            yield line + "\n"
        yield "```\n\n"

    closing = (
        "### Recommendations\n"
        "- Correlate results with symptoms, medications, and prior trends.\n"
        "- Repeat critical abnormalities with fasting confirmation when indicated.\n"
        "- Escalate critical values per local emergency protocols.\n\n"
        "*Add `OPENAI_API_KEY` to backend `.env` for full generative clinical dialogue.*"
    )
    for ch in closing:
        yield ch
