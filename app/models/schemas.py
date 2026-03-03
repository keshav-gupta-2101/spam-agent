from pydantic import BaseModel, EmailStr
from typing import Optional, List

class TriageRequest(BaseModel):
    email_raw: str

class TriageResponse(BaseModel):
    action: str
    email_id: str
    explanation: str
    spam_probability: float = 0.5
    features: List[str] = []

class FeedbackRequest(BaseModel):
    email_id: str
    corrected_label: str
    reason: str
    user_id: str

class ClassifyResult(BaseModel):
    label: str
    spam_probability: float
    features_top: List[str]
    model_version: str

class PolicyRequest(BaseModel):
    target: str
    policy_type: str # "allowlist" or "blocklist"

class HandleUncertainRequest(BaseModel):
    email_id: str
    clarification_questions: List[str]
