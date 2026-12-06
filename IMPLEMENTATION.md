# RealityTrace AI
## Implementation Plan

**Project:** RealityTrace AI  
**Competition:** BUILDFEST 2026  
**Development:** Solo  
**IDE:** Antigravity  
**Version:** 1.0

---

# 1. Implementation Strategy

The project will be developed using a modular, test-driven approach.

The goal is to create a fully functional prototype within the available hackathon period.

The development sequence:

**Plan → Build → Test → Debug → Understand → Complete → Next Stage**

Do not attempt to implement every advanced feature simultaneously.

First, establish a reliable evidence-processing pipeline. Then connect it to the dashboard and visualizations.

# 2. Project Architecture

```text
RealityTrace-AI/
│
├── docs/
│   ├── SRS.md
│   ├── IMPLEMENTATION.md
│   └── ANTIGRAVITY_BUILD_PROMPT.md
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── layouts/
│   │   ├── services/
│   │   ├── hooks/
│   │   ├── types/
│   │   └── utils/
│   ├── public/
│   └── package.json
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── database/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   │   ├── extraction/
│   │   │   ├── ocr/
│   │   │   ├── nlp/
│   │   │   ├── timestamps/
│   │   │   ├── events/
│   │   │   ├── correlation/
│   │   │   ├── contradictions/
│   │   │   ├── timeline/
│   │   │   └── reports/
│   │   └── main.py
│   ├── tests/
│   ├── uploads/
│   └── requirements.txt
│
├── sample-data/
│   ├── documents/
│   └── README.md
│
├── .gitignore
└── README.md
```

The application must use environment variables for configuration.

Do not commit credentials, uploaded private files or environment files.

# 3. Technology Implementation

## Frontend

React + Vite + TypeScript.

Responsibilities:
- Dashboard.
- Investigation creation.
- Evidence upload.
- Processing status.
- Event timeline.
- Relationship graph.
- Contradiction review.
- Report downloads.

Use React Flow for the graph and a suitable timeline component or custom React implementation.

## Backend

FastAPI.

Responsibilities:
- REST API.
- File validation.
- Evidence extraction.
- AI processing.
- Database operations.
- Report generation.

## AI Processing

### Module 1: Document Extraction

Tools:
- PyMuPDF for PDF extraction.
- Python file reading for TXT.
- Tesseract OCR for images and scanned PDFs.

Expected result:

```json
{
  "filename": "incident_report.pdf",
  "extracted_text": "An incident was reported...",
  "extraction_method": "pymupdf",
  "status": "completed"
}
```

### Module 2: Entity Extraction

Use spaCy to extract:
- Person names.
- Organizations.
- Locations.
- Dates.
- Other useful named entities.

Entity extraction must be treated as an assistive feature, not guaranteed identity resolution.

### Module 3: Timestamp Intelligence

Use dateparser and custom parsing rules.

Requirements:
- Normalize supported date formats.
- Preserve original timestamp.
- Handle incomplete dates.
- Handle timezone uncertainty.
- Avoid inventing missing dates.

Example:

```json
{
  "original_timestamp": "12 December 2026, around 5 PM",
  "normalized_timestamp": "2026-12-12T17:00:00",
  "precision": "approximate",
  "timezone": null
}
```

### Module 4: Event Extraction

Use rule-based extraction and NLP.

Extract:
- Event descriptions.
- Associated entities.
- Time references.
- Source evidence.
- Confidence and uncertainty.

Do not create an event if the source contains no meaningful event information.

### Module 5: Evidence Correlation

Combine several techniques:

1. Shared entity matching.
2. Timestamp proximity.
3. Location matching.
4. Text similarity.
5. Shared source references.

Use RapidFuzz and TF-IDF as the initial similarity methods.

Sentence Transformers can be introduced only if installation and performance are acceptable.

Generate an explanation for every proposed relationship.

### Module 6: Contradiction Detection

Start with explicit, explainable comparisons.

Examples:
- Same reported event with different dates.
- Same event with different locations.
- Incompatible numeric values for the same field.
- Conflicting descriptions attached to the same identified event.

Do not treat simple name variations as proof of contradiction.

Each contradiction should contain:
- Conflicting values.
- Source evidence references.
- Detection reason.
- Review status.
- Confidence indicator.

### Module 7: Timeline Reconstruction

Sort events using normalized timestamps.

Special handling:
- Exact timestamps.
- Approximate timestamps.
- Date-only timestamps.
- Unknown timestamps.

Unknown events should appear in a separate section instead of receiving invented dates.

### Module 8: Evidence Relationship Graph

Use NetworkX to build a graph of:
- Evidence.
- Events.
- Entities.
- Locations.

Export graph nodes and edges through the API.

Render the graph using React Flow.

### Module 9: Report Generation

Use ReportLab to create PDF reports.

Include:
- Investigation metadata.
- Evidence inventory.
- Event timeline.
- Potential contradictions.
- Relationship explanations.
- Uncertainty notes.

# 4. Development Stages

## Stage 1 – Project Foundation

Tasks:
- Create frontend and backend folders.
- Initialize React and FastAPI.
- Configure environment variables.
- Establish API connectivity.
- Configure MongoDB Atlas.
- Add health-check endpoint.

Completion:
Frontend successfully communicates with backend and database connection works.

## Stage 2 – Dashboard and UI

