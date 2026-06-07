# Radiology AI — Architecture Report (Phase 1)

## Executive summary

The platform is a **dual-module clinical AI system**:

| Module | Status | Backend | Frontend |
|--------|--------|---------|----------|
| **Laboratory** | Production | `app/nlp`, `app/ocr`, `app/routes/upload.py` | `/reports` |
| **Radiology** | New (this work) | `backend/ai/*` + `app/radiology/*` | `/radiology` |

**Design principle:** Radiology is **additive only**. No changes to lab upload, NLP engine, or `/upload-report` contract.

---

## Existing lab stack (must remain untouched)

```
POST /upload-report → OCR → interpret_labs() → reports table → RAG index
GET  /reports       → lab history
POST /chat/stream   → lab-grounded assistant
```

- Models: `Report`, `User`, `Patient`, `DocumentChunk`
- Migrations: `app/database/schema.py` (startup DDL)
- Upload storage: `data/uploads/` (outside reload path)

---

## New radiology stack

```
POST /radiology/upload     → image QC + CNN + Grad-CAM → radiology_studies table
GET  /radiology/studies    → imaging history
GET  /radiology/studies/{id}
GET  /radiology/studies/{id}/heatmap
```

```
datasetMR/chest_xray/     → training (train/val/test)
backend/ai/train.py       → compare ResNet / DenseNet / EfficientNet → best checkpoint
backend/models/radiology/ → versioned weights + metadata
data/radiology/           → uploaded studies + heatmaps (runtime)
datasetMR/incoming|approved|versions/ → future dataset ops (no auto-train)
```

---

## Architectural decisions

1. **`backend/ai/` vs `app/ai/`** — Training and inference code live under `backend/ai/` (offline ML). Runtime API uses `app/radiology/service.py` importing `backend.ai.predict` so existing RAG/embeddings in `app/ai/` are unchanged.

2. **Separate DB table `radiology_studies`** — Not mixed with `reports.ai_result` JSON. Enables imaging-specific fields (heatmap path, model version, QC scores).

3. **Transfer learning** — ImageNet-pretrained backbones; 2-class head (NORMAL / PNEUMONIA). Extensible to more classes via `config.CLASS_NAMES`.

4. **Deep analysis beyond label** — `image_analysis.py` computes QC metrics; `gradcam.py` explainability; `report_generator.py` clinical narrative. Classifier output is one input among many.

5. **No automatic retraining** — `dataset_manager.py` supports versioning workflow only; `train.py` is manual CLI.

6. **Model versioning** — Each checkpoint saves `metadata.json` (architecture, metrics, dataset version, timestamp).

---

## Files added (radiology only)

### Backend ML — `backend/ai/`
- `config.py`, `model.py`, `dataset_manager.py`, `evaluation.py`
- `train.py`, `predict.py`, `gradcam.py`, `report_generator.py`, `image_analysis.py`

### Backend API — `app/radiology/`
- `routes.py`, `service.py`

### Backend data — `app/models/radiology_study.py`, `schema.py` (radiology DDL)

### Frontend
- `src/types/radiology.ts`, `src/lib/radiology-api.ts`
- `src/app/(os)/radiology/page.tsx`, components under `src/components/radiology/`

### Dataset ops — `datasetMR/incoming/`, `approved/`, `versions/`

---

## Docker

Current `docker-compose.yml` is Postgres-only. Radiology adds optional `torch`/`torchvision` via `requirements-radiology.txt`; CPU inference works without GPU.
