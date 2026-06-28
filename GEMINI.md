# IgTravel Instructions & Context (`GEMINI.md`)

This document serves as the foundational instruction manual and engineering context for the **IgTravel** repository. All future interactions and code modifications must adhere to the architecture, standards, and conventions documented below.

---

## 1. Project Overview

**IgTravel** (sometimes referred to as *IgTraval*) is an AI-powered travel planning application that generates personalized, highly-localized, multi-day itineraries. 

### Key Features
*   **Structured Itinerary Generation:** Leverages Large Language Models to draft an itinerary based on user constraints (destination, departure city, dates, budget, interests, and custom notes).
*   **Geocoding & Route Enrichment:** Uses the **Amap (AutoNavi) Web API** to retrieve exact geographical coordinates (longitude and latitude) for each activity and calculate real-world walking paths, durations, and distances between consecutive points of interest.
*   **Client-Side Customization:** Allows users to input their own API keys (for AI provider and Amap) directly inside the UI. These keys are persisted locally in `localStorage` and sent along with planning requests to bypass backend default credentials.
*   **Bi-lingual Support:** Supports English (`en`) and Simplified Chinese (`zh-CN`) for both UI controls and the generated itinerary output.

### Tech Stack
*   **Backend:** Python 3.11+, FastAPI, LangChain, LangGraph, Pydantic V2, Pydantic Settings, `httpx`, `pytest`, `ruff`.
*   **Frontend:** React 18, TypeScript 5, Vite, Lucide React (Icons), Vanilla CSS (custom styles).

---

## 2. Directory Structure & Architecture

```text
D:\Projects\Agents\IgTravel\
├── GEMINI.md               # Repo-wide system instructions (this file)
├── README.md                # General project description and setup
├── backend/
│   ├── app/
│   │   ├── agents/          # LangGraph workflows and LLM orchestration
│   │   ├── api/routes/      # FastAPI endpoints (health and travel)
│   │   ├── core/            # Config loading (Pydantic Settings) and core utilities
│   │   ├── schemas/         # Pydantic V2 models for requests/responses
│   │   └── services/        # Third-party integration (e.g., Amap API client)
│   ├── tests/               # Backend pytest test suite
│   └── pyproject.toml       # Python dependencies, metadata, ruff and pytest configs
└── frontend/
    ├── src/
    │   ├── api/             # HTTP clients communicating with backend
    │   ├── components/      # Reusable visual components (e.g., ItineraryResult)
    │   ├── pages/           # High-level views (e.g., TravelPlannerPage)
    │   ├── styles/          # Styling files (global.css using Vanilla CSS)
    │   ├── App.tsx          # Application entry shell
    │   └── main.tsx         # React bootstrap
    ├── package.json         # Node.js dependencies and run scripts
    └── tsconfig.json        # TypeScript compile configuration
```

### Backend Architecture & Data Flow

The core backend execution is modeled as a stateful graph using **LangGraph** in `app/agents/travel_graph.py`. The graph is composed of four distinct sequential steps:

1.  **`collect_requirements`**: Evaluates the incoming `TravelPlanRequest` and appends implicit fallback assumptions if the request is incomplete (e.g., missing specific dates, budget, or interests).
2.  **`generate_ai_itinerary`**: Assembles a system prompt enforcing a strict JSON output and invokes the LangChain chat model. The prompt requires that each activity follows a specific label format: `"Place Name: activity description"`.
3.  **`enrich_routes`**: Parses the activity places, geocodes them via the `AmapClient`, and fetches walking paths between successive items. Walking route metadata (distance in kilometers, duration in minutes) is formatted in the selected language and dynamically appended as route activities.
4.  **`finalize_tips`**: Automatically adds localized general safety and transit tips based on the selected target language.

---

## 3. Configuration & Environment Settings

The backend configuration is managed by `app/core/config.py` using `pydantic-settings`. It reads from `backend/.env` and maps the following variables:

```ini
# App Configuration
APP_NAME="IgTraval API"
APP_ENV="local"

# CORS Setup
BACKEND_CORS_ORIGINS='["http://localhost:5173"]'

# Third-party integrations
AMAP_API_KEY="your_amap_web_key"

# AI Provider Configurations
AI_PROVIDER="deepseek"                       # Options: 'deepseek' or 'openai'
AI_API_KEY="your_deepseek_api_key"
AI_BASE_URL="https://api.deepseek.com"
AI_MODEL="deepseek-v4-pro"

# OpenAI Fallback
OPENAI_API_KEY="your_openai_api_key"
OPENAI_MODEL="gpt-4o-mini"
```

### Client-Provided Credentials
If global keys (`AMAP_API_KEY`, `AI_API_KEY`) are missing from the backend `.env` file, the backend can extract user-provided credentials from the `user_settings` object in the incoming HTTP request payload. This allows client users to bring their own API keys.

---

## 4. Building, Running, and Testing

### Backend Setup & Commands

To set up, run, or test the FastAPI backend:

```powershell
# Navigate to backend directory
cd backend

# Create and activate Python virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Install package in editable development mode (including dev dependencies)
pip install -e ".[dev]"

# Copy and configure environment variables
cp .env.example .env

# Run FastAPI backend using Uvicorn
uvicorn app.main:app --reload --port 8000

# Run Pytest suite
pytest

# Run Ruff Code Linter
ruff check .

# Run Ruff Code Formatter
ruff format .
```

### Frontend Setup & Commands

To set up and run the React/Vite development server:

```powershell
# Navigate to frontend directory
cd frontend

# Install npm packages
npm install

# Start Vite local development server (runs on http://localhost:5173)
npm run dev

# Run TypeScript checking and compile a production build
npm run build
```

---

## 5. Engineering Standards & Conventions

### Strict Technical Integrity
*   **Do not bypass type systems:** In TypeScript, avoid using `any` casts. For Python, write explicit type hints for all variables, function arguments, and return values.
*   **Strict Pydantic Patterns:** Ensure that models use Pydantic V2 styles as defined in `app/schemas/travel.py`. Avoid legacy V1 methods (`.dict()`, `.json()`). Use `.model_dump()` and `.model_dump_json()`.

### Code Style & Formatting
*   **Backend PEP8:** Always run `ruff format .` and `ruff check . --fix` before completing backend modifications. Python line-length is constrained to `100` characters.
*   **Vanilla CSS Policy:** The frontend is strictly built with Vanilla CSS inside `frontend/src/styles/global.css`. **Do not introduce TailwindCSS or inline utility frameworks** unless explicitly instructed. Retain consistent design aesthetics, variables, and structural grid components.

### Error Handling
*   All backend operational errors must be wrapped in appropriate exception classes declared in `app/core/errors.py`:
    *   Use `AppConfigError` when required settings or API keys are missing.
    *   Use `ExternalServiceError` when downstream APIs (such as Amap API or LLM API providers) return failures, incorrect formatting, or timeout.
*   FastAPI route handlers are responsible for translating these exceptions into correct HTTP status codes (e.g., HTTP 502 Bad Gateway or HTTP 503 Service Unavailable).

### Testing & Mocking
*   **No Live Downstream network requests in tests:** All backend tests must use `pytest` mocking frameworks (like `monkeypatch` or custom fakes) to avoid making live calls to external providers (Amap, OpenAI, DeepSeek).
*   Any newly implemented features, endpoint modifications, or logic additions must include corresponding test suites in the `backend/tests/` directory to guarantee continuous validation and regression protection.
