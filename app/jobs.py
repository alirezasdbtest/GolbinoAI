import json
from pathlib import Path

from dotenv import load_dotenv
from PIL import Image

load_dotenv()
DATA = Path(__file__).resolve().parent.parent / "data"
DATA.mkdir(exist_ok=True)
TOPIC = "globino.jobs"
_model = None


def save_result(job_id, data):
    tmp = DATA / f"{job_id}.tmp"
    tmp.write_text(json.dumps(data))
    tmp.replace(DATA / f"{job_id}.json")


def process(job_id):
    global _model
    try:
        if _model is None:
            from app.inference import Globino
            _model = Globino()
        with Image.open(DATA / f"{job_id}.input") as img:
            out, result = _model.predict(img)
        out.save(DATA / f"{job_id}.png")
        save_result(job_id, {"status": "done", **result})
    except Exception as e:
        save_result(job_id, {"status": "error", "detail": str(e)})
