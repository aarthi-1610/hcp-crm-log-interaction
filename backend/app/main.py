from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List

from . import models, schemas
from .database import engine, get_db
from .langgraph_agent import run_agent

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI-First CRM - HCP Module API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {"status": "ok", "service": "HCP CRM Backend"}


# ---------------- Structured form endpoints ----------------

@app.post("/interactions", response_model=schemas.InteractionOut)
def create_interaction(payload: schemas.InteractionCreate, db: Session = Depends(get_db)):
    record = models.Interaction(**payload.dict())
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@app.get("/interactions", response_model=List[schemas.InteractionOut])
def list_interactions(db: Session = Depends(get_db)):
    return db.query(models.Interaction).order_by(models.Interaction.created_at.desc()).all()


@app.get("/interactions/{interaction_id}", response_model=schemas.InteractionOut)
def get_interaction(interaction_id: int, db: Session = Depends(get_db)):
    record = db.query(models.Interaction).filter(models.Interaction.id == interaction_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Interaction not found")
    return record


@app.put("/interactions/{interaction_id}", response_model=schemas.InteractionOut)
def update_interaction(interaction_id: int, payload: schemas.InteractionUpdate, db: Session = Depends(get_db)):
    record = db.query(models.Interaction).filter(models.Interaction.id == interaction_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Interaction not found")
    for field, value in payload.dict(exclude_unset=True).items():
        setattr(record, field, value)
    db.commit()
    db.refresh(record)
    return record


# ---------------- Conversational (LangGraph agent) endpoint ----------------

@app.post("/chat", response_model=schemas.ChatResponse)
def chat(payload: schemas.ChatRequest):
    result = run_agent(payload.message, payload.rep_name)
    return schemas.ChatResponse(reply=result["reply"])
