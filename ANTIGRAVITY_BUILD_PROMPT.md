# RealityTrace AI
## Antigravity Development Master Prompt

You are a senior full-stack engineer, AI/ML engineer, software architect and UI/UX designer.

Your task is to build a complete, professional, production-quality application named **RealityTrace AI – AI-Powered Incident Reconstruction & Evidence Intelligence System**.

This project is being developed for BUILDFEST 2026, a national-level student hackathon.

The developer is participating individually. The project must demonstrate genuine technical implementation, originality, practical usefulness and a polished user experience.

---

# 1. FIRST: READ THE PROJECT DOCUMENTATION

Before writing any code, carefully read:

1. SRS.md
2. IMPLEMENTATION.md
3. ANTIGRAVITY_BUILD_PROMPT.md

Understand the project requirements, architecture, features, technology choices and implementation stages.

The SRS is the source of truth for functionality.

The implementation plan defines the development sequence.

Do not ignore, replace or contradict these documents.

Do not immediately generate the entire application in one uncontrolled operation.

First inspect the project folder and prepare an implementation checklist.

---

# 2. PROJECT VISION

RealityTrace AI is an intelligent evidence analysis and incident reconstruction platform.

Users should be able to upload multiple pieces of evidence, including documents, images and reports.

The system analyzes the uploaded evidence, extracts relevant information, identifies possible relationships and contradictions, and reconstructs an explainable chronological timeline.

The core innovation is:

**Transform disconnected digital evidence into an interconnected, explainable incident timeline.**

This must be a genuinely working system, not a static dashboard or an AI chatbot wrapper.

---

# 3. MANDATORY TECHNOLOGY STACK

## Frontend
- React
- Vite
- TypeScript
- Tailwind CSS
- React Router
- React Flow
- Recharts
- Lucide React

## Backend
- Python
- FastAPI
- Pydantic
- PyMongo

## AI / ML / Processing
- Tesseract OCR
- pytesseract
- PyMuPDF
- spaCy
- dateparser
- RapidFuzz
- scikit-learn
- NetworkX

## Database
- MongoDB Atlas
- MongoDB collections

## PDF
- ReportLab

Use stable, compatible package versions.

Do not introduce unnecessary frameworks or infrastructure.

---

# 4. IMPORTANT DEVELOPMENT CONSTRAINTS

Follow these rules strictly:

1. Do not use Docker.
2. Do not introduce PostgreSQL.
3. Do not introduce Redis.
4. Do not use SQLite as the primary database.
5. Use MongoDB Atlas.
6. Do not make Gemini API mandatory.
7. Do not make paid AI APIs mandatory.
8. Do not depend on external LLM services for core processing.
9. Do not download unnecessarily large AI models.
10. Prefer lightweight, local processing.
11. Avoid unnecessary dependencies.
12. Do not create fake AI results.
13. Do not use hardcoded dashboard statistics as if they were real analysis.
14. Do not leave major features as nonfunctional placeholders.
15. Do not expose uploaded evidence through public URLs.

The application must be capable of performing its core analysis without external AI API keys.

If an optional model is unavailable, implement and document a lightweight fallback.

---

# 5. DESIGN REQUIREMENTS

Build an exceptional, professional investigation intelligence dashboard.

Design inspiration:
- Linear
- Vercel
- Stripe
- Modern cybersecurity investigation platforms.

## Visual Direction

Use a sophisticated dark theme with:
- Deep charcoal backgrounds.
- Subtle borders.
- High-contrast typography.
- Restrained blue and violet accents.
- Green for successful processing.
- Amber for uncertainty.
- Red for potential conflicts.
- Clear data visualizations.

Avoid:
- Generic AI landing page designs.
- Excessive gradients.
- Excessive glassmorphism.
- Unnecessary animations.
- Oversized decorative elements.
- Cluttered dashboards.

The interface should feel like a professional digital investigation workspace.

## Required Pages

### 1. Dashboard
Display:
- Total investigations.
- Total evidence items.
- Events extracted.
- Potential contradictions.
- Recent investigations.
- Recent processing activity.

All statistics must come from actual database records.

### 2. Investigation Creation
Allow users to:
- Enter investigation title.
- Enter description.
- Create an investigation.

### 3. Investigation Workspace
This is the most important page.

