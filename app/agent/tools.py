import httpx
import os
import joblib
from typing import Dict, Any

CLASSIFIER_API_URL = os.getenv("CLASSIFIER_API_URL", "http://localhost:8001/classify")
FEEDBACK_API_URL = os.getenv("FEEDBACK_API_URL", "http://localhost:8001/feedback")
POLICY_API_URL = os.getenv("POLICY_API_URL", "http://localhost:8001/policy")

# Lazy-load Local ML Fallback pipeline
_vectorizer = None
_classifier = None

def _get_local_model():
    global _vectorizer, _classifier
    if _vectorizer is None or _classifier is None:
        try:
            _vectorizer = joblib.load("vectorizer.pkl")
            _classifier = joblib.load("model.pkl")
        except Exception:
            pass
    return _vectorizer, _classifier

async def call_classify_api(parsed_email_json: Dict[str, Any]) -> Dict[str, Any]:
    """
    Calls the external Transformer API to classify the email.
    If unavailable, uses a local Scikit-Learn TF-IDF + LogisticRegression model.
    """
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(CLASSIFIER_API_URL, json=parsed_email_json, timeout=2.0)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError:
            vec, clf = _get_local_model()
            if vec and clf:
                # Use real local ML Inference
                text = parsed_email_json.get("body_text", "") + " " + parsed_email_json.get("subject", "")
                X = vec.transform([text])
                prob = clf.predict_proba(X)[0][1] # Probability of class 1 (Spam)
                
                features = ["local_tf_idf_inference"]
                if prob >= 0.80: 
                    features.append("high_confidence_spam")
                elif prob <= 0.20: 
                    features.append("high_confidence_ham")
                else:
                    features.append("uncertain_band")
                
                return {
                    "label": "SPAM" if prob >= 0.5 else "HAM",
                    "spam_probability": prob,
                    "features_top": features,
                    "model_version": "local-sklearn-1.0"
                }

            # Absolute Disaster Fallback 
            return {
                "label": "UNCERTAIN",
                "spam_probability": 0.50,
                "features_top": ["api_connection_error", "models_missing"],
                "model_version": "fallback-0.1"
            }

async def call_feedback_api(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Submits user corrections to the Feedback/Active Learning pipeline.
    """
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(FEEDBACK_API_URL, json=payload, timeout=5.0)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError:
            return {"status": "fallback_success_mock"}

async def call_policy_api(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Applies allowlist/blocklist configurations for specific senders or domains.
    """
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(POLICY_API_URL, json=payload, timeout=5.0)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError:
            return {"status": "fallback_success_mock"}
