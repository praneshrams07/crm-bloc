# CRM Automation (FastAPI + Streamlit + n8n)

A local-first CRM system that ingests leads from Google Sheets via n8n, stores them in MySQL, and provides a Streamlit console for sales caller management and lead visibility.

## Setup Instructions

### Prerequisites
- Python 3.10+
- MySQL running locally (user: `root`, password: empty, database: `crm`)

### Backend (FastAPI)
```bash
cd crm-project/backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Initialize database and tables
python -m app.init_db

# Start API
uvicorn src.main:app --reload
```

### Frontend (Streamlit)
```bash
cd crm-project/frontend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Start UI
streamlit run app.py
```

## Screenshot of Automation Workflow

![Automation Workflow](docs/automation-workflow.png)

## Architecture (Detailed)

### High-Level Flow
1. A new row is added to Google Sheets.
2. n8n’s Google Sheets Trigger detects the row.
3. n8n sends a JSON payload to the FastAPI `POST /leads` endpoint.
4. FastAPI validates the payload and persists it to MySQL via SQLAlchemy.
5. Streamlit reads from the same MySQL database to display callers and leads.

### Component Responsibilities
- **Google Sheets**: Source of truth for raw lead intake.
- **n8n**: Automation layer that watches Sheets and posts structured data to the API.
- **FastAPI (backend)**:
  - API boundary for lead creation (`POST /leads`).
  - Validation via Pydantic schemas.
  - Persistence via SQLAlchemy ORM.
  - Optional assignment logic hook (state-based and daily limits).
- **MySQL (local)**:
  - Stores leads, callers, and daily assignment counts.
  - Acts as the shared source for both API writes and UI reads.
- **Streamlit (frontend)**:
  - CRUD-like UI for callers.
  - Monitoring view for leads and assignments.

### Backend Module Layout
- `app/main.py`: App factory, router registration, and table creation on startup.
- `app/db.py`: Database engine, session factory, and dependency injection.
- `app/models.py`: SQLAlchemy ORM models and relationships.
- `app/schemas.py`: Request/response schemas for API validation.
- `app/crud.py`: Database persistence functions for leads.
- `app/api/leads.py`: Lead creation endpoint.
- `app/services/assignment.py`: Assignment rules (state + daily limit).

### Data Flow and Contracts
- **Input contract**: JSON payload mapped from Sheets columns.
- **Persistence contract**: ORM models define nullable and required fields.
- **Output contract**: API returns the created lead with `id` and `timestamp`.
- **UI contract**: Streamlit reads from the same DB and renders derived fields like “Remaining Capacity”.

### Concurrency and Determinism
- Assignment selection uses deterministic ordering (today’s count then caller id).
- Daily utilization is computed from `daily_assignment_counts` for today.
- The Streamlit UI uses explicit refresh to avoid stale reads.

## Development Logic and Database Structure

### Application Logic
- **FastAPI** exposes a `POST /leads` endpoint to accept new lead records.
- **Streamlit** provides a simple CRM console:
  - Add sales callers
  - Edit caller info
  - View leads and assignments
- **Assignment logic** (in `app/services/assignment.py`) supports strict state-based matching and daily limits.

### Database Tables
- **leads**
  - `id`, `name`, `phone`, `city`, `state`, `source`, `timestamp`
  - `assigned_caller_id` (FK → `sales_callers.id`)
- **sales_callers**
  - `id`, `name`, `role`, `languages`, `assigned_states`, `daily_limit`
- **daily_assignment_counts**
  - `id`, `caller_id` (FK → `sales_callers.id`), `date`, `count`

## How Automation Is Triggered

- n8n uses a **Google Sheets Trigger** on “Row Added”.
- Each new row is posted to the FastAPI endpoint:
  - `POST http://localhost:8000/leads`
- The request body maps sheet columns to API fields:
```json
{
  "name": "={{$json['Name']}}",
  "phone": "={{$json['Phone']}}",
  "city": "={{$json['City']}}",
  "state": "={{$json['State']}}",
  "source": "={{$json['Source']}}"
}
```

## What I Would Improve With More Time
- Add **authentication** for API + Streamlit console
- Implement **role-based permissions** for caller management
- Add **search, filtering, and export** tools in the leads view
- Add **assignment audit logs** and retries for failed dispatches
- Move assignment logic into a **background job queue**
- Add **migrations** (Alembic) instead of auto-creating tables

---

Local-only setup optimized for demo and development.
