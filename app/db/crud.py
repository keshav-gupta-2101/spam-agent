from sqlalchemy.orm import Session
from sqlalchemy import Column, Integer, String, Float, DateTime, Text
from datetime import datetime

# Local imports
from .database import Base, engine

class AuditLog(Base):
    __tablename__ = "audit_log"
    
    id = Column(Integer, primary_key=True, index=True)
    email_id = Column(String, index=True)
    decision = Column(String)
    confidence = Column(Float)
    explanation = Column(Text)
    timestamp = Column(DateTime, default=datetime.utcnow)

class FeedbackLog(Base):
    __tablename__ = "feedback_log"
    
    id = Column(Integer, primary_key=True, index=True)
    email_id = Column(String, index=True)
    corrected_label = Column(String)
    reason = Column(Text)
    user_id = Column(String)
    timestamp = Column(DateTime, default=datetime.utcnow)

# Create tables in the database
Base.metadata.create_all(bind=engine)

def log_audit_decision(db: Session, email_id: str, decision: str, confidence: float, explanation: str):
    db_log = AuditLog(
        email_id=email_id,
        decision=decision,
        confidence=confidence,
        explanation=explanation
    )
    db.add(db_log)
    db.commit()
    db.refresh(db_log)
    return db_log

def log_feedback(db: Session, email_id: str, corrected_label: str, reason: str, user_id: str):
    db_feedback = FeedbackLog(
        email_id=email_id,
        corrected_label=corrected_label,
        reason=reason,
        user_id=user_id
    )
    db.add(db_feedback)
    db.commit()
    db.refresh(db_feedback)
    return db_feedback
