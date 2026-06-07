"""
Deliverable builder (NOT part of the AI platform source code).

Single source of truth for the course Project Proposal. Renders the SAME
content model to:
  - Project_Proposal.md   (human-readable Markdown)
  - Project_Proposal.pdf  (polished, PDF-ready report)

All facts below were extracted from the existing project files only.
Run:  ../backend/.venv/bin/python build_proposal.py
"""
from __future__ import annotations

from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
CONFUSION_IMG = REPO / "backend" / "models" / "radiology" / "confusion_matrix.png"

# ---------------------------------------------------------------------------
# CONTENT MODEL
# Each block is a tuple: (kind, payload)
#   ("h1", text) ("h2", text) ("h3", text)
#   ("p", text)              paragraph
#   ("bul", [items])         bullet list
#   ("num", [items])         numbered list
#   ("table", (headers, rows))
#   ("img", (path, caption))
#   ("rule", None)           horizontal rule
#   ("pb", None)             page break
#   ("toc", None)            table of contents placeholder
#   ("note", text)           callout / important box
# ---------------------------------------------------------------------------

TITLE = "Automated Triage of Chest X-Rays for Pneumonia and Tuberculosis"
SUBTITLE = "An Explainable Deep-Learning Clinical Decision-Support Platform"

BLOCKS: list = [
    ("h1", "1. Problem Statement"),

    ("h2", "1.1 The real-world problem"),
    ("p",
     "Chest radiography is the most widely performed medical imaging examination "
     "in the world and the front-line tool for detecting two high-burden lung "
     "conditions: pneumonia and pulmonary tuberculosis (TB). Although the "
     "examination itself is cheap and fast, its value depends entirely on a "
     "trained radiologist being available to interpret the image. In many "
     "primary-care settings, emergency departments, and low-resource regions, "
     "expert interpretation is delayed, batched overnight, or simply "
     "unavailable. The result is a diagnostic bottleneck: the image exists, but "
     "the decision it should drive is postponed."),
    ("p",
     "This project addresses that bottleneck directly. It builds an AI system "
     "that ingests a single frontal chest X-ray and returns, within seconds, a "
     "three-way triage decision -- NORMAL, PNEUMONIA, or TUBERCULOSIS -- "
     "together with a calibrated confidence score, a visual explanation of "
     "which region of the lung drove the decision (a Grad-CAM heat-map), an "
     "automated image-quality check, and a structured, human-readable report. "
     "The system is positioned as decision support that helps prioritise which "
     "images a clinician should review first, not as an autonomous diagnostician."),

    ("h2", "1.2 Who is affected"),
    ("bul", [
        "Patients, who experience delayed diagnosis and therefore delayed "
        "treatment for pneumonia and TB -- both time-sensitive conditions where "
        "early intervention materially changes outcomes.",
        "Radiologists and clinicians, who face heavy and uneven reading "
        "workloads; an automatic triage that flags likely-abnormal films helps "
        "them allocate attention where it matters most.",
        "Health systems in resource-limited or rural settings, where the "
        "radiologist-to-population ratio is lowest and the TB burden is often "
        "highest.",
        "Public-health programmes, because tuberculosis remains a notifiable, "
        "transmissible disease where faster case-finding reduces onward "
        "transmission.",
    ]),

    ("h2", "1.3 Why it matters"),
    ("p",
     "Pneumonia and tuberculosis are leading global causes of death and "
     "morbidity, and both are treatable when caught early. A tool that shortens "
     "the time between image acquisition and clinical action -- and that does so "
     "in an explainable, auditable way -- can improve patient outcomes, reduce "
     "the cognitive load on scarce experts, and extend basic screening capacity "
     "to places that currently have none. The explainability and quality-control "
     "components are deliberate: an opaque score is hard to trust in medicine, "
     "whereas a localised heat-map and an image-quality verdict give the "
     "clinician something concrete to corroborate or overrule."),

    ("note",
     "Project scope. The repository also contains a second, production "
     "laboratory-report module (PDF/OCR extraction plus an NLP interpretation "
     "and retrieval-augmented-generation assistant for blood-test markers). "
     "Because the assessed AI artefact -- the trained model, the metrics, and "
     "the explainability pipeline -- lives in the radiology module, this "
     "proposal centres on the chest X-ray classifier and treats the laboratory "
     "NLP stack as supporting context (summarised in Section 3.4)."),

    ("pb", None),
    ("h1", "2. Data"),

    ("h2", "2.1 Datasets used"),
    ("p",
     "The model is trained on a unified three-class corpus assembled from "
     "publicly released chest X-ray datasets. The build pipeline "
     "(backend/ai/build_unified_dataset.py) ingests each source, maps its "
     "labels onto the project taxonomy, removes exact duplicates by MD5 hash, "
     "and writes a class-balanced train/val/test layout together with a "
     "manifest.json recording provenance."),
    ("table", (
        ["Dataset", "Classes contributed", "Provenance (as recorded in repo)"],
        [
            ["Chest X-Ray Images (Pneumonia)",
             "NORMAL, PNEUMONIA",
             "Pediatric chest X-ray collection; identifiable from the "
             "train/val/test layout and filenames (e.g. person158_bacteria_742, "
             "personN_virus_M). No explicit citation URL was found in the repo."],
            ["Tuberculosis (TB) Chest X-ray Database",
             "NORMAL, TUBERCULOSIS",
             "Qatar University, University of Dhaka and collaborators. Explicitly "
             "cited in the dataset README (Rahman et al., IEEE Access, 2020, "
             "DOI 10.1109/ACCESS.2020.3031384). 3,500 TB + 3,500 normal, 512x512 PNG."],
            ["Shenzhen Chest X-ray Set (CHNCXR)",
             "NORMAL, TUBERCULOSIS",
             "U.S. National Library of Medicine (Jaeger et al., 2014). Used in a "
             "later dataset-extension experiment (v2); see Section 4.3."],
        ],
    )),

    ("h2", "2.2 Approximate size"),
    ("p",
     "The production (v1) unified dataset ingested 10,021 images, after "
     "skipping 5,891 exact (MD5) duplicates, as recorded in "
     "datasetMR/unified_dataset/manifest.json. The class taxonomy is "
     "NORMAL / PNEUMONIA / TUBERCULOSIS."),

    ("h2", "2.3 Train / validation / test split"),
    ("p",
     "Pre-existing splits from the source pneumonia dataset are preserved; the "
     "TB images are split with a 70 / 15 / 15 ratio (config: TB_TRAIN_RATIO=0.70, "
     "TB_VAL_RATIO=0.15). The counts below were verified directly against the "
     "files on disk and match the manifest."),
    ("table", (
        ["Split", "NORMAL", "PNEUMONIA", "TUBERCULOSIS", "Total"],
        [
            ["Train", "3,790", "3,850", "486", "8,126"],
            ["Validation", "533", "8", "105", "646"],
            ["Test", "756", "387", "106", "1,249"],
            ["Total", "5,079", "4,245", "697", "10,021"],
        ],
    )),
    ("p",
     "Note on the validation split: it contains only 8 PNEUMONIA images, an "
     "artefact inherited from the original source dataset's very small "
     "validation folder. This is a known limitation and is discussed in the "
     "Ethics and Limitations sections."),

    ("h2", "2.4 Class imbalance"),
    ("p",
     "TUBERCULOSIS is the minority class (about 6% of the training set). Rather "
     "than oversampling, the project addresses this with a weighted "
     "cross-entropy loss whose class weights are computed from the inverse "
     "training frequencies (backend/ai/class_weights.py). The rationale, "
     "documented in the implementation report, is that weighted loss gives "
     "stable, reproducible batches and avoids overfitting the minority class "
     "that repeated oversampling can cause."),

    ("h2", "2.5 Confirmation that the data is accessible"),
    ("bul", [
        "All three source datasets are physically present and readable in the "
        "repository (datasetMR/chest_xray, datasetMR/tuberculosis, "
        "datasetMR/shenzhen_tb); image counts were re-counted from disk for "
        "this proposal and reconcile with the recorded manifest.",
        "The assembled training corpus exists at datasetMR/unified_dataset with "
        "its manifest.json, and is therefore reproducible.",
        "The underlying datasets are publicly distributed (Kaggle and the U.S. "
        "National Library of Medicine), so the corpus can be rebuilt by third "
        "parties. The data is confirmed accessible.",
    ]),

    ("pb", None),
    ("h1", "3. AI Approach"),

    ("h2", "3.1 Techniques used"),
    ("p", "The following AI/ML/DL techniques are implemented in the project code:"),
    ("bul", [
        "Supervised deep learning -- a convolutional neural network (CNN) "
        "image classifier over three diagnostic classes.",
        "Transfer learning -- ImageNet-pretrained backbones are fine-tuned for "
        "the chest X-ray task, with a custom classification head "
        "(Dropout(0.3) -> Linear -> 3 logits).",
        "Multi-architecture model selection -- three backbones (ResNet50, "
        "DenseNet121, EfficientNet-B0) are trained and compared, and the best "
        "is promoted to production by validation accuracy.",
        "Class-imbalance handling -- weighted CrossEntropyLoss using "
        "inverse-frequency class weights.",
        "Data augmentation -- random horizontal flip, random rotation (8 deg), "
        "and colour jitter (brightness/contrast) at train time; ImageNet "
        "normalisation and 224x224 resizing throughout.",
        "Optimisation -- AdamW optimiser (lr 1e-4, weight decay 1e-4), a "
        "ReduceLROnPlateau learning-rate scheduler, and early stopping "
        "(patience 4, up to 12 epochs).",
        "Explainable AI -- Grad-CAM produces a class-discriminative heat-map "
        "from the final convolutional block, overlaid on the original image; a "
        "heuristic then estimates the affected hemithorax.",
        "Classical computer-vision quality control -- Laplacian-variance blur "
        "detection, brightness/contrast/noise/exposure checks, resolution and "
        "orientation validation, and a lung-field localisation heuristic.",
        "Data-hygiene tooling -- MD5 exact-duplicate removal and perceptual "
        "hashing (pHash) to prevent near-duplicate leakage when merging "
        "additional datasets.",
    ]),

    ("h2", "3.2 Why these techniques are appropriate"),
    ("bul", [
        "Transfer learning is the standard, evidence-based choice for medical "
        "imaging with limited labelled data: ImageNet features transfer well to "
        "radiographs and dramatically reduce the data and compute needed to "
        "reach high accuracy.",
        "Comparing three mature CNN architectures, rather than committing to "
        "one, makes the model-selection decision empirical and reproducible.",
        "Weighted loss is well matched to the strong TB class imbalance and is "
        "preferred here over resampling for batch stability.",
        "Grad-CAM is essential in a clinical context: it converts an opaque "
        "probability into a localised, inspectable explanation that a clinician "
        "can accept or reject.",
        "The image-quality module guards against the classic failure mode of "
        "confident predictions on unusable images, and feeds an explicit "
        "'repeat the radiograph' recommendation.",
    ]),

    ("h2", "3.3 Model architecture and workflow"),
    ("p", "End-to-end pipeline as implemented:"),
    ("num", [
        "Dataset build -- ingest sources, MD5-deduplicate, map labels, write "
        "the unified train/val/test layout and manifest.",
        "Data loading -- torchvision ImageFolder with the augmentation / "
        "normalisation transforms described above.",
        "Model construction -- load an ImageNet-pretrained backbone and replace "
        "its head with Dropout(0.3) + Linear(in_features, 3).",
        "Training -- weighted cross-entropy, AdamW, ReduceLROnPlateau, early "
        "stopping; per-architecture checkpoints and history are saved under "
        "models/radiology/runs/.",
        "Model selection -- the architecture with the best validation accuracy "
        "is copied to models/radiology/best.pt and described in metadata.json.",
        "Evaluation -- the held-out test set is scored for accuracy, per-class "
        "precision/recall/F1, macro-F1, and a confusion matrix "
        "(evaluation_report.json, confusion_matrix.png).",
        "Inference (serving) -- a single image is preprocessed, classified to a "
        "probability distribution over the three classes, explained with "
        "Grad-CAM, quality-checked, and turned into a structured report with an "
        "explicit clinical disclaimer; results are exposed through a FastAPI "
        "radiology endpoint and a web UI.",
    ]),

    ("h3", "3.4 Supporting NLP module (context)"),
    ("p",
     "Alongside the radiology classifier, the platform includes a laboratory "
     "report pipeline: OCR (Tesseract, German + English) and PDF text "
     "extraction, a rule-based / fuzzy-matching German lab-marker parser with "
     "reference-range interpretation, a ClinicalBERT-ready NER architecture, "
     "and a retrieval-augmented-generation (RAG) assistant built on "
     "sentence-transformer embeddings with an optional generative LLM backend. "
     "This module is supporting context for the proposal and is not the subject "
     "of the quantitative evaluation in Section 4."),

    ("pb", None),
    ("h1", "4. What a Successful Outcome Looks Like"),

    ("h2", "4.1 Evaluation metrics actually used"),
    ("p",
     "The project evaluates with classification metrics computed on the "
     "held-out test set (backend/ai/evaluation.py and the saved reports): "
     "overall accuracy, per-class precision, recall and F1-score, macro-averaged "
     "F1, a full confusion matrix, and test loss. Per-class metrics and the "
     "confusion matrix are emphasised because, in a clinical triage setting, "
     "per-class recall (especially for TB) matters more than headline accuracy."),

    ("h2", "4.2 Achieved results -- production model"),
    ("p",
     "The deployed model (models/radiology/best.pt) is a ResNet50 backbone, "
     "selected by best validation accuracy. On the held-out v1 test set of "
     "1,249 images it achieved:"),
    ("table", (
        ["Metric", "Value"],
        [
            ["Test accuracy", "94.72%"],
            ["Macro-averaged F1", "95.37%"],
            ["Best validation accuracy", "99.85%"],
        ],
    )),
    ("p", "Per-class performance on the v1 test set:"),
    ("table", (
        ["Class", "Precision", "Recall", "F1", "Support"],
        [
            ["NORMAL", "99.43%", "91.80%", "95.46%", "756"],
            ["PNEUMONIA", "86.52%", "99.48%", "92.55%", "387"],
            ["TUBERCULOSIS", "98.11%", "98.11%", "98.11%", "106"],
        ],
    )),
    ("p", "Confusion matrix (rows = true class, columns = predicted):"),
    ("table", (
        ["true \\ pred", "NORMAL", "PNEUMONIA", "TB"],
        [
            ["NORMAL", "694", "60", "2"],
            ["PNEUMONIA", "2", "385", "0"],
            ["TUBERCULOSIS", "2", "0", "104"],
        ],
    )),
    ("p",
     "Architecture comparison at selection time (validation / test accuracy): "
     "ResNet50 99.85% / 94.72% (selected); DenseNet121 99.69% / 95.68%; "
     "EfficientNet-B0 99.85% / 95.52%. ResNet50 was promoted on the "
     "best-validation-accuracy rule; all three architectures performed "
     "comparably on the test set."),

    ("h2", "4.3 Dataset-extension experiment (Shenzhen v2)"),
    ("p",
     "A follow-up experiment merged the Shenzhen TB set into a new versioned "
     "dataset (v2), adding -- after perceptual-hash deduplication that removed "
     "17,607 near-duplicates -- 335 TB, 326 NORMAL and 1 PNEUMONIA image. The "
     "three architectures were retrained; the best-by-validation candidate was "
     "DenseNet121 (val 98.79%, test accuracy 91.11%, macro-F1 91.58%, TB-F1 "
     "94.41%). Critically, this candidate was NOT promoted to production "
     "(metadata records production_replaced = false), because TB performance on "
     "the harder, more diverse held-out set did not beat the baseline "
     "(TB-F1 0.9441 vs 0.9811 previously). When the production ResNet50 was "
     "re-scored on the expanded v2 test set (1,350 images) its accuracy was "
     "91.26%, macro-F1 87.99%, and TB recall fell to 66.03%."),
    ("note",
     "This is reported transparently rather than hidden: it is an honest "
     "demonstration of domain shift. The strong baseline TB numbers partly "
     "reflect a relatively easy, homogeneous TB test split, and the model "
     "generalises less well to the more varied Shenzhen TB cases. The team's "
     "decision to keep the better-validated baseline in production rather than "
     "ship a regression is itself good ML-engineering practice."),

    ("h2", "4.4 What the results mean"),
    ("bul", [
        "On its own test distribution the model is highly accurate (94.72% "
        "accuracy, 95.37% macro-F1) and, importantly, has high TB recall "
        "(98.11%) -- the safety-critical number for a screening tool, since "
        "missed TB is the most dangerous error.",
        "The main confusion is NORMAL images predicted as PNEUMONIA (60 cases), "
        "which inflates pneumonia false positives (precision 86.52%) but keeps "
        "pneumonia recall very high (99.48%). For triage, over-flagging is "
        "safer than under-flagging.",
        "The v2 experiment shows the headline numbers do not fully transfer to "
        "more diverse data -- a realistic and valuable finding that defines the "
        "next improvement target and reinforces the decision-support (not "
        "autonomous-diagnosis) framing.",
    ]),

    ("img", (str(CONFUSION_IMG),
             "Figure 1. Saved confusion matrix artefact "
             "(backend/models/radiology/confusion_matrix.png), corresponding to "
             "the production ResNet50 model re-evaluated on the EXPANDED v2 test "
             "set of 1,350 images (Section 4.3). The 52 TUBERCULOSIS cases "
             "predicted as NORMAL are the visible generalisation gap (TB recall "
             "= 103/156 = 66%). The v1 baseline matrix is given numerically in "
             "Section 4.2.")),

    ("pb", None),
    ("h1", "5. Ethics Statement"),

    ("h2", "5.1 Potential risks"),
    ("bul", [
        "Automation bias -- clinicians may over-trust a confident AI output, "
        "especially the headline confidence percentage, and under-scrutinise "
        "the image.",
        "False negatives -- a missed TB or pneumonia case can delay treatment "
        "of a serious, transmissible disease; the v2 experiment shows TB recall "
        "can drop substantially on out-of-distribution data.",
        "False positives -- unnecessary follow-up imaging, anxiety, cost, and "
        "(for TB) potential stigma.",
        "Out-of-distribution / misuse -- the model is trained on frontal chest "
        "radiographs of specific populations; applying it to other modalities, "
        "projections, body parts, or very different patient populations is "
        "unsafe.",
        "Privacy -- chest X-rays are sensitive health data; uploaded studies and "
        "generated heat-maps must be stored and transmitted securely.",
    ]),

    ("h2", "5.2 Sources of bias"),
    ("bul", [
        "Population / geographic bias -- TB images derive largely from specific "
        "cohorts (Qatar/Dhaka collaboration and the Shenzhen Chinese cohort) "
        "and the pneumonia images from a pediatric collection; the model may "
        "not transfer to other demographics, age groups, or equipment.",
        "Class imbalance -- TB is heavily under-represented in training; weighted "
        "loss mitigates but does not eliminate this.",
        "Validation-split bias -- the validation set has only 8 PNEUMONIA "
        "images, so validation-driven model selection is noisy for that class.",
        "Label / source bias -- labels are inherited from the source datasets "
        "and their original (varying) annotation protocols.",
        "Dataset-shortcut risk -- when different classes come from different "
        "source datasets, a model can learn scanner/processing artefacts rather "
        "than pathology; MD5 and perceptual-hash deduplication reduce leakage "
        "but cannot fully remove this risk.",
    ]),

    ("h2", "5.3 Limitations"),
    ("bul", [
        "Three classes only -- many other thoracic pathologies (e.g. effusion, "
        "tumour, cardiomegaly) are simply not modelled and would be forced into "
        "one of the three available labels.",
        "Single frontal image -- no use of lateral views, priors, or clinical "
        "context.",
        "Demonstrated generalisation gap on the more diverse v2 test data.",
        "Not clinically validated, and not a regulated medical device (no "
        "FDA/CE clearance); evaluated only on retrospective public datasets.",
        "Grad-CAM is a coarse, post-hoc explanation, not a precise segmentation "
        "or a guarantee of clinical reasoning.",
    ]),

    ("h2", "5.4 Why this must not replace professional diagnosis"),
    ("p",
     "The system is explicitly designed and labelled as assistive decision "
     "support. Every generated report carries the disclaimer that it is "
     "'not a substitute for radiologist interpretation' and is 'for research "
     "and decision-support only.' A definitive diagnosis requires a qualified "
     "clinician integrating the image with history, examination, laboratory "
     "results and -- for TB -- microbiological confirmation. The model has no "
     "access to that context, can fail silently on out-of-distribution images, "
     "and has not undergone prospective clinical validation or regulatory "
     "approval. Its correct role is to prioritise and inform human experts, "
     "never to act autonomously on a patient."),

    ("pb", None),
    ("h1", "6. Key Findings"),
    ("num", [
        "A three-class (NORMAL / PNEUMONIA / TUBERCULOSIS) chest X-ray "
        "classifier was successfully built using transfer learning over three "
        "compared CNN backbones.",
        "The production ResNet50 model reaches 94.72% test accuracy and 95.37% "
        "macro-F1 on its held-out v1 test set, with 98.11% TB recall.",
        "Weighted cross-entropy is an effective, stable remedy for the strong TB "
        "class imbalance.",
        "Grad-CAM explainability and a classical-CV image-quality module make "
        "each prediction inspectable and guard against confident outputs on "
        "unusable images.",
        "A Shenzhen-TB extension experiment exposed a real generalisation gap "
        "(TB recall dropping to ~66% on a more diverse test set); the team "
        "correctly chose not to ship the regressing model.",
        "Rigorous data hygiene (MD5 + perceptual-hash deduplication, versioned "
        "datasets, saved manifests and metadata) makes the whole pipeline "
        "reproducible and auditable.",
    ]),

    ("pb", None),
    ("h1", "7. Presentation Notes (12-minute talk)"),
    ("p",
     "Suggested timing in brackets; the notes are speaking prompts, not a "
     "script to read verbatim."),

    ("h3", "[0:00-1:30] Hook and problem"),
    ("bul", [
        "Open with the bottleneck: the X-ray is cheap and instant, but the "
        "expert who reads it often is not -- diagnosis waits.",
        "State the goal in one sentence: an explainable AI that triages a chest "
        "X-ray into NORMAL / PNEUMONIA / TUBERCULOSIS in seconds.",
        "Name who benefits: patients, overloaded radiologists, low-resource and "
        "high-TB-burden settings.",
    ]),
    ("h3", "[1:30-3:30] Data"),
    ("bul", [
        "Three public sources unified into one 3-class corpus; ~10,021 images "
        "after removing 5,891 exact duplicates.",
        "Show the split table; be honest about the tiny PNEUMONIA validation set "
        "(8 images) and the TB minority.",
        "Mention the data hygiene: MD5 + perceptual-hash dedup, versioned "
        "datasets with manifests.",
    ]),
    ("h3", "[3:30-6:30] Approach"),
    ("bul", [
        "Transfer learning on ImageNet backbones; compared ResNet50, "
        "DenseNet121, EfficientNet-B0.",
        "Custom head (Dropout + Linear), weighted cross-entropy for imbalance, "
        "AdamW + LR scheduler + early stopping, standard augmentation.",
        "Walk the pipeline diagram: build -> train -> select-by-validation -> "
        "evaluate -> serve.",
        "Stress the two trust features: Grad-CAM heat-map + image-quality "
        "check.",
    ]),
    ("h3", "[6:30-9:30] Results"),
    ("bul", [
        "Headline: 94.72% accuracy, 95.37% macro-F1; emphasise 98.11% TB recall "
        "as the safety-critical number.",
        "Show the confusion matrix; explain that NORMAL->PNEUMONIA is the main "
        "error and why over-flagging is the safer direction for triage.",
        "Tell the v2 Shenzhen story honestly: TB recall fell to ~66% on more "
        "diverse data, so the regressing model was deliberately not promoted -- "
        "frame this as good engineering, not failure.",
    ]),
    ("h3", "[9:30-11:00] Ethics and limitations"),
    ("bul", [
        "Population bias, class imbalance, three-classes-only, no clinical "
        "validation / no regulatory clearance.",
        "State plainly: decision support, not a diagnosis; every report carries "
        "a disclaimer.",
    ]),
    ("h3", "[11:00-12:00] Close"),
    ("bul", [
        "Recap the one-line value: faster, explainable triage that prioritises "
        "expert attention.",
        "Next steps: harden generalisation across populations, fix the "
        "validation split, expand the class set.",
        "Invite questions.",
    ]),

    ("pb", None),
    ("h1", "8. GitHub README Summary"),
    ("p",
     "A short, drop-in summary suitable for the repository README:"),
    ("p",
     "Chest X-Ray Triage AI -- an explainable deep-learning module that "
     "classifies a frontal chest radiograph as NORMAL, PNEUMONIA, or "
     "TUBERCULOSIS. It uses transfer learning over three compared CNN backbones "
     "(ResNet50 / DenseNet121 / EfficientNet-B0), handles strong class "
     "imbalance with a weighted loss, and ships every prediction with a "
     "Grad-CAM heat-map, an automated image-quality check, and a structured "
     "report. The production ResNet50 model reaches 94.72% test accuracy and "
     "95.37% macro-F1 (98.11% TB recall) on a unified ~10k-image corpus built "
     "from public chest X-ray datasets with MD5 + perceptual-hash "
     "deduplication. Served via a FastAPI endpoint with a web UI. Research / "
     "decision-support only -- not a substitute for professional radiological "
     "diagnosis."),

    ("pb", None),
    ("h1", "References"),
    ("h3", "Dataset references (cited in the repository)"),
    ("bul", [
        "Rahman, T., Khandakar, A., Kadir, M. A., Islam, K. R., Islam, K. F., "
        "Mahbub, Z. B., Ayari, M. A., & Chowdhury, M. E. H. (2020). Reliable "
        "Tuberculosis Detection using Chest X-ray with Deep Learning, "
        "Segmentation and Visualization. IEEE Access, 8, 191586-191601. "
        "DOI: 10.1109/ACCESS.2020.3031384.",
        "Jaeger, S., Candemir, S., Antani, S., Wang, Y.-X. J., Lu, P.-X., & "
        "Thoma, G. (2014). Two public chest X-ray datasets for computer-aided "
        "screening of pulmonary diseases. Quantitative Imaging in Medicine and "
        "Surgery, 4(6), 475-477. (Shenzhen / Montgomery sets.)",
        "RSNA Pneumonia Detection Challenge dataset and the U.S. National "
        "Library of Medicine (NLM) chest X-ray collections, referenced in the "
        "TB database README as upstream sources.",
    ]),
    ("h3", "Note on the pneumonia source"),
    ("p",
     "The NORMAL/PNEUMONIA images are consistent with the widely used "
     "'Chest X-Ray Images (Pneumonia)' pediatric dataset (identifiable from the "
     "directory layout and bacteria/virus filename conventions), but no "
     "explicit citation or URL for it was found in the project files; it is "
     "therefore noted as inferred rather than stated as cited."),
    ("h3", "Methodological references (techniques implemented in the code)"),
    ("bul", [
        "He, K., Zhang, X., Ren, S., & Sun, J. (2016). Deep Residual Learning "
        "for Image Recognition. CVPR. (ResNet50 backbone.)",
        "Huang, G., Liu, Z., van der Maaten, L., & Weinberger, K. Q. (2017). "
        "Densely Connected Convolutional Networks. CVPR. (DenseNet121 backbone.)",
        "Tan, M., & Le, Q. (2019). EfficientNet: Rethinking Model Scaling for "
        "Convolutional Neural Networks. ICML. (EfficientNet-B0 backbone.)",
        "Selvaraju, R. R., Cogswell, M., Das, A., Vedantam, R., Parikh, D., & "
        "Batra, D. (2017). Grad-CAM: Visual Explanations from Deep Networks via "
        "Gradient-based Localization. ICCV. (Explainability method.)",
    ]),
    ("p",
     "The methodological references above name the canonical sources of the "
     "techniques used in the implementation; they are not cited within the "
     "project files themselves."),
]


