# GolbinoAI

Blood cell counting and 5-class white blood cell classification from smear images, served with FastAPI and Kafka.

**Educational university project. Not a medical device.**

## Features
- Detection of RBCs, WBCs and platelets (YOLO)
- WBC classification: Neutrophil, Lymphocyte, Monocyte, Eosinophil, Basophil
- Low-confidence cells (below 0.7) are marked "Review"
- Web UI in Persian, REST API with docs at `/docs`

## Architecture
Browser → FastAPI → Kafka (`globino.jobs`) → worker (YOLO + classifier) → `data/` → browser polls the result

## Run with Docker
Model weights are not in the repository. Put `best.pt` (detector) and `cls5_best.pt` (classifier) in `models/`, then create `.env`:

    CLS_MODEL=./models/cls5_best.pt

Start:

    docker compose up --build

Open http://localhost:8000

## Run without Docker (no Kafka), Python 3.10+
    python -m venv .venv
    source .venv/bin/activate        # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    uvicorn app.api:app

## API
| Method | Path | Description |
|---|---|---|
| POST | `/analyze` | Upload an image (max 10 MB), returns `job_id` |
| GET | `/jobs/{job_id}` | Status and counts |
| GET | `/jobs/{job_id}/image` | Annotated image |

## Data
Classifier training: Raabin-WBC, PBC (Acevedo et al.), MLL23 and APL_AML. LISC was never used for training.

## Classifier accuracy
| Test set | cls3 (Raabin + PBC) | cls5 (+ MLL23, APL_AML) |
|---|---|---|
| Raabin TestA | 98.5% | 98.7% |
| Raabin TestB | 98.9% | 99.5% |
| PBC test | 99.8% | 99.9% |
| MLL23 test | 82.8% | 97.6% |
| APL_AML test (split by patient) | 91.7% | 96.4% |
| LISC, unseen source, end to end | 68.6% | 67.4% |

MLL23 and APL_AML are unseen data for cls3 but same-source test splits for cls5. MLL23 was split by image, not by patient.

## Limitations
- Accuracy can drop sharply on a new lab, stain or camera (see LISC).
- Blasts and immature cells are not recognised; they are forced into one of the five classes.
- No authentication or HTTPS. Do not upload real patient data.
