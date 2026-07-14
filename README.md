# AI-First CRM — HCP Module: Log Interaction Screen

An AI-first CRM module for Healthcare Professional (HCP) interaction logging, built for field representatives in the life-sciences/pharma domain. The "Log Interaction Screen" supports **two ways** of logging an interaction:

1. **Structured Form** — traditional fields (HCP name, specialty, type, sentiment, products, samples, follow-up).
2. **Conversational Chat** — the rep types a free-text note (e.g. *"Met Dr. Kumar, cardiologist, discussed CardioPlus dosage, gave 2 samples, positive response, follow up next Tuesday"*), and an AI agent extracts structured data and saves it automatically.

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React + Redux Toolkit, Google Inter font |
| Backend | Python, FastAPI |
| AI Agent | LangGraph (ReAct agent) |
| LLM | Groq — `llama-3.1-8b-instant` (lightweight, frequent calls) + `llama-3.3-70b-versatile` (heavier reasoning). See note below on model choice. |
| Database | MySQL (via SQLAlchemy + PyMySQL) |

## Architecture

```
React (Redux) UI
   |  form submit -> POST /interactions
   |  chat message -> POST /chat
   v
FastAPI backend
   |-- /interactions  (CRUD, structured form path)
   |-- /chat          (routes free text to the LangGraph agent)
   v
LangGraph ReAct Agent (Groq LLM)
   |-- log_interaction         (Tool 1 - required)
   |-- edit_interaction        (Tool 2 - required)
   |-- get_hcp_history
   |-- schedule_follow_up
   |-- summarize_weekly_interactions
   |-- flag_compliance_issue
   v
PostgreSQL / MySQL (Interaction table)
```

## LangGraph Agent — Role & Tools

The LangGraph agent acts as the reasoning layer behind the chat interface. When a rep sends a free-text message, the agent decides — based on intent — which tool to call, rather than the rep having to navigate a menu. This lets one conversational box handle logging, editing, history lookups, follow-up scheduling, weekly reporting, and compliance flagging.

1. **Log Interaction** *(required)* — Takes the rep's raw text, calls the Groq LLM to extract entities (HCP name, specialty, interaction type, topic, products, samples, sentiment, follow-up action/date), generates a short AI summary, and inserts a new row into the database.
2. **Edit Interaction** *(required)* — Takes an `interaction_id` plus a free-text description of the change (e.g. *"change sentiment to positive, follow up next Monday"*), runs the same LLM extraction, and updates only the fields that were mentioned.
3. **Get HCP History** — Looks up all past interactions for a named HCP so the rep can prep before a visit.
4. **Schedule Follow-up** — Sets/updates the follow-up action and date on an interaction (defaults to +7 days).
5. **Summarize Weekly Interactions** — Pulls a rep's interactions from the last 7 days and asks the LLM to produce a manager-ready summary.
6. **Flag Compliance Issue** *(bonus)* — Marks an interaction for compliance review with a reason (e.g. unusual sample quantity).

## Project Structure

```
hcp-crm/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app & routes
│   │   ├── models.py            # SQLAlchemy models
│   │   ├── schemas.py           # Pydantic request/response schemas
│   │   ├── database.py          # DB engine/session setup
│   │   └── langgraph_agent.py   # LangGraph agent + 6 tools
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── LogInteractionForm.jsx
│   │   │   ├── ChatInteractionPanel.jsx
│   │   │   └── InteractionList.jsx
│   │   ├── store/
│   │   │   ├── store.js
│   │   │   └── interactionsSlice.js
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
└── README.md
```

## How to Run

### Database Setup (MySQL)

Create the database once, using your local MySQL install:

```sql
mysql -u root -p
CREATE DATABASE hcp_crm;
```

Tables are created automatically by SQLAlchemy on first backend run — no manual schema needed.

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# edit .env and set:
#   GROQ_API_KEY=<your key from console.groq.com>
#   DATABASE_URL=mysql+pymysql://root:<your_mysql_password>@localhost:3306/hcp_crm

uvicorn app.main:app --reload --port 8000
```
Backend runs at `http://localhost:8000`. Interactive API docs: `http://localhost:8000/docs`.

### Frontend

```bash
cd frontend
npm install
npm run dev
```
Frontend runs at `http://localhost:5173`.

Optional: create `frontend/.env` with `VITE_API_BASE=http://localhost:8000` if the backend runs elsewhere.

### Getting a Groq API Key

1. Go to https://console.groq.com
2. Sign up / log in, create a new API key.
3. Paste it into `backend/.env` as `GROQ_API_KEY`.

## Example Chat Prompts to Try

- `Met Dr. Kumar, cardiologist, discussed CardioPlus dosage, gave 2 samples, positive response, follow up next Tuesday`
- `Show me history for Dr. Kumar`
- `Schedule a follow up for interaction 1, action: send updated dosage chart, in 3 days`
- `Give me my weekly summary`
- `Flag interaction 1 for compliance, samples given exceed monthly limit`

## Notes

- **Model choice**: The assignment specifies `gemma2-9b-it`, but Groq has decommissioned that model (confirmed via a live `model_decommissioned` error from the Groq API). The assignment explicitly allows `llama-3.3-70b-versatile` "for context" as an alternative, so this project uses currently-supported Groq models: `llama-3.1-8b-instant` for frequent/lightweight calls (entity extraction, agent reasoning) and `llama-3.3-70b-versatile` for the heavier weekly-summary task. This keeps the project fully functional on Groq's current model lineup while staying within the spirit of the assignment's LLM requirement.
- The app uses SQLAlchemy, so it works with MySQL, PostgreSQL, or SQLite just by changing `DATABASE_URL` — no code changes needed.
- CORS is open (`*`) for local development; restrict this before any real deployment.
