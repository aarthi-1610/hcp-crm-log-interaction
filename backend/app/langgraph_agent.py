"""
LangGraph AI Agent for the HCP Interaction module.

Role of the agent:
    The agent sits between the field representative (via chat) and the CRM
    database. Instead of forcing the rep to fill a rigid form, the rep can
    type a free-text message like:
        "Met Dr. Kumar (cardiologist) today, discussed CardioPlus dosage,
         gave 2 samples, he seemed positive, follow up next Tuesday"
    The agent (a ReAct-style LangGraph agent) decides which tool to call
    (log, edit, fetch history, schedule follow-up, summarize, or flag for
    compliance), uses the Groq LLM to pull structured entities out of the
    free text, and returns a confirmation back to the rep. This keeps the
    "Log Interaction Screen" usable both as a structured form AND as a
    conversational interface, backed by the same tool layer.
"""
import os
import json
from datetime import datetime, timedelta
from typing import Optional

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.tools import tool
from langgraph.prebuilt import create_react_agent

from sqlalchemy.orm import Session
from .database import SessionLocal
from .models import Interaction

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

# NOTE ON MODEL CHOICE:
# The assignment specifies gemma2-9b-it, but Groq has decommissioned that
# model (confirmed via a live 400 "model_decommissioned" error from the
# Groq API on 2026-07-14). The assignment explicitly allows
# "llama-3.3-70b-versatile ... for context" as an alternative, so we use
# currently-supported Groq models instead:
#   - llama-3.1-8b-instant: fast/cheap model for frequent, lightweight
#     calls (entity extraction, and now the agent's own reasoning, to
#     conserve token quota).
#   - llama-3.3-70b-versatile: larger model reserved for less frequent,
#     higher-quality tasks (weekly summary report).
llm = ChatGroq(
    model="llama-3.1-8b-instant",
    groq_api_key=GROQ_API_KEY,
    temperature=0,
)

# A second, more capable model kept available for heavier reasoning /
# summarization tasks if the lightweight model isn't enough.
llm_large = ChatGroq(
    model="llama-3.3-70b-versatile",
    groq_api_key=GROQ_API_KEY,
    temperature=0,
)


def _extract_entities(raw_text: str) -> dict:
    """Use the LLM to pull structured fields out of free-text notes."""
    prompt = f"""You are a life-science CRM assistant. Extract structured fields
from the field rep's note below. Respond ONLY with valid JSON, no extra text.

Fields to extract (use null if not mentioned):
hcp_name, hcp_specialty, interaction_type (Visit/Call/Email/Conference),
topic_discussed, products_discussed, samples_given, sentiment (Positive/Neutral/Negative),
follow_up_action, follow_up_date (ISO date string or null)

Note: "{raw_text}"
"""
    response = llm.invoke(prompt)
    text = response.content.strip()
    # strip markdown fences if the model adds them
    text = text.replace("```json", "").replace("```", "").strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {}


