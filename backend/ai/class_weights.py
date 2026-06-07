from __future__ import annotations

import logging

import torch
from torch.utils.data import Dataset

logger = logging.getLogger("medical_ai.radiology.class_weights")


def compute_class_weights(dataset: Dataset, num_classes: int) -> torch.Tensor:
    """
    Inverse-frequency weights for CrossEntropyLoss.

    Why weighted loss (not WeightedRandomSampler):
    - Preserves natural batch diversity and stable validation metrics
    - Standard approach for medical imaging with moderate imbalance
    - Avoids overfitting from repeated minority samples in every epoch
    - Simpler reproducibility and alignment with weighted loss on val set
    """
    counts = [0] * num_classes
    for _, label in dataset:
        counts[int(label)] += 1

    total = sum(counts)
    weights = []
    for c in counts:
        if c == 0:
            weights.append(0.0)
        else:
            weights.append(total / (num_classes * c))

    w = torch.tensor(weights, dtype=torch.float32)
    logger.info(
        "class_weights counts=%s weights=%s",
        counts,
        [round(x, 4) for x in w.tolist()],
    )
    return w
