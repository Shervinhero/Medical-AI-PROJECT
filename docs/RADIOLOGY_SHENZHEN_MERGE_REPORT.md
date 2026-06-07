# Radiology Shenzhen TB Merge Report

Generated: 2026-06-01T19:27:28.176043+00:00

## Dataset statistics

| Class | Before | After | Delta |
|-------|--------|-------|-------|
| NORMAL | 5079 | 5405 | 326 |
| PNEUMONIA | 4245 | 4246 | 1 |
| TUBERCULOSIS | 697 | 1028 | 331 |

## Shenzhen integration

- **TB images added (net, after phash):** 335
- **NORMAL images added:** 326
- **PNEUMONIA images added:** 1
- **Perceptual-hash duplicates removed:** 17607
- **Version directory:** `v2_shenzhen_20260528`

## TUBERCULOSIS detection (TEST set)

| Metric | Before (pre-Shenzhen model) | After (retrained) |
|--------|---------------------------|-------------------|
| Precision | 0.9811 | 0.9157 |
| Recall | 0.9811 | 0.9744 |
| F1 | 0.9811 | 0.9441 |
| Support | 106 | 156 |

TB detection **did not improve** on the new held-out TEST split.

## Production model

- **Best architecture (val accuracy):** densenet121
- **`best.pt` replaced:** No (TEST metrics did not beat baseline)

Artifacts: `backend/models/radiology/best.pt`, `metadata.json`, `evaluation_report.json`
