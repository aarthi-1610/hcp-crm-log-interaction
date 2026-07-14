from pydantic import BaseModel, field_serializer
from typing import Optional
from datetime import datetime


class InteractionCreate(BaseModel):
    rep_name: Optional[str] = "Field Rep"
    hcp_name: str
    hcp_specialty: Optional[str] = None
    interaction_type: Optional[str] = "Visit"
    topic_discussed: Optional[str] = None
    products_discussed: Optional[str] = None
    samples_given: Optional[str] = None
    sentiment: Optional[str] = None
    follow_up_action: Optional[str] = None
    follow_up_date: Optional[datetime] = None
    raw_notes: Optional[str] = None


class InteractionUpdate(BaseModel):
    hcp_name: Optional[str] = None
    hcp_specialty: Optional[str] = None
    interaction_type: Optional[str] = None
    topic_discussed: Optional[str] = None
    products_discussed: Optional[str] = None
    samples_given: Optional[str] = None
    sentiment: Optional[str] = None
    follow_up_action: Optional[str] = None
    follow_up_date: Optional[datetime] = None
    raw_notes: Optional[str] = None


class InteractionOut(BaseModel):
    id: int
    rep_name: str
    hcp_name: str
    hcp_specialty: Optional[str]
    interaction_type: str
    interaction_date: datetime
    topic_discussed: Optional[str]
    products_discussed: Optional[str]
    samples_given: Optional[str]
    sentiment: Optional[str]
    follow_up_action: Optional[str]
    follow_up_date: Optional[datetime]
    raw_notes: Optional[str]
    ai_summary: Optional[str]
    compliance_flag: str

    # The DB stores naive UTC datetimes (MySQL has no timezone-aware type).
    # Without marking them as UTC here, the frontend's `new Date(...)` would
    # wrongly interpret them as local time, shifting displayed times by your
    # UTC offset (e.g. +5:30 for India). Appending "Z" fixes that.
    @field_serializer(
        "interaction_date", "follow_up_date", "created_at", "updated_at", check_fields=False
    )
    def serialize_as_utc(self, value: Optional[datetime]) -> Optional[str]:
        if value is None:
            return None
        return value.isoformat() + "Z"

    class Config:
        from_attributes = True


class ChatRequest(BaseModel):
    message: str
    rep_name: Optional[str] = "Field Rep"


class ChatResponse(BaseModel):
    reply: str
    tool_used: Optional[str] = None
    data: Optional[dict] = None
