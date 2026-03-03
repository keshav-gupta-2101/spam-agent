from typing import List

def generate_explanation(probability: float, features: List[str]) -> str:
    """
    Simulates an LLM 'explain' tool based on model predictions.
    In reality, this would interface with a local Llama-3/Mistral API,
    utilizing SHAP values to explain the Transformer output naturally.
    """
    if probability >= 0.90:
        return f"High probability of spam ({probability*100:.1f}%). Key indicators: {', '.join(features)}."
    elif probability <= 0.10:
        return f"Message appears safe ({probability*100:.1f}% spam score). Minimal risk indicators found."
    else:
        return f"Uncertain classification ({probability*100:.1f}%). Requires human review. Notable features: {', '.join(features)}."

def determine_clarification_questions(features: List[str]) -> List[str]:
    """
    Simulates the 'handle_uncertain' tool prompting the user for clarity.
    """
    questions = ["Is this sender known to your organization?"]
    if "suspicious_link" in features or "url_anomaly" in features:
        questions.append("Did you expect to receive a link from this sender at this time?")
    if "urgent_tone" in features:
        questions.append("Is the level of urgency typical for this sender?")
    if "domain_mismatch" in features:
        questions.append("Does the sender domain look correct given the sender's name?")
    return questions[:3]  # Return up to 3 questions