# ---------------------------------------------------------------------------
# MARKDOWN RENDERER
# ---------------------------------------------------------------------------
def render_markdown() -> str:
    out: list[str] = []
    out.append(f"# {TITLE}")
    out.append(f"### {SUBTITLE}\n")
    out.append("**Project Proposal**\n")
    out.append("Course: BSDC-DEVDP-28A - Introduction to Artificial Intelligence  ")
    out.append("Institution: SRH Berlin University of Applied Sciences\n")
    out.append("---\n")
    out.append("## Table of Contents\n")
    n = 0
    for kind, payload in BLOCKS:
        if kind == "h1":
            n += 1
            out.append(f"{n}. {payload}")
    out.append("\n---\n")

    for kind, payload in BLOCKS:
        if kind == "h1":
            out.append(f"\n## {payload}\n")
        elif kind == "h2":
            out.append(f"\n### {payload}\n")
        elif kind == "h3":
            out.append(f"\n#### {payload}\n")
        elif kind == "p":
            out.append(payload + "\n")
        elif kind == "note":
            out.append(f"> **Note.** {payload}\n")
        elif kind == "bul":
            out.extend(f"- {it}" for it in payload)
            out.append("")
        elif kind == "num":
            out.extend(f"{i+1}. {it}" for i, it in enumerate(payload))
            out.append("")
        elif kind == "table":
            headers, rows = payload
            out.append("| " + " | ".join(headers) + " |")
            out.append("| " + " | ".join("---" for _ in headers) + " |")
            for r in rows:
                out.append("| " + " | ".join(str(c) for c in r) + " |")
            out.append("")
        elif kind == "img":
            path, caption = payload
            rel = Path(path)
            out.append(f"![{caption}]({rel.as_posix()})")
            out.append(f"*{caption}*\n")
        elif kind == "rule":
            out.append("\n---\n")
        elif kind == "pb":
            out.append("")
    return "\n".join(out)


