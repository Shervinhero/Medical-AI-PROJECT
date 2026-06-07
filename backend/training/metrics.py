from __future__ import annotations

from dataclasses import dataclass


@dataclass
class MarkerMetrics:
    true_positives: int = 0
    false_positives: int = 0
    false_negatives: int = 0

    @property
    def precision(self) -> float:
        denom = self.true_positives + self.false_positives
        return self.true_positives / denom if denom else 0.0

    @property
    def recall(self) -> float:
        denom = self.true_positives + self.false_negatives
        return self.true_positives / denom if denom else 0.0

    @property
    def f1(self) -> float:
        p, r = self.precision, self.recall
        return 2 * p * r / (p + r) if (p + r) else 0.0


def main() -> None:
    m = MarkerMetrics(true_positives=42, false_positives=5, false_negatives=8)
    print(f"Precision: {m.precision:.3f} Recall: {m.recall:.3f} F1: {m.f1:.3f}")


if __name__ == "__main__":
    main()
