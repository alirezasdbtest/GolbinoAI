# Globino
Blood cell detection (YOLO) and 5-class WBC classification, served with FastAPI and Kafka.

**Educational project, not a medical device.**

## Setup
Model weights are not in the repository. Copy `.env.example` to `.env` and set `DET_MODEL` and `CLS_MODEL`.

## Run with Docker (Kafka included)
    docker compose up --build
Open http://localhost:8000

## Run without Docker (no Kafka), Python 3.10+
    python -m venv .venv
    source .venv/bin/activate        # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    uvicorn app.api:app

## Architecture
Browser → FastAPI → Kafka topic `globino.jobs` → worker (YOLO + classifier) → `data/` → browser polls the result.

## Accuracy (classifier cls3)
| Test set | Accuracy |
|---|---|
| Raabin TestA | 98.5% |
| Raabin TestB | 98.9% |
| PBC test (same source as training data) | 99.8% |
| LISC, unseen lab, end to end | 68.6% |

## Limitations
- Accuracy drops sharply on images from a new lab or stain.
- Blasts and immature cells are not recognised; they get one of the five classes.
