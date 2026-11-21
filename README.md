# Internal Company AI Knowledge Assistant

A secure, production-oriented internal AI assistant enabling employees to ask natural-language questions about company documents with strict role-based and department-level access control, human review workflows, and verifiable source citations.

---

## 1. Key Features

- **Permission-Aware RAG:** Enforces deny-by-default retrieval. Restricted departmental chunks are never exposed or passed to the LLM context.
- **Verifiable Citations:** Answers include exact document versions, page numbers, section titles, and source excerpts.
- **Document Management & Validation:** Supports PDF, DOCX, TXT, CSV, and XLSX formats with checksumming and size validation.
- **Review & Approval Lifecycle:** Documents follow an auditable lifecycle (`uploaded` -> `processing` -> `pending_review` -> `approved` -> `indexed`) with anti-self-approval enforcement.
- **Role-Based Access Control (RBAC):** Distinct permissions for `Employee`, `Department Manager`, `Designated Reviewer`, and `Administrator`.
- **Audit Trails & Feedback:** Logs authentication events, uploads, review decisions, and permission modifications with employee feedback ratings.
- **AI Evaluation Harness:** Built-in benchmarking suite measuring answer accuracy, latency percentiles (p50/p95), refusal rates, and zero unauthorized disclosure.

---

## 2. Technology Stack

- **Backend:** Python 3.12+, FastAPI, SQLAlchemy 2.x, Alembic, Psycopg 3, Pydantic v2, Argon2 password hashing.
- **Frontend:** React 19, TypeScript, Vite, Tailwind CSS v4, Lucide Icons.
- **Database & Storage:** PostgreSQL / SQLite (with Alembic migrations) and local protected document storage.
- **Testing:** `pytest`, `httpx` (async client), zero-cost deterministic `MockAIProvider` for repeatable CI/CD test runs.

---

## 3. Quickstart & Local Setup

### Prerequisites
- Python 3.12+ (or 3.13)
- Node.js 20+ & npm

### Backend Setup
1. Open a terminal in `./backend`:
   ```bash
   pip install -r requirements.txt
   ```
2. Run database migrations:
   ```bash
   alembic upgrade head
   ```
3. Seed default roles, departments, and initial administrative users:
   ```bash
   python -m app.db.seed
   ```
4. Start the backend development server:
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```
   API Docs available at: `http://localhost:8000/api/v1/docs`

### Frontend Setup
1. Open a terminal in `./frontend`:
   ```bash
   npm install
   ```
2. Start the Vite development server:
   ```bash
   npm run dev
   ```
3. Open `http://localhost:5173` in your browser.

---

## 4. Default Seed Credentials (Development & Testing)

| Role | Email | Password | Department |
|---|---|---|---|
| **Administrator** | `admin@company.internal` | `AdminSecurePass123!` | Engineering / System |
| **Dept Manager** | `hrmanager@company.internal` | `ManagerSecure123!` | Human Resources |
| **Reviewer** | `reviewer@company.internal` | `ReviewerPass123!` | Legal & Compliance |
| **Employee** | `employee@company.internal` | `EmployeePass123!` | Engineering |

---

## 5. Automated Tests & Verification

Run the complete backend test suite:
```bash
cd backend
python -m pytest tests/ -v
```

Run the AI Evaluation Harness:
```bash
cd backend
python -m app.services.evaluation.runner
```

Run frontend production build verification:
```bash
cd frontend
npm run build
```

---

## 6. Docker Deployment

To launch PostgreSQL, FastAPI Backend, and Nginx Frontend in Docker:
```bash
docker compose up --build -d
```
The application will be accessible on port `80`.