Tasks:
- Build professional application layout.
- Create dashboard.
- Create investigation list.
- Create investigation details page.
- Create upload interface.
- Add empty, loading and error states.

Completion:
Users can navigate through the application.

## Stage 3 – Investigation and Evidence Management

Tasks:
- Create investigation API.
- Implement MongoDB models.
- Add file upload.
- Validate MIME types and extensions.
- Store evidence privately.
- Display evidence inventory.

Completion:
Users can create investigations and upload files.

## Stage 4 – Extraction Engine

Tasks:
- Implement PDF text extraction.
- Implement TXT extraction.
- Implement image OCR.
- Handle scanned PDFs.
- Add processing status.
- Store extracted text.

Completion:
Uploaded evidence produces readable extracted text.

## Stage 5 – NLP and Event Intelligence

Tasks:
- Extract entities.
- Detect timestamp expressions.
- Normalize timestamps.
- Generate structured events.
- Retain source references.
- Display extraction confidence and uncertainty.

Completion:
Evidence is converted into structured event records.

## Stage 6 – Correlation Engine

Tasks:
- Implement entity matching.
- Implement text similarity.
- Implement timestamp proximity.
- Implement location matching.
- Generate explainable relationships.

Completion:
Related evidence and events are connected.

## Stage 7 – Contradiction Detection

Tasks:
- Compare extracted event attributes.
- Identify potential conflicts.
- Link conflicts to source evidence.
- Add human review status.
- Display contradiction severity as a review priority, not a probability of guilt.

Completion:
Potential inconsistencies appear in the investigation dashboard.

## Stage 8 – Timeline and Graph

Tasks:
- Implement chronological sorting.
- Add timeline visualization.
- Add unknown-time section.
- Implement graph API.
- Build interactive relationship visualization.
- Add evidence inspection.

Completion:
The investigation can be explored visually.

## Stage 9 – Report Generation

Tasks:
- Create PDF report template.
- Include evidence references.
- Include timeline.
- Include contradictions.
- Include uncertainty.
- Add download functionality.

Completion:
Users can download an investigation report.

## Stage 10 – Testing and Security

Tasks:
- Test each processing module.
- Test API endpoints.
- Test invalid files.
- Test missing timestamps.
- Test conflicting information.
- Test empty investigations.
- Test corrupted PDFs and images.
- Test data deletion.
- Review privacy and upload security.

Completion:
No critical functional or security defects remain.

## Stage 11 – Deployment

Tasks:
- Build production frontend.
- Deploy frontend.
- Deploy backend.
- Configure MongoDB Atlas.
- Configure private file storage.
- Configure environment variables.
- Test public URL.
- Test file upload and processing in production.

Completion:
Public application works reliably.

# 5. Development Schedule

Target period: December 6–18, 2026.

| Date | Target |
|---|---|
| Dec 6 | Architecture and project foundation |
| Dec 7 | Dashboard and UI |
| Dec 8 | Investigation and upload APIs |
| Dec 9 | PDF/TXT extraction |
| Dec 10 | OCR and extraction testing |
| Dec 11 | Entity and timestamp intelligence |
| Dec 12 | Event extraction |
| Dec 13 | Evidence correlation |
| Dec 14 | Contradiction detection |
| Dec 15 | Timeline and graph |
| Dec 16 | PDF reports and integration |
| Dec 17 | Testing, fixes and deployment |
| Dec 18 | Final verification and submission |

The schedule is aggressive. Protect the core features and reduce optional functionality rather than sacrificing reliability.

# 6. Testing Strategy

Prepare a synthetic sample investigation containing:

- Multiple reports.
- Two or more images.
- Different timestamp formats.
- Repeated entities.
- Similar event descriptions.
- At least two deliberately conflicting claims.
- At least one event without a timestamp.

Expected tests:

1. PDF extraction.
2. TXT extraction.
3. Image OCR.
4. Entity extraction.
5. Timestamp normalization.
6. Unknown timestamp handling.
7. Duplicate evidence handling.
8. Evidence relationship detection.
9. Contradiction detection.
10. Timeline ordering.
11. Graph rendering.
12. PDF generation.

# 7. Minimum Viable Product

The following features are mandatory:

- Investigation creation.
- Multiple evidence uploads.
- PDF/TXT extraction.
- Image OCR.
- Timestamp extraction.
- Structured event extraction.
- Evidence correlation.
- Basic contradiction detection.
- Interactive timeline.
- Evidence relationship graph.
- PDF report.

# 8. Optional Enhancements

Only attempt these after the MVP works:

- Advanced semantic similarity.
- Evidence comparison side panel.
- Manual event correction.
- Interactive confidence explanations.
- Evidence filtering.
- Investigation comparison.
- CSV export.
- Advanced graph filtering.

Do not spend the deadline trying to integrate unnecessary AI APIs.

# 9. Performance and Reliability Rules

- Process uploads in controlled batches.
- Avoid loading entire large files into memory unnecessarily.
- Set maximum upload size.
- Cache reusable extraction results where appropriate.
- Keep processing modules independent.
- Use clear exception handling.
- Log technical errors without logging sensitive document content.
- Avoid unnecessary background infrastructure.

# 10. Definition of Done

A feature is complete only when:

1. Implementation exists.
2. API or UI integration works.
3. A real test has passed.
4. Error handling exists.
5. The feature has been checked against the SRS.
6. No placeholder implementation is presented as completed functionality.

---

**End of IMPLEMENTATION.md**