from __future__ import annotations

import logging

from app.ai.ner_extractor import ENABLE_ML_NER, extract_entities, merge_ner_with_findings
from app.nlp.clinical_reasoning import (
    analyze_organ_systems,
    build_category_summary,
    build_reasoning_chain,
    compute_global_confidence,
    detect_emergency_flags,
)
from app.nlp.disease_detector import detect_possible_conditions, possible_condition_for_marker
from app.nlp.lab_parser import parse_lab_markers
from app.nlp.marker_aliases import alias_count
from app.nlp.medical_ranges import get_reference, supported_markers
from app.nlp.recommendation_engine import recommendation
from app.nlp.severity_engine import classify

logger = logging.getLogger("medical_ai.nlp")


def interpret_labs(filename: str, extracted_text: str) -> dict:
    """
    Universal clinical laboratory interpretation pipeline.
    OCR-robust extraction → normalization → severity → syndromic reasoning.
    """
    logger.info("interpret_start filename=%s text_len=%s", filename, len(extracted_text))

    if len(extracted_text.strip()) < 20:
        logger.warning("interpret_sparse_text filename=%s", filename)

    parsed = parse_lab_markers(extracted_text)
    logger.info(
        "markers_parsed count=%s markers=%s",
        len(parsed),
        [p.marker for p in parsed],
    )

    findings: list[dict] = []
    abnormal_count = 0
    critical_count = 0

    for pm in parsed:
        ref = get_reference(pm.marker)
        if not ref:
            continue
        sev = classify(pm.value, ref)
        if sev.severity != "Normal":
            abnormal_count += 1
        if sev.severity == "Critical":
            critical_count += 1

        findings.append(
            {
                "marker": pm.marker,
                "value": pm.value,
                "unit": pm.unit or ref.unit,
                "status": sev.status,
                "severity": sev.severity,
                "possible_condition": possible_condition_for_marker(
                    pm.marker, pm.value, sev.status
                ),
                "recommendation": recommendation(
                    pm.marker, pm.value, sev.status, sev.severity
                ),
                "reference_range": ref.reference,
                "confidence": round(pm.confidence, 2),
                "match_method": pm.match_method,
                "category": pm.category or "General Laboratory",
            }
        )

    entities = extract_entities(extracted_text)
    findings = merge_ner_with_findings(findings, entities)
    logger.info("ner_entities count=%s", len(entities))

    top_concerns = detect_possible_conditions(findings)
    reasoning_chain = build_reasoning_chain(findings)
    organ_systems = analyze_organ_systems(findings)
    categories = build_category_summary(findings)
    emergency_flags = detect_emergency_flags(findings)
    global_confidence = compute_global_confidence(findings)

    overall_risk = (
        "Critical"
        if critical_count > 0 or emergency_flags
        else "High"
        if abnormal_count >= 6
        else "Moderate"
        if abnormal_count >= 3
        else "Normal"
    )

    summary = {
        "overall_risk": overall_risk,
        "abnormal_count": abnormal_count,
        "critical_count": critical_count,
        "top_concerns": top_concerns[:5],
        "supported_markers": len(supported_markers()),
        "alias_variations": alias_count(),
        "markers_detected": len(findings),
        "confidence": global_confidence,
        "reasoning_chain": reasoning_chain,
        "emergency_flags": emergency_flags,
        "engine_version": "universal_nlp_v3",
        "ml_ner_enabled": ENABLE_ML_NER,
    }

    result = {
        "filename": filename,
        "summary": summary,
        "findings": findings,
        "organ_systems": organ_systems,
        "categories": categories,
    }

    logger.info(
        "interpret_done filename=%s abnormal=%s critical=%s confidence=%s",
        filename,
        abnormal_count,
        critical_count,
        global_confidence,
    )
    return result
