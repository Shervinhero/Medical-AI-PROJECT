from __future__ import annotations

"""
ClinicalBERT / BioBERT preprocessing pipeline.

Expected dataset layout:
  datasets/
    labeled_reports/
      report_001.txt
      report_001.labels.json   # [{marker, value, span_start, span_end}, ...]
"""

import json
from pathlib import Path


def load_labeled_pair(text_path: Path, label_path: Path) -> dict:
    text = text_path.read_text(encoding="utf-8")
    labels = json.loads(label_path.read_text(encoding="utf-8"))
    return {"text": text, "labels": labels}


def tokenize_for_bert(text: str, max_length: int = 512) -> dict:
    try:
        from transformers import AutoTokenizer

        model = "emilyalsentzer/Bio_ClinicalBERT"
        tok = AutoTokenizer.from_pretrained(model)
        return tok(text, truncation=True, max_length=max_length, return_tensors="pt")
    except ImportError:
        return {"error": "install transformers: pip install transformers torch"}


def main() -> None:
    root = Path(__file__).resolve().parents[1] / "datasets" / "labeled_reports"
    if not root.exists():
        print(f"Create labeled data at {root}")
        return
    pairs = list(root.glob("*.txt"))
    print(f"Found {len(pairs)} report files for preprocessing.")


if __name__ == "__main__":
    main()
