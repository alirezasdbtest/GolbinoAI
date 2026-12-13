import asyncio
import io
import json
import os
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import FileResponse
from PIL import Image

from app.jobs import DATA, TOPIC, process, save_result

KAFKA = os.getenv("KAFKA_URL")  # empty -> process inside the API (step 2)
lock = asyncio.Lock()
producer = None


@asynccontextmanager
async def lifespan(app):
    global producer
    if KAFKA:
        from aiokafka import AIOKafkaProducer
        producer = AIOKafkaProducer(bootstrap_servers=KAFKA)
        await producer.start()
    yield
    if producer:
        await producer.stop()


app = FastAPI(title="Globino", lifespan=lifespan)


@app.get("/")
def home():
    return FileResponse(DATA.parent / "web" / "index.html")


@app.post("/analyze", status_code=202)
async def analyze(file: UploadFile):
    raw = await file.read(10_000_001)
    if len(raw) > 10_000_000:
        raise HTTPException(413, "File is larger than 10 MB")
    try:
        Image.open(io.BytesIO(raw)).verify()
    except Exception:
        raise HTTPException(400, "Not a valid image")

    job_id = str(uuid.uuid4())
    (DATA / f"{job_id}.input").write_bytes(raw)
    save_result(job_id, {"status": "pending"})
    if producer:
        await producer.send_and_wait(TOPIC, job_id.encode())
    else:
        async with lock:
            await asyncio.to_thread(process, job_id)
    return {"job_id": job_id}


@app.get("/jobs/{job_id}")
def job(job_id: uuid.UUID):
    path = DATA / f"{job_id}.json"
    if not path.exists():
        raise HTTPException(404, "Job not found")
    return json.loads(path.read_text())


@app.get("/jobs/{job_id}/image")
def image(job_id: uuid.UUID):
    path = DATA / f"{job_id}.png"
    if not path.exists():
        raise HTTPException(404, "Image not ready")
    return FileResponse(path)