Provide:
- Investigation overview.
- Evidence inventory.
- Upload interface.
- Processing status.
- Extracted events.
- Potential contradictions.
- Timeline.
- Evidence relationship graph.

Organize these features into clean tabs or sections.

### 4. Evidence Viewer
Display:
- Filename.
- File type.
- Extraction status.
- Extracted text.
- Extracted timestamps.
- Associated events.
- Related evidence.

Allow users to inspect the original evidence through a secure backend-controlled mechanism.

### 5. Timeline
Build an interactive chronological timeline.

Show:
- Event description.
- Timestamp.
- Source evidence.
- Related entities.
- Confidence indicator.
- Uncertainty explanation.

Separate unknown-time events from chronologically ordered events.

### 6. Evidence Graph
Use React Flow.

Show:
- Evidence nodes.
- Event nodes.
- Entity nodes.
- Location nodes.
- Relationship edges.

Clicking a node should reveal its details and source references.

### 7. Contradiction Review
Display:
- Potential conflict.
- Conflicting values.
- Supporting evidence.
- Explanation.
- Review status.

Never present a potential contradiction as proven fraud.

### 8. Report View
Allow users to preview and download generated investigation reports.

---

# 6. BACKEND ARCHITECTURE

Use modular code.

Organize the backend into:

- api
- core
- database
- models
- schemas
- services
- tests

Keep separate service modules for:

1. Document extraction.
2. OCR.
3. Entity extraction.
4. Timestamp normalization.
5. Event extraction.
6. Evidence correlation.
7. Contradiction detection.
8. Timeline reconstruction.
9. Graph generation.
10. Report generation.

Do not place all business logic inside main.py.

Use Pydantic models for request and response validation.

Implement proper error handling.

Add a health endpoint.

Configure CORS correctly for local development and production.

---

# 7. CORE AI IMPLEMENTATION

This is the most important requirement.

The AI system must perform real processing.

## A. Evidence Extraction

Implement:
- PDF text extraction using PyMuPDF.
- TXT extraction.
- Image OCR using Tesseract.
- Scanned PDF page OCR where needed.

Store the extraction result and its method.

## B. Entity Extraction

Use spaCy and lightweight rules to extract:
- People.
- Organizations.
- Locations.
- Dates.
- Relevant named entities.

Preserve the original extracted text.

## C. Timestamp Intelligence

Implement:
- Date parsing.
- Timestamp normalization.
- Original timestamp preservation.
- Approximate time handling.
- Unknown timestamp handling.
- Conflict identification.

Never invent timestamps.

## D. Event Extraction

Convert relevant statements into structured event records.

Every event must contain:
- Event description.
- Timestamp, if available.
- Source evidence IDs.
- Associated entities.
- Extraction method.
- Confidence indicator.
- Uncertainty notes.

Use rule-based and NLP extraction.

## E. Evidence Correlation

Build a genuine correlation engine.

Use:
- Shared entities.
- Text similarity.
- Timestamp proximity.
- Location similarity.
- Event similarity.

Generate relationships only when supported by evidence.

Every relationship must include an explanation.

## F. Contradiction Detection

Compare information across extracted events.

Identify:
- Conflicting dates.
- Conflicting locations.
- Conflicting descriptions.
- Incompatible values associated with the same event.

Link every potential contradiction to the original evidence.

Avoid incorrectly treating harmless name variations or approximate times as definite contradictions.

## G. Timeline Reconstruction

Order events using normalized timestamps.

Support:
- Exact times.
- Approximate times.
- Date-only events.
- Unknown times.

Show the evidence behind every event.

## H. Relationship Graph

Use NetworkX to create graph data.

Return structured nodes and edges.

Render the result using React Flow.

---

# 8. DATABASE IMPLEMENTATION

Use MongoDB Atlas through PyMongo.

Create collections for:
- investigations
- evidence
- events
- relationships
- contradictions

Add indexes for frequently queried investigation IDs.

Use proper references between records.

Implement cascading application-level deletion so deleting an investigation also removes its associated records and stored files.

Never store unnecessary copies of large uploaded files in MongoDB documents.

---

# 9. FILE SECURITY

Uploaded files are untrusted input.

Implement:
- File size restrictions.
- MIME type validation.
- Extension validation.
- Safe generated filenames.
- Private storage.
- Path traversal prevention.
- Error handling for corrupted files.
- Secure evidence deletion.

Do not execute uploaded files.

