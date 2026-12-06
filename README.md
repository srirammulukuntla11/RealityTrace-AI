# RealityTrace AI

**AI-Powered Incident Reconstruction & Evidence Intelligence System**

RealityTrace AI analyzes multi-format digital evidence (PDF reports, text logs/messages, and images), extracts entities and timestamps, correlates related records, detects potential discrepancies for human review, reconstructs an explainable chronological timeline, maps an interactive relationship graph, and exports a ReportLab PDF investigation report.

> **Important Notice:** RealityTrace AI is an investigation-support system, not an automated judge. All extracted facts, inferred correlations, and potential contradictions require human verification.

---

## Technology Stack

- **Frontend:** React, Vite, TypeScript, Tailwind CSS, React Router, React Flow (`@xyflow/react`), Recharts, Lucide React
- **Backend:** Python, FastAPI, Pydantic, PyMongo
- **Extraction & Intelligence:** PyMuPDF (`fitz`), Tesseract OCR (`pytesseract`), Pillow, spaCy (`en_core_web_sm` with rule fallback), `dateparser`, RapidFuzz, scikit-learn (TF-IDF + cosine similarity), NetworkX
- **Database:** MongoDB Atlas
- **Reports:** ReportLab (PDF) & CSV inventory export

---

## Project Structure

```text
RealityTrace AI/
├── frontend/               # React + Vite + TypeScript dashboard
│   ├── src/
│   │   ├── components/     # Upload zone, Events, Contradictions, Timeline, Graph, Report panels
│   │   ├── layouts/        # App shell & sidebar navigation
│   │   ├── pages/          # Dashboard, Investigations, Create, Workspace, Evidence Viewer, Health
│   │   ├── services/       # Typed REST API client
│   │   ├── hooks/          # Health check hook
│   │   ├── types/          # TypeScript interfaces
│   │   └── utils/          # Formatting helpers
│   └── vercel.json         # SPA rewrite rules for static hosting
├── backend/
│   ├── app/
│   │   ├── api/            # Health, Dashboard, Investigations, Evidence, Processing, Events, Relationships, Contradictions, Timeline, Graph, Reports
│   │   ├── core/           # Config, logging, file upload security & path containment
│   │   ├── database/       # MongoDB Atlas PyMongo lifecycle & indexes
│   │   ├── models/         # MongoDB document builders & serializers
│   │   ├── schemas/        # Pydantic request/response contracts
│   │   └── services/       # Modular extraction, OCR, NLP, timestamps, events, correlation, contradictions, timeline, graph, reports
│   ├── tests/              # Pytest suite covering Stages 1–10
│   ├── uploads/            # Private uploaded evidence storage (gitignored, never publicly served)
│   ├── Procfile            # Production start command
│   └── requirements.txt
└── sample-data/
    ├── documents/          # Synthetic 6-file demonstration investigation
    └── README.md
```

---

## Local Development Setup

### Prerequisites
- Python 3.11+ (tested on Python 3.13)
- Node.js 20+ & npm
- MongoDB Atlas cluster URI
- **Tesseract OCR** (required for live image & scanned-PDF OCR):
  - Windows: Download and run the [UB-Mannheim Tesseract OCR installer](https://github.com/UB-Mannheim/tesseract/wiki) (installs to `C:\Program Files\Tesseract-OCR\tesseract.exe`), or set `TESSERACT_CMD` in `backend/.env`.
  - Linux/macOS: `sudo apt install tesseract-ocr` / `brew install tesseract`.

### 1. Backend Setup

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m spacy download en_core_web_sm
Copy-Item .env.example .env
# Edit backend/.env and set MONGODB_URI=mongodb+srv://...
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend Setup

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

Open `http://localhost:5173`.

---

## Running Automated Tests

### Backend Test Suite (`pytest`)
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

### Frontend Typecheck & Production Build
```powershell
cd frontend
npm run build
```

---

## Try the Synthetic Demo Investigation

1. Open `http://localhost:5173/investigations/new` and create a case (e.g., *Server Room B Audit*).
2. Open the **Evidence** tab and upload all 6 files from `sample-data/documents/` (`badge_access_log.txt`, `guard_chat_log.txt`, `security_incident_report.pdf`, `it_audit_summary.pdf`, `visitor_pass_photo.png`, `cctv_terminal_still.png`).
3. Click **Run Analysis**.
4. Inspect the **Events**, **Timeline** (including the separated **Unknown-Timestamp Events** section), **Graph** (click any node/edge), **Contradictions** (confirm/dismiss review flags), and **Report** (download PDF or CSV).

---

## Deployment Guide (No Docker Required)

- **Backend (Render / Railway / Fly / Python VM):**
  - Root directory: `backend`
  - Build command: `pip install -r requirements.txt && python -m spacy download en_core_web_sm`
  - Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
  - Attach a **persistent private disk** mounted to the directory configured in `UPLOAD_DIR` so uploaded evidence persists across restarts.
  - Set environment variables: `MONGODB_URI`, `MONGODB_DB_NAME`, `ALLOWED_ORIGINS` (your deployed frontend URL), `UPLOAD_DIR`, `MAX_UPLOAD_SIZE_MB`, `APP_ENV=production`.
- **Frontend (Vercel / Netlify):**
  - Root directory: `frontend`
  - Build command: `npm run build`
  - Output directory: `dist`
  - Set environment variable: `VITE_API_BASE_URL` (your deployed backend URL).
  - [frontend/vercel.json](frontend/vercel.json) handles React Router SPA rewrites automatically.
