"""Serve the checked-in course 36 review model on a local FastAPI app."""

from __future__ import annotations

from contextlib import asynccontextmanager
from hashlib import file_digest
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, Request
import joblib
from pydantic import BaseModel, ConfigDict, Field

from nlp.course73.benchmark import MODEL_PATH

LABELS = {0: "差评", 1: "好评"}


class Review(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    text: str = Field(min_length=1, max_length=200)


class Prediction(BaseModel):
    label_id: Literal[0, 1]
    label: str
    confidence: float = Field(ge=0, le=1)
    model_version: str


def create_app(path: Path = MODEL_PATH) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # Load once at startup from a trusted local training artifact.
        model = joblib.load(path)
        if set(model.classes_.tolist()) != set(LABELS):
            raise ValueError("Model label mapping is incompatible with this service.")
        with path.open("rb") as artifact:
            app.state.version = file_digest(artifact, "sha256").hexdigest()[:12]
        app.state.model = model
        yield

    app = FastAPI(lifespan=lifespan)

    @app.get("/health")
    def health(request: Request):
        return {"status": "ok", "model_version": request.app.state.version}

    @app.post("/predict", response_model=Prediction)
    def predict(review: Review, request: Request):
        model = request.app.state.model
        probabilities = model.predict_proba([review.text])[0]
        column = int(probabilities.argmax())
        label_id = int(model.classes_[column])
        return Prediction(
            label_id=label_id, label=LABELS[label_id], confidence=float(probabilities[column]),
            model_version=request.app.state.version,
        )

    return app


app = create_app()
