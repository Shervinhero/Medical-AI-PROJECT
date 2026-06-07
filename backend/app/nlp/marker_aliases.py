from __future__ import annotations

import re
from functools import lru_cache

"""
Universal laboratory marker alias registry.
Maps 500+ naming variations → canonical marker keys (aligned with medical_ranges.RANGES).
"""

# fmt: off
MARKER_ALIASES: dict[str, list[str]] = {
    "FBS": [
        "FBS", "F.B.S", "F B S", "Fasting Blood Sugar", "Fasting Blood Glucose",
        "Fasting Glucose", "Fasting Plasma Glucose", "FPG", "F.P.G", "Glu-Fasting",
        "Glucose Fasting", "Glucose (Fasting)", "Blood Glucose Fasting", "F. Blood Sugar",
        "Fasting Bld Sugar", "Fasting BS", "Plasma Glucose Fasting", "GLU FASTING",
        "GLUCOSE FASTING", "FASTING GLU", "FASTING GLUCOSE", "صيام سكر", "سكر صائم",
    ],
    "RBS": [
        "RBS", "R.B.S", "Random Blood Sugar", "Random Glucose", "Random Blood Glucose",
        "Casual Glucose", "Non-Fasting Glucose", "RBG", "Random BS", "GLUCOSE RANDOM",
        "RANDOM GLU", "سكر عشوائي",
    ],
    "PPBS": [
        "PPBS", "P.P.B.S", "Post Prandial", "Postprandial", "Post-Prandial Glucose",
        "2hr PP", "2 hr PP", "2-Hour PP", "2 Hour Post Prandial", "PP Blood Sugar",
        "Post Meal Glucose", "PBG", "PP Glucose", "2h PG", "سكر فاطر",
    ],
    "HbA1c": [
        "HbA1c", "Hb A1c", "Hb-A1c", "HBA1C", "HBA1C", "A1C", "A1c", "A 1 C",
        "Glycated Hemoglobin", "Glycated Haemoglobin", "Glyco Hb", "Glycohemoglobin",
        "Hemoglobin A1c", "Haemoglobin A1c", "Hb A1C", "Glycosylated Hemoglobin",
        "GHb", "G Hb", "Hgb A1c", "GLYCATED HB",
    ],
    "LDL": [
        "LDL", "L.D.L", "LDL-C", "LDL C", "LDL Cholesterol", "LDL-Chol",
        "Low Density Lipoprotein", "LDL-Colesterol", "LDL COL", "LDL-CHOLESTEROL",
    ],
    "HDL": [
        "HDL", "H.D.L", "HDL-C", "HDL C", "HDL Cholesterol", "High Density Lipoprotein",
        "HDL-Chol", "HDL COL",
    ],
    "VLDL": ["VLDL", "V.L.D.L", "VLDL Cholesterol", "Very Low Density Lipoprotein"],
    "Triglyceride": [
        "Triglyceride", "Triglycerides", "TG", "T.G", "TRIG", "TRIGLYCERIDE",
        "TRIGLYCERIDES", "Serum Triglyceride", "Tri Glyceride",
    ],
    "Total Cholesterol": [
        "Total Cholesterol", "Cholesterol Total", "CHOL", "CHOL TOTAL", "TC",
        "Serum Cholesterol", "Total CHOL", "Cholesterol", "TOTAL CHOLESTEROL",
    ],
    "Non-HDL Cholesterol": [
        "Non-HDL", "Non HDL", "Non-HDL Cholesterol", "Non HDL Cholesterol", "NON HDL",
    ],
    "WBC": [
        "WBC", "W.B.C", "White Blood Cells", "White Blood Cell", "Leukocytes",
        "Leukocyte Count", "Total WBC", "WBC Count", "WHITE CELL COUNT",
    ],
    "Hemoglobin": [
        "Hemoglobin", "Haemoglobin", "Hb", "HGB", "H.G.B", "Hemoglobine",
        "HEMOGLOBIN", "HB", "Hgb",
    ],
    "RBC": [
        "RBC", "R.B.C", "Red Blood Cells", "Red Blood Cell", "Erythrocytes",
        "Erythrocyte Count", "RBC Count",
    ],
    "Hematocrit": ["Hematocrit", "Haematocrit", "HCT", "H.C.T", "PCV", "Packed Cell Volume"],
    "Platelet Count": [
        "Platelet", "Platelets", "PLT", "P.L.T", "Platelet Count", "Platelets Count",
        "Thrombocytes", "PLATELET",
    ],
    "Creatinine": [
        "Creatinine", "Creat", "CREA", "Cr", "Crea", "Serum Creatinine", "S. Creatinine",
        "CREATININE", "CREAT", "كراتينين",
    ],
    "Urea": ["Urea", "Blood Urea", "Serum Urea", "UREA", "BUN equivalent urea"],
    "BUN": ["BUN", "B.U.N", "Blood Urea Nitrogen", "Urea Nitrogen"],
    "Uric Acid": ["Uric Acid", "Urate", "Serum Uric Acid", "URIC ACID", "UA"],
    "eGFR": [
        "eGFR", "eGFR", "EGFR", "GFR", "Glomerular Filtration Rate",
        "Estimated GFR", "Est GFR",
    ],
    "Sodium": ["Sodium", "Na", "Na+", "Serum Sodium", "SODIUM", "NA"],
    "Potassium": ["Potassium", "K", "K+", "Serum Potassium", "POTASSIUM"],
    "Chloride": ["Chloride", "Cl", "Cl-", "Serum Chloride", "CHLORIDE"],
    "Calcium": ["Calcium", "Ca", "Serum Calcium", "CALCIUM", "CA"],
    "Magnesium": ["Magnesium", "Mg", "Serum Magnesium", "MAGNESIUM"],
    "Phosphorus": ["Phosphorus", "Phosphate", "PO4", "P04", "Inorganic Phosphorus"],
    "ALT": [
        "ALT", "A.L.T", "SGPT", "Alanine Aminotransferase", "Alanine Transaminase",
        "GPT", "S.G.P.T", "SERUM ALT",
    ],
    "AST": [
        "AST", "A.S.T", "SGOT", "Aspartate Aminotransferase", "Aspartate Transaminase",
        "GOT", "S.G.O.T", "SERUM AST",
    ],
    "ALP": [
        "ALP", "A.L.P", "Alkaline Phosphatase", "Alk Phos", "ALK PHOS", "ALKP",
    ],
    "GGT": [
        "GGT", "G.G.T", "Gamma GT", "Gamma-GT", "Gamma Glutamyl Transferase",
        "GGTP", "γ-GT",
    ],
    "Total Bilirubin": [
        "Total Bilirubin", "Bilirubin Total", "T Bilirubin", "TBIL", "T.Bili",
        "Bilirubin", "TOTAL BILIRUBIN",
    ],
    "Direct Bilirubin": [
        "Direct Bilirubin", "Bilirubin Direct", "Conjugated Bilirubin", "DBIL",
    ],
    "Albumin": ["Albumin", "Serum Albumin", "ALBUMIN", "ALB"],
    "Total Protein": ["Total Protein", "Protein Total", "Serum Total Protein", "TP"],
    "TSH": [
        "TSH", "T.S.H", "Thyroid Stimulating Hormone", "Thyrotropin",
        "Thyroid Stim Hormone", "SERUM TSH",
    ],
    "Free T4": [
        "Free T4", "FT4", "F T4", "Free Thyroxine", "T4 Free", "FREE T4",
    ],
    "Free T3": ["Free T3", "FT3", "F T3", "Free Triiodothyronine", "T3 Free"],
    "T3": ["T3", "Triiodothyronine", "Total T3", "T 3"],
    "T4": ["T4", "Thyroxine", "Total T4", "T 4"],
    "Vitamin D": [
        "Vitamin D", "Vit D", "Vit. D", "Vit-D", "Vitamin D3", "Vit D3",
        "25-OH Vitamin D", "25 OH Vitamin D", "25-Hydroxy Vitamin D",
        "25 Hydroxyvitamin D", "25(OH)D", "25-OHD", "Calcidiol", "VITAMIN D",
        "VIT D", "25(OH) D",
    ],
    "Vitamin B12": [
        "Vitamin B12", "Vit B12", "Vit. B12", "B12", "B-12", "Cobalamin",
        "Cyanocobalamin", "VITAMIN B12", "VIT B12",
    ],
    "Folate": ["Folate", "Folic Acid", "Vitamin B9", "Serum Folate", "FOLATE"],
    "Ferritin": ["Ferritin", "Serum Ferritin", "FERRITIN"],
    "Iron": ["Iron", "Serum Iron", "Fe", "IRON", "S. Iron"],
    "TIBC": ["TIBC", "Total Iron Binding Capacity", "Iron Binding Capacity"],
    "Transferrin Saturation": [
        "Transferrin Saturation", "TSAT", "Iron Saturation", "% Saturation",
        "Transferrin Sat", "Iron % Saturation",
    ],
    "Homocysteine": [
        "Homocysteine", "Homocystein", "Hcy", "HCY", "Homo Cysteine",
        "HOMOCYSTEINE",
    ],
    "hsCRP": ["hsCRP", "hs-CRP", "hs CRP", "High Sensitivity CRP", "HSCRP"],
    "CRP": ["CRP", "C-Reactive Protein", "C Reactive Protein", "C.R.P"],
    "D-Dimer": ["D-Dimer", "D Dimer", "DDimer", "D-DIMER", "D DIMER"],
    "PSA": ["PSA", "P.S.A", "Prostate Specific Antigen", "Prostatic Specific Ag"],
    "MCV": ["MCV", "Mean Corpuscular Volume", "M.C.V"],
    "MCH": ["MCH", "Mean Corpuscular Hemoglobin"],
    "MCHC": ["MCHC", "Mean Corpuscular Hb Concentration"],
    "RDW": ["RDW", "Red Cell Distribution Width"],
    "Neutrophils": ["Neutrophils", "Neutrophil", "Neut %", "NEUT", "Segs", "NEUTPC"],
    "Lymphocytes": ["Lymphocytes", "Lymphocyte", "Lymph %", "LYMPH", "LYMPPC"],
    "Monocytes": ["Monocytes", "Monocyte", "MONO", "MONOPC"],
    "Eosinophils": ["Eosinophils", "Eosinophil", "EOS", "EOPC"],
    "Basophils": ["Basophils", "Basophil", "BASO", "BASOPC"],
    "Neutrophils Abs": ["NEUTAB", "Neutrophils Absolute", "Abs Neutrophils"],
    "Lymphocytes Abs": ["LYMPAB", "Lymphocytes Absolute"],
    "Monocytes Abs": ["MONOAB", "Monocytes Absolute"],
    "Eosinophils Abs": ["EOAB", "Eosinophils Absolute"],
    "Basophils Abs": ["BASOAB", "Basophils Absolute"],
    "HBsAg": ["HBsAg", "HBs-Ag", "Hepatitis B Surface Antigen", "HBSAG"],
    "HCV": ["HCV", "HCV Antibody", "Anti-HCV", "HCV Ab", "HCVAK"],
    "Hepatitis B Surface Ab": ["Anti-HBs", "HBs Ab", "HBs-AK", "HBSAB"],
    "ESR": ["ESR", "Erythrocyte Sedimentation Rate", "Sed Rate"],
    "Insulin": ["Insulin", "Fasting Insulin", "Serum Insulin", "INSULIN"],
    "ApoA1": ["ApoA1", "Apo A1", "Apolipoprotein A1", "Apo A-I"],
    "ApoB": ["ApoB", "Apo B", "Apolipoprotein B", "Apo B-100"],
    "Lipoprotein(a)": ["Lipoprotein(a)", "Lp(a)", "LPA", "Lp a"],
    "Anti-TPO": ["Anti-TPO", "Anti TPO", "TPO Antibody", "Thyroid Peroxidase Ab"],
    "CA 125": ["CA 125", "CA-125", "CA125", "Cancer Antigen 125"],
    "CA 19-9": ["CA 19-9", "CA19-9", "CA 19.9"],
    "AFP": ["AFP", "Alpha Fetoprotein", "Alpha-Fetoprotein"],
    "CEA": ["CEA", "Carcinoembryonic Antigen"],
    "RF": ["RF", "Rheumatoid Factor"],
    "Anti-CCP": ["Anti-CCP", "Anti CCP", "CCP Antibody"],
    "Prolactin": ["Prolactin", "PRL", "Serum Prolactin"],
    "Cortisol": ["Cortisol", "Serum Cortisol", "AM Cortisol"],
    "Testosterone": ["Testosterone", "Total Testosterone", "Serum Testosterone"],
    "Microalbumin": ["Microalbumin", "Micro Albumin", "Urine Microalbumin"],
    "Specific Gravity": ["Specific Gravity", "Sp Gr", "SG", "Ur SG"],
    "Urine Glucose": ["Urine Glucose", "Glucose Urine", "Urine Sugar"],
    "Urine Ketone": ["Urine Ketone", "Ketones Urine", "Urine Ketones"],
}
# fmt: on


