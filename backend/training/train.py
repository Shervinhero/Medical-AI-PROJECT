from __future__ import annotations

"""
Fine-tune ClinicalBERT for laboratory marker NER / classification.

Usage:
  ENABLE_ML_NER=true python training/train.py

Requires labeled dataset in datasets/labeled_reports/
"""

import os
from pathlib import Path


def main() -> None:
    model_name = os.getenv("CLINICAL_BERT_MODEL", "emilyalsentzer/Bio_ClinicalBERT")
    output_dir = Path(__file__).resolve().parents[1] / "models" / "clinicalbert-lab-ner"

    try:
        from transformers import AutoModelForTokenClassification, AutoTokenizer, Trainer, TrainingArguments
    except ImportError:
        print("Install: pip install transformers torch datasets")
        return

    print(f"Model base: {model_name}")
    print(f"Output: {output_dir}")
    print(
        "Training scaffold ready. Connect labeled_reports dataset and "
        "implement Dataset class for production fine-tuning."
    )

    tokenizer = AutoTokenizer.from_pretrained(model_name)
    _ = AutoModelForTokenClassification.from_pretrained(
        model_name, num_labels=10  # placeholder label space
    )
    print(f"Tokenizer vocab size: {tokenizer.vocab_size}")


if __name__ == "__main__":
    main()
