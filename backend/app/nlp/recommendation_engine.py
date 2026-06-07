from __future__ import annotations


def recommendation(marker: str, value: float | None, status: str, severity: str) -> str | None:
    if status == "Normal" or value is None:
        return None

    if marker in {"FBS", "HbA1c"}:
        return (
            "Discuss fasting glucose/HbA1c with a clinician. Consider lifestyle optimization "
            "(dietary carbohydrate quality, weight management, physical activity) and repeat testing."
        )
    if marker in {"RBS", "PPBS"}:
        return (
            "Consider repeat glucose testing (fasting and/or 2-hour postprandial) and clinician review, "
            "especially if symptomatic."
        )
    if marker in {"LDL", "HDL", "Triglyceride"}:
        return (
            "Consider lipid panel follow-up. Optimize diet (reduce trans/saturated fats), "
            "increase physical activity, and discuss cardiovascular risk assessment with a clinician."
        )
    if marker in {"Total Cholesterol", "Non-HDL Cholesterol", "ApoB", "Lipoprotein(a)"}:
        return (
            "Consider cardiovascular risk stratification (BP, smoking, diabetes) and clinician review; "
            "lifestyle and medication decisions depend on overall risk profile."
        )
    if marker in {"ALT", "AST"}:
        return (
            "Consider liver function follow-up. Review medications/alcohol intake and discuss "
            "repeat testing with a clinician."
        )
    if marker in {"ALP", "GGT", "Total Bilirubin", "Direct Bilirubin"}:
        return (
            "Consider cholestasis/hepatobiliary evaluation with a clinician, especially if symptoms exist "
            "(jaundice, dark urine, pale stools)."
        )
    if marker in {"Vitamin D", "Vitamin B12"}:
        return (
            "Discuss supplementation and underlying causes with a clinician, and consider rechecking levels."
        )
    if marker in {"Folate", "Zinc", "Copper"}:
        return "Discuss nutritional assessment and targeted supplementation with a clinician if indicated."
    if marker in {"TSH"}:
        return "Consider thyroid panel follow-up (Free T4/Free T3) and clinician review."
    if marker in {"Free T4", "Free T3", "T3", "T4", "Anti-TPO"}:
        return "Discuss thyroid function interpretation with a clinician; consider autoimmune thyroiditis evaluation if relevant."
    if marker in {"Creatinine"}:
        return (
            "Consider renal function follow-up (eGFR, urinalysis) and ensure hydration; discuss with a clinician."
        )
    if marker in {"BUN", "Urea", "Uric Acid", "eGFR", "Microalbumin", "Urine Protein"}:
        return "Consider kidney/metabolic evaluation with clinician review; repeat testing and urinalysis may be indicated."
    if marker in {"Sodium", "Potassium", "Chloride", "Calcium", "Magnesium", "Phosphorus"}:
        if severity in {"High", "Critical"}:
            return "Electrolyte abnormality can be clinically significant. Prompt clinician review recommended."
        return "Consider repeat electrolyte testing and clinician review in clinical context."
    if marker == "WBC":
        return (
            "Interpret WBC in clinical context (infection/inflammation). Consider repeat testing if advised."
        )
    if marker == "Hemoglobin":
        return (
            "Discuss anemia or polycythemia risk with a clinician. Consider iron studies and repeat CBC."
        )
    if marker == "Homocysteine":
        return (
            "Discuss cardiovascular and nutritional risk factors (folate/B vitamins) with a clinician."
        )
    if marker in {"hsCRP", "CRP", "D-Dimer"}:
        if marker == "D-Dimer" and severity in {"High", "Critical"}:
            return "D-dimer elevation requires clinical correlation; urgent evaluation may be needed depending on symptoms/risk."
        return "Inflammatory marker elevation requires clinical context; discuss with a clinician."
    if marker in {"PSA", "CA 125", "CA 19-9", "AFP", "CEA"}:
        return "Tumor markers require careful interpretation. Discuss with a clinician and correlate with imaging/clinical findings."
    if marker in {"HIV", "HBsAg", "HCV", "Dengue", "Malaria"}:
        return "Qualitative infectious results should be confirmed and managed by a clinician according to guidelines."
    if marker in {"Protein", "Nitrite", "Pus Cells", "RBC in urine"}:
        return "Urinalysis abnormalities can suggest infection or renal pathology; consider repeat test and clinician review."

    if severity in {"High", "Critical"}:
        return "Abnormal result detected. Clinician review recommended."
    return "Mild abnormality detected. Consider clinician follow-up."
