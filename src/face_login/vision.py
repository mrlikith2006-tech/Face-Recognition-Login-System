from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .config import (
    DEFAULT_CONFIDENCE_THRESHOLD,
    FACE_SIZE,
    LABELS_PATH,
    MODEL_PATH,
    SAMPLES_DIR,
)


class VisionDependencyError(RuntimeError):
    """Raised when OpenCV or the LBPH recognizer dependency is unavailable."""


@dataclass(frozen=True)
class Prediction:
    accepted: bool
    user_id: int | None
    confidence: float | None
    message: str


def require_cv2():
    try:
        import cv2
    except ImportError as exc:
        raise VisionDependencyError(
            "OpenCV is required. Install dependencies with: pip install -r requirements.txt"
        ) from exc
    return cv2


class FaceRecognizer:
    def __init__(
        self,
        samples_dir: str | Path = SAMPLES_DIR,
        model_path: str | Path = MODEL_PATH,
        labels_path: str | Path = LABELS_PATH,
        threshold: float = DEFAULT_CONFIDENCE_THRESHOLD,
    ) -> None:
        self.samples_dir = Path(samples_dir)
        self.model_path = Path(model_path)
        self.labels_path = Path(labels_path)
        self.threshold = threshold
        self.samples_dir.mkdir(parents=True, exist_ok=True)
        self.model_path.parent.mkdir(parents=True, exist_ok=True)

        cv2 = require_cv2()
        cascade_path = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
        self.face_cascade = cv2.CascadeClassifier(str(cascade_path))
        if self.face_cascade.empty():
            raise VisionDependencyError("Could not load OpenCV frontal face detector.")

    def create_recognizer(self):
        cv2 = require_cv2()
        if not hasattr(cv2, "face") or not hasattr(cv2.face, "LBPHFaceRecognizer_create"):
            raise VisionDependencyError(
                "LBPH face recognition requires opencv-contrib-python. "
                "Install dependencies with: pip install -r requirements.txt"
            )
        return cv2.face.LBPHFaceRecognizer_create(radius=1, neighbors=8, grid_x=8, grid_y=8)

    def detect_faces(self, frame) -> list[tuple[int, int, int, int]]:
        cv2 = require_cv2()
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.equalizeHist(gray)
        faces = self.face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.2,
            minNeighbors=5,
            minSize=(80, 80),
        )
        return sorted([tuple(map(int, face)) for face in faces], key=lambda item: item[2] * item[3], reverse=True)

    def extract_face(self, frame, box: tuple[int, int, int, int]):
        cv2 = require_cv2()
        x, y, width, height = box
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        face = gray[y : y + height, x : x + width]
        face = cv2.equalizeHist(face)
        return cv2.resize(face, FACE_SIZE)

    def save_sample(self, user_id: int, face_image) -> Path:
        cv2 = require_cv2()
        user_dir = self.samples_dir / str(user_id)
        user_dir.mkdir(parents=True, exist_ok=True)
        index = len(list(user_dir.glob("*.png"))) + 1
        sample_path = user_dir / f"sample_{index:03d}.png"
        cv2.imwrite(str(sample_path), face_image)
        return sample_path

    def train(self) -> int:
        cv2 = require_cv2()
        recognizer = self.create_recognizer()
        faces = []
        labels = []

        for user_dir in sorted(self.samples_dir.iterdir()):
            if not user_dir.is_dir() or not user_dir.name.isdigit():
                continue
            label = int(user_dir.name)
            for image_path in sorted(user_dir.glob("*.png")):
                image = cv2.imread(str(image_path), cv2.IMREAD_GRAYSCALE)
                if image is None:
                    continue
                faces.append(cv2.resize(image, FACE_SIZE))
                labels.append(label)

        if not faces:
            raise ValueError("No face samples found. Enroll at least one user before training.")

        import numpy as np

        recognizer.train(faces, np.array(labels, dtype="int32"))
        recognizer.write(str(self.model_path))
        self.labels_path.write_text(json.dumps({"user_ids": sorted(set(labels))}, indent=2), encoding="utf-8")
        return len(faces)

    def predict(self, frame) -> Prediction:
        if not self.model_path.exists():
            return Prediction(False, None, None, "Model not trained yet.")

        faces = self.detect_faces(frame)
        if not faces:
            return Prediction(False, None, None, "No face detected.")

        recognizer = self.create_recognizer()
        recognizer.read(str(self.model_path))
        face_image = self.extract_face(frame, faces[0])
        label, confidence = recognizer.predict(face_image)
        confidence = float(confidence)

        if confidence <= self.threshold:
            return Prediction(True, int(label), confidence, "Authorized user recognized.")
        return Prediction(False, None, confidence, "Face did not match an authorized user.")

