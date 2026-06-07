from __future__ import annotations

"""
Evaluate marker extraction / NER against labeled test set.
"""

from pathlib import Path


def main() -> None:
    test_dir = Path(__file__).resolve().parents[1] / "datasets" / "test"
    if not test_dir.exists():
        print(f"Add test set at {test_dir}")
        return
    print("Metrics: precision, recall, F1 per marker, syndrome detection F1")
    print("Run after training/train.py produces a checkpoint.")


if __name__ == "__main__":
    main()