def _normalize_alias_key(s: str) -> str:
    s = s.lower().strip()
    s = re.sub(r"[^\w\s%().\-/+]", " ", s, flags=re.UNICODE)
    s = re.sub(r"\s+", " ", s)
    return s.strip()


@lru_cache(maxsize=1)
def build_alias_index() -> dict[str, str]:
    """alias_normalized -> canonical marker (English + German + codes)."""
    from app.nlp.german_aliases import GERMAN_LAB_CODES, GERMAN_MARKER_ALIASES

    index: dict[str, str] = {}
    merged: dict[str, list[str]] = dict(MARKER_ALIASES)
    for canonical, aliases in GERMAN_MARKER_ALIASES.items():
        merged.setdefault(canonical, []).extend(aliases)

    for canonical, aliases in merged.items():
        for alias in aliases:
            key = _normalize_alias_key(alias)
            if key and key not in index:
                index[key] = canonical
        key = _normalize_alias_key(canonical)
        if key:
            index[key] = canonical

    for code, canonical in GERMAN_LAB_CODES.items():
        index[_normalize_alias_key(code)] = canonical

    return index


def alias_count() -> int:
    return len(build_alias_index())


def resolve_canonical(alias_text: str) -> str | None:
    return build_alias_index().get(_normalize_alias_key(alias_text))


def all_canonical_markers() -> list[str]:
    return sorted(MARKER_ALIASES.keys())