# ---------------------------------------------------------------------------
# TOOL 1 (required): Log Interaction
# ---------------------------------------------------------------------------
@tool
def log_interaction(raw_text: str, rep_name: str = "Field Rep") -> str:
    """Log a new HCP interaction from free-text/chat input. Uses the LLM to
    extract entities (HCP name, topic, products, sentiment, follow-up etc.)
    and an AI-generated summary, then saves the record to the database.
    Use this whenever the rep describes a NEW meeting/call/interaction."""
    entities = _extract_entities(raw_text)

    summary_prompt = f"Summarize this HCP interaction note in 1-2 professional sentences for a CRM record: \"{raw_text}\""
    summary = llm.invoke(summary_prompt).content.strip()

    db: Session = SessionLocal()
    try:
        follow_up_date = None
        if entities.get("follow_up_date"):
            try:
                follow_up_date = datetime.fromisoformat(entities["follow_up_date"])
            except ValueError:
                follow_up_date = None

        record = Interaction(
            rep_name=rep_name,
            hcp_name=entities.get("hcp_name") or "Unknown HCP",
            hcp_specialty=entities.get("hcp_specialty"),
            interaction_type=entities.get("interaction_type") or "Visit",
            topic_discussed=entities.get("topic_discussed"),
            products_discussed=entities.get("products_discussed"),
            samples_given=entities.get("samples_given"),
            sentiment=entities.get("sentiment"),
            follow_up_action=entities.get("follow_up_action"),
            follow_up_date=follow_up_date,
            raw_notes=raw_text,
            ai_summary=summary,
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return f"Logged interaction #{record.id} with {record.hcp_name}. Summary: {summary}"
    finally:
        db.close()


# ---------------------------------------------------------------------------
# TOOL 2 (required): Edit Interaction
# ---------------------------------------------------------------------------
@tool
def edit_interaction(interaction_id: int, updates_text: str) -> str:
    """Edit/modify an already-logged interaction. Provide the interaction_id
    and a free-text description of what should change, e.g. 'change sentiment
    to Positive and set follow up to next Monday'. Uses the LLM to figure out
    which fields to update, then applies them to the existing DB record."""
    db: Session = SessionLocal()
    try:
        record = db.query(Interaction).filter(Interaction.id == interaction_id).first()
        if not record:
            return f"No interaction found with id {interaction_id}."

        entities = _extract_entities(updates_text)
        for field in [
            "hcp_name", "hcp_specialty", "interaction_type", "topic_discussed",
            "products_discussed", "samples_given", "sentiment", "follow_up_action",
        ]:
            if entities.get(field):
                setattr(record, field, entities[field])

        if entities.get("follow_up_date"):
            try:
                record.follow_up_date = datetime.fromisoformat(entities["follow_up_date"])
            except ValueError:
                pass

        record.updated_at = datetime.utcnow()
        db.commit()
        return f"Interaction #{interaction_id} updated successfully."
    finally:
        db.close()


# ---------------------------------------------------------------------------
# TOOL 3: Get HCP History
# ---------------------------------------------------------------------------
@tool
def get_hcp_history(hcp_name: str) -> str:
    """Fetch all past logged interactions for a given HCP by name, so the
    rep can see history before their next visit."""
    db: Session = SessionLocal()
    try:
        records = (
            db.query(Interaction)
            .filter(Interaction.hcp_name.ilike(f"%{hcp_name}%"))
            .order_by(Interaction.interaction_date.desc())
            .all()
        )
        if not records:
            return f"No past interactions found for {hcp_name}."
        lines = [
            f"#{r.id} | {r.interaction_date.date()} | {r.interaction_type} | {r.ai_summary or r.topic_discussed}"
            for r in records
        ]
        return "\n".join(lines)
    finally:
        db.close()


# ---------------------------------------------------------------------------
# TOOL 4: Schedule Follow-up
# ---------------------------------------------------------------------------
@tool
def schedule_follow_up(interaction_id: int, follow_up_action: str, days_from_now: int = 7) -> str:
    """Set or update the follow-up action and follow-up date for an existing
    interaction. days_from_now defaults to 7 if not specified by the rep."""
    db: Session = SessionLocal()
    try:
        record = db.query(Interaction).filter(Interaction.id == interaction_id).first()
        if not record:
            return f"No interaction found with id {interaction_id}."
        record.follow_up_action = follow_up_action
        record.follow_up_date = datetime.utcnow() + timedelta(days=days_from_now)
        db.commit()
        return f"Follow-up scheduled for interaction #{interaction_id} on {record.follow_up_date.date()}."
    finally:
        db.close()


# ---------------------------------------------------------------------------
# TOOL 5: Summarize Weekly Interactions
# ---------------------------------------------------------------------------
@tool
def summarize_weekly_interactions(rep_name: str = "Field Rep") -> str:
    """Summarize all interactions logged by a rep in the last 7 days. Useful
    for weekly reporting to a manager."""
    db: Session = SessionLocal()
    try:
        cutoff = datetime.utcnow() - timedelta(days=7)
        records = (
            db.query(Interaction)
            .filter(Interaction.rep_name == rep_name, Interaction.created_at >= cutoff)
            .all()
        )
        if not records:
            return f"No interactions logged by {rep_name} in the last 7 days."
        notes = "\n".join([f"- {r.hcp_name}: {r.ai_summary or r.topic_discussed}" for r in records])
        prompt = f"Write a concise weekly summary report for a pharma field rep manager based on these logged interactions:\n{notes}"
        return llm_large.invoke(prompt).content.strip()
    finally:
        db.close()


# ---------------------------------------------------------------------------
# TOOL 6 (bonus): Flag Compliance Issue
# ---------------------------------------------------------------------------
@tool
def flag_compliance_issue(interaction_id: int, reason: str) -> str:
    """Flag a logged interaction for compliance review, e.g. if sample
    quantity looks abnormal or off-label discussion is mentioned."""
    db: Session = SessionLocal()
    try:
        record = db.query(Interaction).filter(Interaction.id == interaction_id).first()
        if not record:
            return f"No interaction found with id {interaction_id}."
        record.compliance_flag = "Yes"
        record.raw_notes = (record.raw_notes or "") + f"\n[COMPLIANCE FLAG: {reason}]"
        db.commit()
        return f"Interaction #{interaction_id} flagged for compliance review: {reason}"
    finally:
        db.close()


TOOLS = [
    log_interaction,
    edit_interaction,
    get_hcp_history,
    schedule_follow_up,
    summarize_weekly_interactions,
    flag_compliance_issue,
]

AGENT_SYSTEM_PROMPT = """You are an AI assistant embedded in a pharma field rep's CRM app.
You have tools to log, edit, and look up HCP (Healthcare Professional) interactions.

Rules:
- Read the rep's message and decide which ONE tool best matches their intent.
- You MUST actually call that tool using a function/tool call. Never write
  a text response that merely describes, assumes, or guesses what a tool
  "would" return — always invoke the tool for real and wait for its result.
- Call the tool exactly once with the rep's message as input.
- As soon as a tool returns a result, immediately reply to the rep in plain,
  friendly language summarizing what the tool actually returned. Do NOT call
  another tool after that unless the rep's message clearly asked for
  multiple actions.
- Never call the same tool twice in a row with the same input.
- If no tool clearly applies, just answer directly without using a tool.
- Never use words like "assuming", "fictional", "for demonstration purposes",
  or "not provided" — you have real, working tools. Call them and report
  their real output.
"""

from langchain_core.messages import ToolMessage

agent_executor = create_react_agent(llm_large, TOOLS)


def _messages_have_tool_call(messages) -> bool:
    return any(isinstance(m, ToolMessage) for m in messages)


def run_agent(message: str, rep_name: str = "Field Rep") -> dict:
    """Entry point used by the FastAPI /chat endpoint."""
    today_str = datetime.utcnow().strftime("%A, %Y-%m-%d")
    contextual_message = f"[Today is {today_str}] [Rep: {rep_name}] {message}"

    result = agent_executor.invoke(
        {
            "messages": [
                ("system", AGENT_SYSTEM_PROMPT),
                ("user", contextual_message),
            ]
        },
        config={"recursion_limit": 50},
    )

    # Safety net: some smaller/faster models occasionally skip the tool call
    # and just describe what they *would* do (hedging with phrases like
    # "assuming" or "fictional"). If that happens, force a retry that makes
    # the tool call mandatory instead of returning a fabricated answer.
    if not _messages_have_tool_call(result["messages"]):
        retry_message = (
            f"{contextual_message}\n\n"
            "IMPORTANT: On your last attempt you did not actually call a tool "
            "and instead wrote a guess. Do not describe or assume any result. "
            "Call the correct tool for real right now."
        )
        result = agent_executor.invoke(
            {
                "messages": [
                    ("system", AGENT_SYSTEM_PROMPT),
                    ("user", retry_message),
                ]
            },
            config={"recursion_limit": 50},
        )

    final_message = result["messages"][-1]
    return {"reply": final_message.content}
