# Medical AI Platform

> An explainable, dual-module clinical decision-support platform: a **chest X-ray triage model** (NORMAL / PNEUMONIA / TUBERCULOSIS) with Grad-CAM explainability, and a **laboratory-report analysis** stack (OCR → NLP interpretation → RAG assistant) for blood-test markers.

<p align="left">
  <img alt="Backend" src="https://img.shields.io/badge/backend-FastAPI-009688">
  <img alt="Frontend" src="https://img.shields.io/badge/frontend-Next.js%2015-000000">
  <img alt="ML" src="https://img.shields.io/badge/ML-PyTorch-ee4c2c">
  <img alt="DB" src="https://img.shields.io/badge/db-PostgreSQL-336791">
  <img alt="License" src="https://img.shields.io/badge/use-research%20%2F%20educational-blue">
</p>

> ⚠️ **Medical disclaimer.** This project is for research and educational decision-support only. It is **not** a medical device, is **not** clinically validated, and is **not** a substitute for professional radiological or medical diagnosis. Every generated report carries an explicit disclaimer to this effect.

---

## Table of Contents

- [Overview](#overview)
- [Key Features](#key-features)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Radiology Model](#radiology-model)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [Configuration](#configuration)
- [API Reference](#api-reference)
- [Datasets](#datasets)
- [Ethics & Limitations](#ethics--limitations)
- [Documentation](#documentation)

---

## Overview

The platform is a **dual-module clinical AI system**, designed so the two modules are independent and additive:

| Module | Purpose | Backend | Frontend |
|--------|---------|---------|----------|
| **Radiology** | Classify a frontal chest X-ray as NORMAL / PNEUMONIA / TUBERCULOSIS, with confidence, a Grad-CAM heat-map, an automated image-quality check, and a structured report. | `backend/ai/*`, `backend/app/radiology/*` | `/radiology` |
| **Laboratory** | Extract markers from lab-report PDFs/images (OCR), interpret them against reference ranges, and answer questions via a grounded RAG assistant. | `backend/app/ocr`, `backend/app/nlp`, `backend/app/ai`, `backend/app/routes/*` | `/reports`, `/assistant` |

---

## Key Features

### Radiology — Chest X-ray AI
- **3-class classifier** (NORMAL · PNEUMONIA · TUBERCULOSIS) via **transfer learning** on ImageNet-pretrained CNNs.
- **Multi-architecture comparison** — ResNet50, DenseNet121, and EfficientNet-B0 are trained and the best is promoted by validation accuracy.
- **Explainability** — **Grad-CAM** heat-maps highlight the region driving each prediction, plus a heuristic for the affected hemithorax.
- **Automated image quality control** — classical-CV checks for blur (Laplacian variance), brightness/contrast, noise, exposure, resolution, orientation, and lung-field localisation.
- **Class-imbalance handling** — weighted cross-entropy for the under-represented TUBERCULOSIS class.
- **Reproducible data pipeline** — unified dataset builder with MD5 + perceptual-hash (pHash) deduplication, dataset versioning, and saved manifests/metadata.
- **Structured reports** with diagnosis, probability distribution, severity, findings, recommendation, and a clinical disclaimer.

### Laboratory — Report Analysis
- **Hybrid extraction** — PDF text extraction plus **Tesseract OCR** (English + German) for scanned documents and photos.
- **Clinical NLP** — German/English lab-marker parsing, fuzzy matching, unit normalisation, reference-range interpretation, severity scoring, and recommendations.
- **ClinicalBERT-ready NER** architecture (optional transformer NER).
- **RAG assistant** — sentence-transformer embeddings + vector store for grounded clinical Q&A, with optional generative-LLM chat and SSE streaming.

---

## Architecture

```
                          ┌──────────────────────────┐
                          │   Next.js 15 Frontend     │
                          │  /radiology  /reports     │
                          │  /assistant  /dashboard   │
                          └───────────┬──────────────┘
                                      │ REST / SSE
                          ┌───────────▼──────────────┐
                          │     FastAPI Backend       │
                          │  (Medical AI Platform API)│
                          ├───────────────────────────┤
   Radiology module       │  Laboratory module        │
   backend/ai/*           │  app/ocr  app/nlp  app/ai │
   app/radiology/*        │  app/routes/*             │
   ┌─────────────────┐    │  ┌─────────────────────┐  │
   │ CNN classifier  │    │  │ OCR → NLP → RAG      │  │
   │ + Grad-CAM      │    │  │ embeddings + chat    │  │
   │ + image QC      │    │  └─────────────────────┘  │
   └─────────────────┘    │                           │
                          └───────────┬──────────────┘
                                      │ SQLAlchemy
                          ┌───────────▼──────────────┐
                          │       PostgreSQL          │
                          │  reports · radiology_     │
                          │  studies · users · etc.   │
                          └──────────────────────────┘
```

**Design principle:** the radiology module is *additive only* — it does not modify the laboratory upload, NLP, or RAG contracts. Offline ML (training/inference) lives under `backend/ai/`; the runtime API uses `backend/app/radiology/service.py`.

---

## Tech Stack

| Layer | Technologies |
|-------|-------------|
| **Frontend** | Next.js 15 (App Router), React 19, TypeScript, Tailwind CSS 4, Framer Motion, lucide-react |
| **Backend** | FastAPI, SQLAlchemy, Uvicorn |
| **Database** | PostgreSQL (via Docker Compose) |
| **Deep Learning** | PyTorch, torchvision (ResNet50 / DenseNet121 / EfficientNet-B0), Grad-CAM |
| **Computer Vision** | Pillow, NumPy, matplotlib, imagehash (pHash) |
| **NLP / RAG** | sentence-transformers, ClinicalBERT-ready NER, regex/fuzzy lab parsing |
| **OCR** | Tesseract (English + German), PDF text extraction |

---

## Radiology Model

The production model is a **ResNet50** backbone (ImageNet-pretrained, custom `Dropout(0.3) → Linear` head), selected by best validation accuracy and saved to `backend/models/radiology/best.pt`.

**Training configuration:** AdamW (lr `1e-4`, weight decay `1e-4`), `ReduceLROnPlateau` scheduler, weighted `CrossEntropyLoss`, early stopping (patience 4, up to 12 epochs), 224×224 input, augmentation (horizontal flip, ±8° rotation, colour jitter), ImageNet normalisation.

**Results on the held-out test set (1,249 images):**

| Metric | Value |
|--------|-------|
| Accuracy | **94.72%** |
| Macro-F1 | **95.37%** |
| Best validation accuracy | 99.85% |

| Class | Precision | Recall | F1 | Support |
|-------|-----------|--------|-----|---------|
| NORMAL | 99.43% | 91.80% | 95.46% | 756 |
| PNEUMONIA | 86.52% | 99.48% | 92.55% | 387 |
| TUBERCULOSIS | 98.11% | 98.11% | 98.11% | 106 |

> A follow-up dataset-extension experiment (merging the Shenzhen TB set, "v2") surfaced a genuine **generalisation gap** — TB recall dropped to ~66% on the more diverse test set, so the regressing candidate was deliberately **not** promoted to production. See `docs/RADIOLOGY_SHENZHEN_MERGE_REPORT.md`.

---

## Project Structure

```
medical-ai-platform/
├── backend/
│   ├── ai/                      # Offline ML: training, inference, Grad-CAM, dataset ops
│   │   ├── train.py             # Multi-architecture training + model selection
│   │   ├── model.py             # Transfer-learning backbones + checkpoint I/O
│   │   ├── predict.py           # Inference pipeline (classify + QC + Grad-CAM + report)
│   │   ├── gradcam.py           # Grad-CAM explainability
│   │   ├── image_analysis.py    # Classical-CV image quality control
│   │   ├── evaluation.py        # Metrics (accuracy, per-class P/R/F1, confusion matrix)
│   │   └── build_unified_dataset.py / dataset_versioning.py / shenzhen_pipeline.py
│   ├── app/
│   │   ├── radiology/           # Radiology REST API (routes, service)
│   │   ├── ocr/                 # PDF + Tesseract OCR extraction
│   │   ├── nlp/                 # Lab-marker parsing, interpretation, reasoning
│   │   ├── ai/                  # Embeddings, vector store, RAG, NER
│   │   ├── routes/              # auth, upload, history, chat, patients
│   │   └── models/, database/, core/
│   ├── models/radiology/        # Trained weights + metadata + evaluation report
│   ├── requirements.txt / requirements-radiology.txt
│   └── scripts/dev_server.sh
├── frontend/                    # Next.js app (radiology, reports, assistant, dashboard)
├── datasetMR/                   # Chest X-ray datasets + unified/versioned builds
├── docs/                        # Architecture & implementation reports
├── docker-compose.yml           # PostgreSQL
└── README.md
```

---

## Getting Started

### Prerequisites
- Python 3.10+, Node.js 18+, Docker (for PostgreSQL)
- Tesseract with German language data (for scanned lab reports)

### 1. Database

```bash
docker compose up -d
```

### 2. Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt          # core (lab module)
pip install -r requirements-radiology.txt # adds PyTorch/torchvision for radiology

cp .env.example .env
python3 create_tables.py
./scripts/dev_server.sh
# Or: uvicorn app.main:app --reload --port 8000 --reload-dir app --reload-exclude uploads
```

For scanned PDFs / photos, install Tesseract with German data and set `TESSERACT_LANG=eng+deu`:

```bash
brew install tesseract tesseract-lang     # macOS
```

If upgrading an existing database, run the migration:

```bash
python migrate_phase3.py
```

### 3. Frontend

```bash
cd frontend
cp .env.local.example .env.local
npm install
npm run dev
```

Open **http://localhost:3000**:
- **/radiology** — upload a chest X-ray for a full report + Grad-CAM heat-map
- **/reports** — upload a lab PDF for marker extraction & interpretation
- **/assistant** — grounded clinical Q&A (RAG)

### 4. Train the radiology model (optional)

```bash
cd backend && source .venv/bin/activate
python -m ai.build_unified_dataset --clean   # build the unified 3-class dataset
python -m ai.train                           # compare backbones → save best to models/radiology/best.pt
python -m ai.run_evaluation                  # write evaluation_report.json + confusion_matrix.png
```

---

## Configuration

Backend environment variables (`backend/.env`):

| Variable | Description |
|----------|-------------|
| `TESSERACT_LANG` | OCR languages, e.g. `eng+deu` |
| `OPENAI_API_KEY` | Optional — enables generative chat in the RAG assistant |
| `ENABLE_ML_NER` | Optional — enables transformer-based NER (heavy) |
| `FRONTEND_ORIGIN` | CORS origin (default `http://localhost:3000`) |
| `LOG_LEVEL` | Logging level (default `INFO`) |

Selected radiology knobs (see `backend/ai/config.py`): `RADIOLOGY_IMAGE_SIZE`, `RADIOLOGY_BATCH_SIZE`, `RADIOLOGY_EPOCHS`, `RADIOLOGY_LR`, `RADIOLOGY_EARLY_STOP`, `RADIOLOGY_CONFIDENCE_THRESHOLD`.

---

## API Reference

FastAPI app: **`Medical AI Platform API`** (`GET /health` for status and feature flags).

### Radiology
| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/radiology/upload` | Upload a chest X-ray → diagnosis, confidence, probability distribution, report, heat-map |
| `GET` | `/radiology/studies` | List imaging studies |
| `GET` | `/radiology/studies/{id}` | Study detail |
| `GET` | `/radiology/studies/{id}/heatmap` | Grad-CAM overlay image |

### Laboratory & Assistant
| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/upload-report` | Upload a lab PDF/image → extraction + interpretation (returns `id` + `extraction_meta`) |
| `GET` | `/reports` | Lab report history |
| `POST` | `/chat` | Clinical Q&A grounded in stored reports |
| `POST` | `/chat/stream` | SSE streaming chat |
| `POST` | `/patients` | Patient memory scaffold |
| `POST` | `/auth/*` | Authentication |

---

## Datasets

The unified 3-class corpus is assembled from publicly released chest X-ray datasets (ingested, MD5-deduplicated, label-mapped into a train/val/test layout with a manifest):

| Dataset | Classes | Source |
|---------|---------|--------|
| Chest X-Ray Images (Pneumonia) | NORMAL, PNEUMONIA | Public pediatric chest X-ray collection (inferred from layout/filenames) |
| Tuberculosis (TB) Chest X-ray Database | NORMAL, TUBERCULOSIS | Qatar University & University of Dhaka — Rahman et al., *IEEE Access* (2020), DOI [10.1109/ACCESS.2020.3031384](https://doi.org/10.1109/ACCESS.2020.3031384) |
| Shenzhen Chest X-ray Set (CHNCXR) | NORMAL, TUBERCULOSIS | U.S. National Library of Medicine — Jaeger et al. (2014) *(v2 extension experiment)* |

Production (v1) corpus: **10,021 images** after removing 5,891 exact duplicates — train **8,126** / val **646** / test **1,249**.

> The dataset image files are **not** included in this repository. Rebuild them from the public sources with `python -m ai.build_unified_dataset --clean`.

---

## Ethics & Limitations

- **Decision support, not diagnosis.** The system must never act autonomously on a patient; a qualified clinician integrates the image with history, examination, and (for TB) microbiological confirmation.
- **Bias.** Training data reflects specific populations and acquisition equipment; performance may not transfer to other demographics. TUBERCULOSIS is heavily under-represented, and the validation split contains very few PNEUMONIA images.
- **Scope.** Only three classes are modelled — other thoracic pathologies are not detected and would be forced into one of the available labels.
- **Generalisation gap** demonstrated on more diverse data (see Radiology Model section).
- **Not regulated.** No FDA/CE clearance; evaluated only on retrospective public datasets.

---

## Documentation

Detailed reports live under [`docs/`](docs/):
- `RADIOLOGY_ARCHITECTURE.md` — system architecture and design decisions
- `RADIOLOGY_3CLASS_IMPLEMENTATION_REPORT.md` — 3-class upgrade, training & evaluation
- `RADIOLOGY_SHENZHEN_MERGE_REPORT.md` — dataset-extension experiment & generalisation findings

---

*Built as part of coursework for **Introduction to Artificial Intelligence** (BSDC-DEVDP-28A), SRH Berlin University of Applied Sciences.*
