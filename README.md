# IgTraval

AI travel planning web app built with React, FastAPI, LangChain, and LangGraph.

## Structure

```text
backend/
  app/
    agents/        LangGraph workflows and LangChain integration
    api/routes/    FastAPI route handlers
    core/          Settings and shared app infrastructure
    schemas/       Pydantic request/response models
frontend/
  src/
    api/           HTTP clients
    components/    Reusable UI components
    pages/         Page-level views
    styles/        Global CSS
```

## Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .
copy .env.example .env
uvicorn app.main:app --reload --port 8000
```

## Frontend

```powershell
cd frontend
npm install
npm run dev
```

The frontend expects the API at `http://localhost:8000` by default.

