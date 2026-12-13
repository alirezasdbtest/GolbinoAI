import os
from collections import Counter
from pathlib import Path

import numpy as np
import timm
import torch
from dotenv import load_dotenv
from PIL import Image, ImageDraw, ImageOps
from torchvision import transforms as T
from ultralytics import YOLO

load_dotenv()
ROOT = Path(__file__).resolve().parent.parent
DET_MODEL = os.getenv("DET_MODEL") or str(ROOT / "models" / "best.pt")
CLS_MODEL = os.getenv("CLS_MODEL") or str(ROOT / "models" / "cls3_best.pt")
TARGET_BG = (224, 189, 177)      # same as training
CROP_FACTOR = 2.0762935514246026  # printed by the final notebook run


def normalize(img):
    a = np.asarray(img, np.float32)
    lum = a.mean(axis=2)
    bg = np.median(a[lum >= np.percentile(lum, 80)], axis=0)
    gain = np.clip(np.array(TARGET_BG, np.float32) / np.maximum(bg, 1), 0.6, 1.7)
    return Image.fromarray(np.clip(a * gain + 0.5, 0, 255).astype(np.uint8))


class Globino:
    def __init__(self, review_thr=0.7):
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.review_thr = review_thr
        self.det = YOLO(DET_MODEL)
        ck = torch.load(CLS_MODEL, map_location="cpu")
        self.classes = ck["classes"]
        self.cls = timm.create_model(ck["model_name"], num_classes=len(self.classes))
        self.cls.load_state_dict(ck["model"])
        self.cls.to(self.device).eval()
        self.tf = T.Compose([
            T.Resize((224, 224)), T.ToTensor(),
            T.Normalize((0.485, 0.456, 0.406), (0.229, 0.224, 0.225))])

    def _crop(self, img, box):
        x1, y1, x2, y2 = box
        side = max(1, int(max(x2 - x1, y2 - y1) * CROP_FACTOR))
        left, top = int((x1 + x2 - side) / 2), int((y1 + y2 - side) / 2)
        canvas = Image.new("RGB", (side, side), TARGET_BG)
        canvas.paste(img, (-left, -top))
        return canvas.resize((256, 256), Image.BICUBIC)

    @torch.inference_mode()
    def predict(self, image):
        """PIL image -> (annotated image, JSON-ready dict)"""
        original = ImageOps.exif_transpose(image).convert("RGB")
        img = normalize(original)
        r = self.det.predict(img, imgsz=640, conf=0.25, max_det=1000,
                             device=self.device, verbose=False)[0]
        out = original.copy()
        draw = ImageDraw.Draw(out)
        counts, wbc, cells = Counter(), Counter(), []

        for box, c in zip(r.boxes.xyxy.tolist(), r.boxes.cls.int().tolist()):
            name = r.names[c]
            counts[name] += 1
            if name != "WBC":
                draw.rectangle(box, outline="green" if name == "RBC" else "blue", width=2)
                continue
            x = self.tf(self._crop(img, box)).unsqueeze(0).to(self.device)
            p, i = self.cls(x).softmax(1)[0].max(0)
            label = self.classes[int(i)] if p >= self.review_thr else "Review"
            wbc[label] += 1
            cells.append({"label": label, "confidence": round(float(p), 4),
                          "box": [round(v, 1) for v in box]})
            draw.rectangle(box, outline="red", width=4)
            draw.text((box[0], max(0, box[1] - 14)), f"{label} {float(p):.2f}", fill="red")

        return out, {"counts": dict(counts), "wbc": dict(wbc), "cells": cells}
