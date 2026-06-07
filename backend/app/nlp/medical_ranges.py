from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Range:
    low: float | None
    high: float | None
    unit: str
    reference: str


RANGES: dict[str, Range] = {
    # 1) Diabetes & glucose metabolism
    "FBS": Range(70, 100, "mg/dL", "70-100 mg/dL"),
    "RBS": Range(None, 140, "mg/dL", "<140 mg/dL (random)"),
    "PPBS": Range(None, 140, "mg/dL", "<140 mg/dL (2-hr postprandial)"),
    "HbA1c": Range(4.0, 5.6, "%", "4.0-5.6 %"),
    "Mean Blood Glucose": Range(None, None, "mg/dL", "Derived"),
    "Insulin": Range(2, 25, "uIU/mL", "2-25 uIU/mL (fasting)"),
    "HOMA-IR": Range(None, 2.0, "", "<2.0 (approx)"),
    "C-Peptide": Range(0.5, 2.0, "ng/mL", "0.5-2.0 ng/mL (fasting, lab dependent)"),

    # 2) Lipid profile
    "Total Cholesterol": Range(None, 200, "mg/dL", "<200 mg/dL"),
    "LDL": Range(None, 100, "mg/dL", "<100 mg/dL"),
    "HDL": Range(40, None, "mg/dL", ">=40 mg/dL"),
    "VLDL": Range(None, 30, "mg/dL", "<=30 mg/dL"),
    "Triglyceride": Range(None, 150, "mg/dL", "<150 mg/dL"),
    "Non-HDL Cholesterol": Range(None, 130, "mg/dL", "<130 mg/dL"),
    "ApoA1": Range(110, 180, "mg/dL", "110-180 mg/dL (approx)"),
    "ApoB": Range(None, 90, "mg/dL", "<90 mg/dL (approx)"),
    "Lipoprotein(a)": Range(None, 50, "mg/dL", "<50 mg/dL (approx)"),

    # 3) CBC / hematology (selected common adult references; sex-specific exists in real labs)
    "Hemoglobin": Range(12.0, 17.5, "g/dL", "12.0-17.5 g/dL"),
    "RBC": Range(4.0, 6.0, "x10^6/uL", "4.0-6.0 x10^6/uL"),
    "Hematocrit": Range(36, 52, "%", "36-52 %"),
    "MCV": Range(80, 100, "fL", "80-100 fL"),
    "MCH": Range(27, 33, "pg", "27-33 pg"),
    "MCHC": Range(32, 36, "g/dL", "32-36 g/dL"),
    "RDW": Range(11.5, 14.5, "%", "11.5-14.5 %"),
    "WBC": Range(4.0, 11.0, "x10^3/uL", "4.0-11.0 x10^3/uL"),
    "Neutrophils": Range(40, 75, "%", "40-75 %"),
    "Lymphocytes": Range(20, 45, "%", "20-45 %"),
    "Monocytes": Range(2, 10, "%", "2-10 %"),
    "Eosinophils": Range(0, 6, "%", "0-6 %"),
    "Basophils": Range(0, 2, "%", "0-2 %"),
    # German/Swiss labs — absolute differential (G/l ≈ x10^9/L, same numeric scale)
    "Neutrophils Abs": Range(1.5, 7.7, "G/l", "1.5-7.7 G/l"),
    "Lymphocytes Abs": Range(1.0, 4.0, "G/l", "1.0-4.0 G/l"),
    "Monocytes Abs": Range(0.2, 1.0, "G/l", "0.2-1.0 G/l"),
    "Eosinophils Abs": Range(0.0, 0.5, "G/l", "0.0-0.5 G/l"),
    "Basophils Abs": Range(0.0, 0.2, "G/l", "0.0-0.2 G/l"),
    "Platelet Count": Range(150, 450, "x10^3/uL", "150-450 x10^3/uL"),
    "MPV": Range(7.5, 12.0, "fL", "7.5-12.0 fL"),
    "ESR": Range(None, 20, "mm/hr", "<=20 mm/hr (age/sex dependent)"),

    # 4) Iron studies
    "Iron": Range(60, 170, "ug/dL", "60-170 ug/dL"),
    "Ferritin": Range(15, 150, "ng/mL", "15-150 ng/mL (sex dependent)"),
    "TIBC": Range(250, 450, "ug/dL", "250-450 ug/dL"),
    "Transferrin Saturation": Range(20, 50, "%", "20-50 %"),
    "Transferrin": Range(200, 360, "mg/dL", "200-360 mg/dL"),

    # 5) Liver function
    "ALT": Range(None, 56, "U/L", "<=56 U/L"),
    "AST": Range(None, 40, "U/L", "<=40 U/L"),
    "ALP": Range(44, 147, "U/L", "44-147 U/L"),
    "GGT": Range(None, 60, "U/L", "<=60 U/L"),
    "Total Bilirubin": Range(0.2, 1.2, "mg/dL", "0.2-1.2 mg/dL"),
    "Direct Bilirubin": Range(0.0, 0.3, "mg/dL", "0.0-0.3 mg/dL"),
    "Indirect Bilirubin": Range(0.2, 0.9, "mg/dL", "0.2-0.9 mg/dL"),
    "Albumin": Range(3.5, 5.0, "g/dL", "3.5-5.0 g/dL"),
    "Globulin": Range(2.0, 3.5, "g/dL", "2.0-3.5 g/dL"),
    "A/G Ratio": Range(1.0, 2.2, "", "1.0-2.2"),
    "Total Protein": Range(6.0, 8.3, "g/dL", "6.0-8.3 g/dL"),

    # 6) Kidney function
    "Creatinine": Range(0.6, 1.3, "mg/dL", "0.6-1.3 mg/dL"),
    "Urea": Range(15, 45, "mg/dL", "15-45 mg/dL"),
    "BUN": Range(7, 20, "mg/dL", "7-20 mg/dL"),
    "Uric Acid": Range(3.5, 7.2, "mg/dL", "3.5-7.2 mg/dL"),
    "eGFR": Range(90, None, "mL/min/1.73m2", ">=90 mL/min/1.73m2"),
    "Microalbumin": Range(None, 30, "mg/L", "<30 mg/L (spot, lab dependent)"),
    "Urine Protein": Range(None, 150, "mg/day", "<150 mg/day"),

    # 7) Electrolytes
    "Sodium": Range(135, 145, "mmol/L", "135-145 mmol/L"),
    "Potassium": Range(3.5, 5.1, "mmol/L", "3.5-5.1 mmol/L"),
    "Chloride": Range(98, 107, "mmol/L", "98-107 mmol/L"),
    "Calcium": Range(8.6, 10.2, "mg/dL", "8.6-10.2 mg/dL"),
    "Magnesium": Range(1.7, 2.2, "mg/dL", "1.7-2.2 mg/dL"),
    "Phosphorus": Range(2.5, 4.5, "mg/dL", "2.5-4.5 mg/dL"),

    # 8) Thyroid
    "TSH": Range(0.4, 4.0, "mIU/L", "0.4-4.0 mIU/L"),
    "T3": Range(80, 200, "ng/dL", "80-200 ng/dL"),
    "T4": Range(5.0, 12.0, "ug/dL", "5.0-12.0 ug/dL"),
    "Free T3": Range(2.3, 4.2, "pg/mL", "2.3-4.2 pg/mL"),
    "Free T4": Range(0.8, 1.8, "ng/dL", "0.8-1.8 ng/dL"),
    "Anti-TPO": Range(None, 35, "IU/mL", "<35 IU/mL"),

    # 9) Vitamins & nutrition
    "Vitamin D": Range(30, 100, "ng/mL", "30-100 ng/mL"),
    "Vitamin B12": Range(200, 900, "pg/mL", "200-900 pg/mL"),
    "Folate": Range(3.0, 20.0, "ng/mL", "3.0-20.0 ng/mL"),
    "Zinc": Range(60, 120, "ug/dL", "60-120 ug/dL"),
    "Copper": Range(70, 140, "ug/dL", "70-140 ug/dL"),

    # 10) Cardiovascular risk / inflammation
    "Homocysteine": Range(None, 15, "umol/L", "<=15 umol/L"),
    "hsCRP": Range(None, 3.0, "mg/L", "<3.0 mg/L"),
    "CRP": Range(None, 5.0, "mg/L", "<5.0 mg/L"),
    "D-Dimer": Range(None, 0.5, "mg/L FEU", "<=0.5 mg/L FEU"),

    # 11) Hormones (approx)
    "Testosterone": Range(300, 1000, "ng/dL", "300-1000 ng/dL (male)"),
    "Free Testosterone": Range(5, 25, "ng/dL", "5-25 ng/dL (male, method dependent)"),
    "Estradiol": Range(None, None, "pg/mL", "Age/sex dependent"),
    "Progesterone": Range(None, None, "ng/mL", "Cycle dependent"),
    "LH": Range(1.0, 9.0, "IU/L", "1-9 IU/L (sex dependent)"),
    "FSH": Range(1.0, 12.0, "IU/L", "1-12 IU/L (sex dependent)"),
    "Prolactin": Range(4.0, 23.0, "ng/mL", "4-23 ng/mL (sex dependent)"),
    "Cortisol": Range(5.0, 25.0, "ug/dL", "5-25 ug/dL (AM, lab dependent)"),

    # 12) Tumor markers (screening thresholds vary)
    "PSA": Range(None, 4.0, "ng/mL", "<=4.0 ng/mL (age dependent)"),
    "CA 125": Range(None, 35.0, "U/mL", "<=35 U/mL"),
    "CA 19-9": Range(None, 37.0, "U/mL", "<=37 U/mL"),
    "AFP": Range(None, 10.0, "ng/mL", "<=10 ng/mL"),
    "CEA": Range(None, 5.0, "ng/mL", "<=5.0 ng/mL"),

    # 13) Immunology & allergy
    "IgE": Range(None, 100, "IU/mL", "<=100 IU/mL (age dependent)"),
    "ANA": Range(None, None, "", "Qualitative (negative/positive)"),
    "RF": Range(None, 14.0, "IU/mL", "<=14 IU/mL"),
    "Anti-CCP": Range(None, 20.0, "U/mL", "<=20 U/mL"),

    # 14) Infectious diseases (qualitative)
    "HIV": Range(None, None, "", "Qualitative (non-reactive/reactive)"),
    "HBsAg": Range(None, None, "", "Qualitative (non-reactive/reactive)"),
    "HCV": Range(None, None, "", "Qualitative (non-reactive/reactive)"),
    "Hepatitis B Surface Ab": Range(None, None, "", "Qualitative (non-reactive/reactive)"),
    "Dengue": Range(None, None, "", "Qualitative (negative/positive)"),
    "Malaria": Range(None, None, "", "Qualitative (negative/positive)"),

    # 15) Urine analysis (selected)
    "Urine Glucose": Range(None, 0, "", "Negative"),
    "Urine Ketone": Range(None, 0, "", "Negative"),
    "Specific Gravity": Range(1.005, 1.030, "", "1.005-1.030"),
    "pH": Range(5.0, 8.0, "", "5.0-8.0"),
    "Protein": Range(None, 0, "", "Negative/Trace"),
    "Nitrite": Range(None, 0, "", "Negative"),
    "Pus Cells": Range(None, 5, "/HPF", "<=5 /HPF"),
    "RBC in urine": Range(None, 3, "/HPF", "<=3 /HPF"),
}


def get_reference(marker: str) -> Range | None:
    return RANGES.get(marker)


def supported_markers() -> list[str]:
    return sorted(RANGES.keys())

