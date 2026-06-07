# Radiology 3-Class Upgrade — Implementation Report

**Date:** 2026-06-01  
**Classes:** NORMAL · PNEUMONIA · TUBERCULOSIS  
**Lab analysis:** Unchanged (no modifications to `/upload-report`, NLP, OCR, RAG, chat)

---

## Class imbalance approach

**Selected: Weighted `CrossEntropyLoss`** (not `WeightedRandomSampler`)

| Approach | Rationale |
|----------|-----------|
| **Weighted loss ✓** | Stable batches, reproducible metrics, standard for medical imaging; weights `[0.71, 0.70, 5.57]` for train counts 3790 / 3850 / 486 |
| Weighted sampler ✗ | Can overfit minority via repeated TB samples each epoch |

---

## Dataset integration (Task 1)

**Command:** `python -m ai.build_unified_dataset --clean`

| Split | NORMAL | PNEUMONIA | TUBERCULOSIS | Total |
|-------|--------|-----------|--------------|-------|
| train | 3790 | 3850 | 486 | 8126 |
| val | 533 | 8 | 105 | 646 |
| test | 756 | 387 | 106 | 1249 |

- **Total ingested:** 10,021 images (5,891 duplicates skipped via MD5)
- **Sources:** `chest_xray` (NORMAL + PNEUMONIA) + `tuberculosis/TB_Chest_Radiography_Database` (Normal → NORMAL, Tuberculosis → TUBERCULOSIS)
- **Output:** `datasetMR/unified_dataset/` + `manifest.json`

---

## Training (Task 3)

**Command:** `python -m ai.train`  
**Device:** Apple MPS  
**Epochs:** up to 12 with early stopping (patience 4)

| Architecture | Val accuracy | Test accuracy |
|--------------|--------------|---------------|
| **ResNet50** ✓ | **99.85%** | 94.72% |
| DenseNet121 | 99.69% | **95.68%** |
| EfficientNet-B0 | 99.85% | 95.52% |

**Production checkpoint:** `backend/models/radiology/best.pt` (ResNet50, selected by best validation accuracy)  
**Metadata:** `backend/models/radiology/metadata.json`

---

## Evaluation (Task 7)

**Test set (1,249 images)**

| Metric | Value |
|--------|-------|
| **Accuracy** | **94.72%** |
| **Macro F1** | **95.37%** |

**Per class**

| Class | Precision | Recall | F1 | Support |
|-------|-----------|--------|-----|---------|
| NORMAL | 99.43% | 91.80% | 95.46% | 756 |
| PNEUMONIA | 86.52% | 99.48% | 92.55% | 387 |
| TUBERCULOSIS | 98.11% | 98.11% | 98.11% | 106 |

**Confusion matrix (rows=true, cols=pred)**

```
              NORMAL  PNEUMONIA  TB
NORMAL         694      60       2
PNEUMONIA        2     385       0
TUBERCULOSIS     2       0     104
```

**Artifacts:** `evaluation_report.json`, `confusion_matrix.png`

**Sample inference (9 test images):** 9/9 correct in evaluation report.

---

## Inference verification

```
NORMAL      -> NORMAL       92.9%
PNEUMONIA   -> PNEUMONIA    99.9%
TUBERCULOSIS -> TUBERCULOSIS 100.0%
```

Returns: diagnosis, confidence, `probability_distribution`, report, heatmap path.

---

## Files created

| File |
|------|
| `backend/ai/unified_dataset.py` |
| `backend/ai/build_unified_dataset.py` |
| `backend/ai/class_weights.py` |
| `backend/ai/run_evaluation.py` |
| `frontend/src/lib/radiology-styles.ts` |
| `docs/RADIOLOGY_3CLASS_IMPLEMENTATION_REPORT.md` |
| `datasetMR/unified_dataset/manifest.json` |
| `backend/models/radiology/best.pt` |
| `backend/models/radiology/metadata.json` |
| `backend/models/radiology/evaluation_report.json` |
| `backend/models/radiology/confusion_matrix.png` |

## Files modified (radiology only)

| File |
|------|
| `backend/ai/config.py` |
| `backend/ai/train.py` |
| `backend/ai/evaluation.py` |
| `backend/ai/model.py` |
| `backend/ai/predict.py` |
| `backend/ai/image_analysis.py` |
| `frontend/src/types/radiology.ts` |
| `frontend/src/components/radiology/radiology-report-view.tsx` |
| `frontend/src/components/radiology/radiology-history.tsx` |
| `frontend/src/app/(os)/radiology/page.tsx` |
| `frontend/src/lib/radiology-api.ts` |
| `docs/RADIOLOGY_ARCHITECTURE.md` (prior) |

---

## How to use

```bash
# Rebuild dataset (if needed)
cd backend && python -m ai.build_unified_dataset --clean

# Retrain
python -m ai.train

# Evaluate only
python -m ai.run_evaluation

# API + UI
./scripts/dev_server.sh
# Open http://localhost:3000/radiology
```
