from sqlalchemy import Column, Integer, String, Text, DateTime, Float
from datetime import datetime
from .database import Base


class Interaction(Base):
    __tablename__ = "interactions"

    id = Column(Integer, primary_key=True, index=True)
    rep_name = Column(String(120), default="Field Rep")
    hcp_name = Column(String(200), nullable=False)
    hcp_specialty = Column(String(150), nullable=True)
    interaction_type = Column(String(50), default="Visit")  # Visit, Call, Email, Conference
    interaction_date = Column(DateTime, default=datetime.utcnow)
    topic_discussed = Column(Text, nullable=True)
    products_discussed = Column(String(300), nullable=True)
    samples_given = Column(String(300), nullable=True)
    sentiment = Column(String(30), nullable=True)  # Positive, Neutral, Negative
    follow_up_action = Column(Text, nullable=True)
    follow_up_date = Column(DateTime, nullable=True)
    raw_notes = Column(Text, nullable=True)  # original free-text/chat input
    ai_summary = Column(Text, nullable=True)  # LLM generated summary
    compliance_flag = Column(String(10), default="No")  # Yes/No
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