# ---------------------------------------------------------------------------
# PDF RENDERER (fpdf2, core fonts -> latin-1 sanitised text)
# ---------------------------------------------------------------------------
def _ascii(s: str) -> str:
    repl = {
        "–": "-", "—": "-", "‘": "'", "’": "'",
        "“": '"', "”": '"', "•": "-", "…": "...",
        "·": "-", "→": "->", "≤": "<=", "≥": ">=",
        "°": " deg", "×": "x", "é": "e", "á": "a",
    }
    for a, b in repl.items():
        s = s.replace(a, b)
    return s.encode("latin-1", "replace").decode("latin-1")


def render_pdf(path: Path) -> None:
    from fpdf import FPDF

    NAVY = (15, 42, 74)
    ACCENT = (37, 99, 153)
    GREY = (90, 90, 90)
    LIGHT = (235, 240, 246)
    NOTE_BG = (245, 241, 224)

    class PDF(FPDF):
        def header(self):
            if self.page_no() == 1:
                return
            self.set_font("Helvetica", "", 8)
            self.set_text_color(*GREY)
            self.cell(0, 6, _ascii("Project Proposal - Chest X-Ray Triage AI"),
                      align="L")
            self.cell(0, 6, "SRH Berlin University of Applied Sciences",
                      align="R", new_x="LMARGIN", new_y="NEXT")
            self.set_draw_color(*LIGHT)
            self.line(self.l_margin, self.get_y(), self.w - self.r_margin,
                      self.get_y())
            self.ln(3)

        def footer(self):
            if self.page_no() == 1:
                return
            self.set_y(-15)
            self.set_font("Helvetica", "", 8)
            self.set_text_color(*GREY)
            self.cell(0, 10, f"Page {self.page_no() - 1}", align="C")

    pdf = PDF(format="A4")
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.set_margins(20, 18, 20)
    EPW = pdf.w - pdf.l_margin - pdf.r_margin

    # ---- Title page ----
    pdf.add_page()
    pdf.ln(28)
    pdf.set_text_color(*ACCENT)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 8, _ascii("PROJECT PROPOSAL"), align="C",
             new_x="LMARGIN", new_y="NEXT")
    pdf.ln(6)
    pdf.set_text_color(*NAVY)
    pdf.set_font("Helvetica", "B", 23)
    pdf.multi_cell(0, 11, _ascii(TITLE), align="C")
    pdf.ln(3)
    pdf.set_font("Helvetica", "I", 13)
    pdf.set_text_color(*ACCENT)
    pdf.multi_cell(0, 8, _ascii(SUBTITLE), align="C")
    pdf.ln(16)
    pdf.set_draw_color(*ACCENT)
    pdf.set_line_width(0.6)
    pdf.line(60, pdf.get_y(), pdf.w - 60, pdf.get_y())
    pdf.set_line_width(0.2)
    pdf.ln(14)
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, _ascii("Introduction to Artificial Intelligence"),
             align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 7, _ascii("Course code: BSDC-DEVDP-28A"), align="C",
             new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)
    pdf.cell(0, 7, _ascii("SRH Berlin University of Applied Sciences"),
             align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(30)
    pdf.set_font("Helvetica", "I", 9)
    pdf.set_text_color(*GREY)
    pdf.multi_cell(0, 5, _ascii(
        "Research and educational decision-support project. Not a medical "
        "device and not a substitute for professional radiological diagnosis."),
        align="C")

    # ---- Table of contents ----
    pdf.add_page()
    pdf.set_text_color(*NAVY)
    pdf.set_font("Helvetica", "B", 18)
    pdf.cell(0, 12, _ascii("Table of Contents"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Helvetica", "", 12)
    n = 0
    for kind, payload in BLOCKS:
        if kind == "h1":
            n += 1
            pdf.cell(10, 9, _ascii(f"{n}."))
            pdf.cell(0, 9, _ascii(payload), new_x="LMARGIN", new_y="NEXT")

    # ---- Body ----
    def write_table(headers, rows):
        ncol = len(headers)
        # weight last text-heavy column wider when 3 cols of provenance
        widths = [EPW / ncol] * ncol
        if ncol == 3 and any(len(str(r[-1])) > 40 for r in rows):
            widths = [EPW * 0.26, EPW * 0.18, EPW * 0.56]
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_fill_color(*NAVY)
        pdf.set_text_color(255, 255, 255)
        line_h = 5
        # header heights
        hh = line_h * max(
            1,
            max(len(pdf.multi_cell(widths[i], line_h, _ascii(str(headers[i])),
                                   dry_run=True, output="LINES", border=0))
                for i in range(ncol)))
        x0, y0 = pdf.get_x(), pdf.get_y()
        for i in range(ncol):
            x = x0 + sum(widths[:i])
            pdf.set_xy(x, y0)
            pdf.multi_cell(widths[i], hh / max(1, hh // line_h), _ascii(str(headers[i])),
                           border=0, align="L", fill=True, max_line_height=line_h)
        pdf.rect(x0, y0, EPW, hh, style="F") if False else None
        pdf.set_xy(x0, y0 + hh)
        pdf.set_text_color(0, 0, 0)
        pdf.set_font("Helvetica", "", 9)
        fill = False
        for r in rows:
            cells = [_ascii(str(c)) for c in r]
            heights = []
            for i in range(ncol):
                lines = pdf.multi_cell(widths[i], line_h, cells[i],
                                       dry_run=True, output="LINES", border=0)
                heights.append(max(1, len(lines)))
            rh = line_h * max(heights)
            if pdf.get_y() + rh > pdf.page_break_trigger:
                pdf.add_page()
            x0, y0 = pdf.get_x(), pdf.get_y()
            pdf.set_fill_color(*(LIGHT if fill else (255, 255, 255)))
            pdf.rect(x0, y0, EPW, rh, style="F")
            for i in range(ncol):
                x = x0 + sum(widths[:i])
                pdf.set_xy(x, y0)
                pdf.multi_cell(widths[i], line_h, cells[i], border=0,
                               align="L", max_line_height=line_h)
            pdf.set_xy(x0, y0 + rh)
            # column separators / outer border
            pdf.set_draw_color(*LIGHT)
            pdf.rect(x0, y0, EPW, rh)
            fill = not fill
        pdf.ln(3)

    pdf.add_page()
    for kind, payload in BLOCKS:
        if kind == "h1":
            if pdf.get_y() > pdf.page_break_trigger - 40:
                pdf.add_page()
            pdf.ln(2)
            pdf.set_text_color(*NAVY)
            pdf.set_font("Helvetica", "B", 17)
            pdf.multi_cell(0, 9, _ascii(payload))
            pdf.set_draw_color(*ACCENT)
            pdf.set_line_width(0.5)
            pdf.line(pdf.l_margin, pdf.get_y() + 1, pdf.w - pdf.r_margin,
                     pdf.get_y() + 1)
            pdf.set_line_width(0.2)
            pdf.ln(5)
        elif kind == "h2":
            pdf.ln(1)
            pdf.set_text_color(*ACCENT)
            pdf.set_font("Helvetica", "B", 12.5)
            pdf.multi_cell(0, 7, _ascii(payload))
            pdf.ln(1)
        elif kind == "h3":
            pdf.set_text_color(*NAVY)
            pdf.set_font("Helvetica", "B", 11)
            pdf.multi_cell(0, 6, _ascii(payload))
            pdf.ln(0.5)
        elif kind == "p":
            pdf.set_text_color(20, 20, 20)
            pdf.set_font("Helvetica", "", 10.5)
            pdf.multi_cell(0, 5.4, _ascii(payload))
            pdf.ln(2)
        elif kind == "note":
            pdf.ln(1)
            pdf.set_font("Helvetica", "", 10)
            txt = _ascii(payload)
            lines = pdf.multi_cell(EPW - 8, 5.2, txt, dry_run=True,
                                   output="LINES", border=0)
            bh = 5.2 * len(lines) + 6
            if pdf.get_y() + bh > pdf.page_break_trigger:
                pdf.add_page()
            x0, y0 = pdf.get_x(), pdf.get_y()
            pdf.set_fill_color(*NOTE_BG)
            pdf.rect(x0, y0, EPW, bh, style="F")
            pdf.set_fill_color(*ACCENT)
            pdf.rect(x0, y0, 1.5, bh, style="F")
            pdf.set_xy(x0 + 5, y0 + 3)
            pdf.set_text_color(60, 50, 10)
            pdf.multi_cell(EPW - 8, 5.2, txt)
            pdf.set_xy(x0, y0 + bh)
            pdf.ln(3)
        elif kind == "bul":
            pdf.set_text_color(20, 20, 20)
            pdf.set_font("Helvetica", "", 10.5)
            for it in payload:
                if pdf.get_y() > pdf.page_break_trigger - 10:
                    pdf.add_page()
                x = pdf.get_x()
                pdf.set_text_color(*ACCENT)
                pdf.cell(5, 5.2, _ascii("-"))
                pdf.set_text_color(20, 20, 20)
                pdf.set_x(x + 5)
                pdf.multi_cell(EPW - 5, 5.2, _ascii(it))
                pdf.ln(0.8)
            pdf.ln(1.5)
        elif kind == "num":
            pdf.set_text_color(20, 20, 20)
            pdf.set_font("Helvetica", "", 10.5)
            for i, it in enumerate(payload):
                if pdf.get_y() > pdf.page_break_trigger - 10:
                    pdf.add_page()
                x = pdf.get_x()
                pdf.set_text_color(*ACCENT)
                pdf.set_font("Helvetica", "B", 10.5)
                pdf.cell(7, 5.2, _ascii(f"{i+1}."))
                pdf.set_font("Helvetica", "", 10.5)
                pdf.set_text_color(20, 20, 20)
                pdf.set_x(x + 7)
                pdf.multi_cell(EPW - 7, 5.2, _ascii(it))
                pdf.ln(0.8)
            pdf.ln(1.5)
        elif kind == "table":
            headers, rows = payload
            if pdf.get_y() > pdf.page_break_trigger - 30:
                pdf.add_page()
            write_table(headers, rows)
        elif kind == "img":
            ipath, caption = payload
            if Path(ipath).is_file():
                if pdf.get_y() > pdf.page_break_trigger - 90:
                    pdf.add_page()
                iw = EPW * 0.62
                x = pdf.l_margin + (EPW - iw) / 2
                pdf.image(ipath, x=x, w=iw)
                pdf.ln(2)
                pdf.set_font("Helvetica", "I", 8.5)
                pdf.set_text_color(*GREY)
                pdf.multi_cell(0, 4.5, _ascii(caption), align="C")
                pdf.ln(2)
            else:
                pdf.set_font("Helvetica", "I", 9)
                pdf.set_text_color(*GREY)
                pdf.multi_cell(0, 5, _ascii(
                    f"[Figure not embedded - file not found: {ipath}]"))
        elif kind == "pb":
            pdf.add_page()
        elif kind == "rule":
            pdf.ln(2)

    pdf.output(str(path))


if __name__ == "__main__":
    md_path = HERE / "Project_Proposal.md"
    pdf_path = HERE / "Project_Proposal.pdf"
    md_path.write_text(render_markdown(), encoding="utf-8")
    print(f"wrote {md_path}")
    render_pdf(pdf_path)
    print(f"wrote {pdf_path}")
