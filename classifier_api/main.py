"""
classifier_api/main.py
────────────────────────────────────────────────────────────
Standalone FastAPI microservice for spam classification.
Exposes POST /classify used by the agent-api container.

Model: TF-IDF + Logistic Regression (joblib .pkl files).
Falls back to a sensible neutral response if models are missing.

Environment vars:
  MODEL_PATH      path to model.pkl       (default: /app/model.pkl)
  VECTORIZER_PATH path to vectorizer.pkl  (default: /app/vectorizer.pkl)
"""

import os
import joblib
import logging
from fastapi import FastAPI
from pydantic import BaseModel

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("classifier-api")

app = FastAPI(title="Spam Classifier API", version="1.0.0")

MODEL_PATH      = os.getenv("MODEL_PATH",      "/app/model.pkl")
VECTORIZER_PATH = os.getenv("VECTORIZER_PATH", "/app/vectorizer.pkl")

# ── Load models at startup ────────────────────────────────────────────────────
_vectorizer = None
_classifier = None

@app.on_event("startup")
def load_models():
    global _vectorizer, _classifier
    try:
        _vectorizer = joblib.load(VECTORIZER_PATH)
        _classifier = joblib.load(MODEL_PATH)
        logger.info("✓ Models loaded successfully.")
    except Exception as e:
        logger.error(f"Could not load models: {e}. Will return neutral fallback.")


# ── Request / Response schemas ────────────────────────────────────────────────
class ClassifyRequest(BaseModel):
    sender:     str = ""
    subject:    str = ""
    body_text:  str = ""
    message_id: str = ""

class ClassifyResponse(BaseModel):
    label:            str
    spam_probability: float
    features_top:     list[str]
    model_version:    str


# ── Classify endpoint ─────────────────────────────────────────────────────────
@app.post("/classify", response_model=ClassifyResponse)
def classify(request: ClassifyRequest):
    if _vectorizer is None or _classifier is None:
        return ClassifyResponse(
            label="UNCERTAIN",
            spam_probability=0.50,
            features_top=["models_not_loaded"],
            model_version="fallback-0.1"
        )

    text = f"{request.subject} {request.body_text} {request.sender}"
    X    = _vectorizer.transform([text])
    prob = float(_classifier.predict_proba(X)[0][1])   # P(spam)

    features = ["tfidf_logreg_inference"]
    if prob >= 0.80:
        features.append("high_confidence_spam")
    elif prob <= 0.20:
        features.append("high_confidence_ham")
    else:
        features.append("uncertain_band")

    return ClassifyResponse(
        label            = "SPAM" if prob >= 0.5 else "HAM",
        spam_probability = prob,
        features_top     = features,
        model_version    = "sklearn-tfidf-lr-v1.0"
    )


@app.get("/health")
def health():
    return {
        "status": "ok",
        "models_loaded": _vectorizer is not None and _classifier is not None
    }