Do not log full extracted document contents.

Use temporary storage carefully and clean temporary files after processing.

---

# 10. API IMPLEMENTATION

Implement the endpoints defined in SRS.md.

Ensure:
- Correct HTTP status codes.
- Request validation.
- Consistent JSON responses.
- Meaningful errors.
- Proper database operations.
- Investigation ownership or access boundaries.

Do not create frontend mock APIs when real backend endpoints are expected.

---

# 11. TESTING REQUIREMENTS

Write meaningful tests.

Test:
- Health endpoint.
- Investigation creation.
- Evidence uploads.
- PDF extraction.
- TXT extraction.
- OCR extraction.
- Timestamp parsing.
- Unknown timestamps.
- Entity extraction.
- Event generation.
- Evidence correlation.
- Contradiction detection.
- Timeline ordering.
- Graph generation.
- PDF report generation.
- Invalid file handling.
- Investigation deletion.

Use synthetic test evidence.

Make sure test cases include both matching and conflicting information.

---

# 12. DEVELOPMENT EXECUTION STRATEGY

Follow the implementation stages from IMPLEMENTATION.md.

Work in small, verifiable stages.

For each stage:

1. Explain what will be implemented.
2. Inspect existing code.
3. Implement the feature.
4. Run relevant tests.
5. Fix errors.
6. Verify frontend/backend integration.
7. Summarize completed work.
8. Identify remaining tasks.
9. Move to the next stage only after the current stage is stable.

Do not repeatedly rewrite working modules.

Do not silently remove existing features to fix errors.

Do not claim a feature is complete without testing it.

If a package installation fails, investigate the cause and use a compatible alternative instead of repeatedly attempting random installations.

---

# 13. PERFORMANCE REQUIREMENTS

The developer uses a normal Windows laptop.

Therefore:
- Keep dependencies lightweight.
- Avoid unnecessarily large ML models.
- Avoid GPU-only implementations.
- Process evidence in manageable batches.
- Avoid excessive simultaneous OCR jobs.
- Do not load large datasets into memory.
- Provide clear processing progress.
- Use local deterministic algorithms wherever possible.

---

# 14. DEMONSTRATION REQUIREMENTS

Create a realistic synthetic demonstration investigation.

It should contain:
- Multiple PDF reports.
- Text messages.
- At least two images.
- Different date formats.
- Shared entities.
- Similar events.
- At least two deliberately conflicting claims.
- At least one event without a timestamp.

The system must analyze these files and generate:

1. Evidence inventory.
2. Extracted information.
3. Structured events.
4. Potential relationships.
5. Potential contradictions.
6. Reconstructed timeline.
7. Interactive relationship graph.
8. Downloadable PDF report.

The demo must use real processing through the application's own pipeline.

Do not hardcode the final timeline or contradiction results.

---

# 15. DEPLOYMENT REQUIREMENTS

Prepare the application for public deployment.

Frontend and backend should be deployable independently.

Use environment variables for:
- MongoDB URI.
- Backend URL.
- Allowed frontend origins.
- Upload configuration.
- Storage configuration.

Ensure the deployment environment provides persistent private file storage.

Do not assume that temporary filesystem storage on a hosting platform is permanent.

Test the deployed application, not only localhost.

---

# 16. FINAL ACCEPTANCE REQUIREMENTS

The project is ready only when:

- Frontend works.
- Backend works.
- MongoDB Atlas connects.
- Evidence upload works.
- PDF extraction works.
- TXT extraction works.
- OCR works.
- Event extraction works.
- Timestamp normalization works.
- Evidence correlation works.
- Potential contradiction detection works.
- Timeline renders correctly.
- Relationship graph works.
- PDF report downloads.
- Invalid files are handled.
- No critical frontend or backend errors remain.
- Public deployment is functional.
- README explains setup and usage.
- Synthetic demo data is included.

---

# 17. FINAL INSTRUCTION

Begin by inspecting the project directory and reading the three project documents.

Then create a concise implementation checklist and begin Stage 1.

Do not generate the whole project blindly in one step.

Prioritize a working, testable MVP before optional advanced functionality.

Your ultimate goal is to deliver a complete, reliable, technically impressive and visually polished RealityTrace AI application suitable for a national-level student hackathon demonstration.

**BUILD REAL INTELLIGENCE. NOT JUST AN AI-LOOKING UI.**

Begin development now.