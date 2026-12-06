# RealityTrace AI
## Software Requirements Specification (SRS)

**Project Name:** RealityTrace AI  
**Full Name:** AI-Powered Incident Reconstruction & Evidence Intelligence System  
**Competition:** BUILDFEST 2026 – National Student Hackathon  
**Domain:** Artificial Intelligence & Machine Learning  
**Development Mode:** Individual Participation  
**Version:** 1.0

---

# 1. Project Overview

RealityTrace AI is an AI-powered evidence intelligence platform that analyzes multiple sources of digital evidence and reconstructs a possible chronological sequence of events.

In real-world investigations, important information is often scattered across photographs, documents, messages, reports and other digital records.

Manually examining these sources takes time and makes it difficult to identify relationships, missing information and conflicting statements.

RealityTrace AI aims to simplify this process by extracting information, correlating evidence, detecting inconsistencies and generating an explainable incident timeline.

The system acts as an investigation-support tool. It does not establish guilt, prove an incident occurred or replace human investigators.

# 2. Problem Statement

When an incident occurs, relevant information may be distributed across different files and formats.

Existing manual processes make it difficult to:

- Organize large amounts of evidence.
- Identify important timestamps.
- Connect related people, locations and events.
- Detect contradictions between reports.
- Understand the sequence of events.
- Identify missing or uncertain information.

There is a need for an intelligent system that can analyze different evidence sources together and present their relationships in an understandable format.

# 3. Proposed Solution

RealityTrace AI provides a centralized workspace where users can upload evidence and analyze it through an intelligent processing pipeline.

The system will:

1. Accept multiple evidence files.
2. Extract text and metadata.
3. Identify timestamps, entities and event descriptions.
4. Normalize dates and times.
5. Correlate related evidence.
6. Identify potential contradictions.
7. Generate a chronological event timeline.
8. Visualize relationships between evidence items.
9. Produce an explainable investigation report.

# 4. Project Objectives

- Automate evidence organization.
- Reduce manual evidence examination.
- Identify possible relationships between disconnected evidence.
- Detect conflicting information.
- Reconstruct a possible event timeline.
- Explain the reasoning behind detected relationships.
- Highlight uncertainty and missing information.
- Provide an interactive and professional investigation dashboard.

# 5. Target Users

- Digital forensic analysts.
- Security investigation teams.
- Incident response teams.
- Researchers.
- Educational institutions.
- Organizations examining internal incidents.

The initial prototype will use synthetic and publicly usable sample evidence.

# 6. Scope

## 6.1 Included Features

### A. Investigation Management
- Create investigation workspaces.
- Add investigation title and description.
- View investigation history.
- Manage evidence associated with an investigation.

### B. Evidence Upload
Support:
- PDF documents.
- TXT files.
- JPG/JPEG images.
- PNG images.

Apply file size and file type restrictions.

### C. Evidence Extraction
- Extract text from PDFs.
- Perform OCR on images.
- Extract file metadata.
- Identify date and time expressions.
- Extract people, organizations and locations where possible.

### D. Event Extraction
Convert extracted information into structured event records.

Each event should include:
- Event description.
- Event date and time, if available.
- Source evidence.
- Extracted entities.
- Extraction method.
- Confidence indicator.
- Uncertainty notes.

### E. Timestamp Intelligence
- Recognize common date formats.
- Normalize timestamps into a standard format.
- Preserve original timestamp text.
- Support unknown and incomplete timestamps.
- Identify conflicting timestamps.

### F. Evidence Correlation Engine
Identify possible relationships through:
- Shared entities.
- Similar event descriptions.
- Matching locations.
- Related timestamps.
- Similar extracted content.

### G. Contradiction Detection
Identify potential conflicts such as:
- Different dates for the same reported event.
- Conflicting location descriptions.
- Inconsistent names or identities.
- Conflicting event descriptions.

Every detected contradiction must reference its supporting evidence.

### H. Timeline Reconstruction
- Display events chronologically.
- Connect each event to its evidence.
- Show uncertain event positions.
- Highlight conflicting information.
- Allow users to inspect original sources.

### I. Evidence Relationship Graph
Visualize:
- Evidence documents.
- Extracted events.
- People and organizations.
- Locations.
- Relationships between entities and events.

### J. Investigation Report
Generate a report containing:
- Investigation summary.
- Uploaded evidence inventory.
- Extracted events.
- Reconstructed timeline.
- Potential contradictions.
- Evidence relationships.
- Missing information.
- Uncertainty and limitations.

Export the report as PDF.

# 7. Out of Scope

The initial version will NOT:

- Determine whether a person is guilty.
- Claim that an event definitely happened.
- Identify real-world individuals through facial recognition.
- Perform covert surveillance.
- Access private accounts.
- Recover deleted files.
- Guarantee the authenticity of uploaded documents.
- Automatically make legal or criminal judgments.
- Depend on real-time internet intelligence gathering.

# 8. Functional Requirements

| ID | Requirement | Priority |
|---|---|---|
| FR-01 | Create investigations | High |
| FR-02 | Upload supported evidence files | High |
| FR-03 | Extract text from PDF and TXT | High |
| FR-04 | Perform image OCR | High |
| FR-05 | Extract timestamps and entities | High |
| FR-06 | Generate structured events | High |
| FR-07 | Correlate related evidence | High |
| FR-08 | Detect potential contradictions | High |
| FR-09 | Generate chronological timeline | High |
| FR-10 | Visualize evidence relationships | High |
| FR-11 | Generate investigation PDF | High |
| FR-12 | Export evidence inventory | Medium |
| FR-13 | Allow manual correction of extracted events | Medium |
| FR-14 | Show processing history | Medium |

# 9. Non-Functional Requirements

### Performance
- Handle small and medium-sized investigation datasets.
- Process files sequentially or in controlled batches.
- Display processing status.
- Avoid blocking the entire interface during processing.

### Reliability
- Handle unsupported and corrupted files gracefully.
- Continue processing remaining files when one file fails.
- Prevent duplicate processing where practical.
- Preserve source-to-event references.

### Security
- Validate file extensions and MIME types.
- Generate safe server-side filenames.
- Restrict upload size.
- Avoid executing uploaded content.
- Keep sensitive document content out of application logs.
- Provide secure deletion of investigation data.
- Do not expose uploaded files through public URLs.

### Usability
- Clean, professional interface.
- Easy investigation creation.
- Clear evidence status.
- Interactive timeline and graph.
- Understandable error messages.

### Explainability
Every generated event and detected contradiction must show:
- Which evidence supports it.
- What information was extracted.
- How the relationship was identified.
- Whether the conclusion is certain or uncertain.

# 10. Technology Stack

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

## AI and Data Processing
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
- MongoDB database collections

## Report Generation
- ReportLab

## Development Tools
- Antigravity IDE
- Git and GitHub
- VS Code-compatible terminal
- Python virtual environment

# 11. System Architecture

The application follows a modular frontend/backend architecture.

### Frontend Layer
Responsible for:
- Investigation dashboard.
- File uploads.
- Evidence inventory.
- Timeline visualization.
- Relationship graph.
- Report downloads.

### API Layer
FastAPI manages:
- Investigation endpoints.
- Evidence upload endpoints.
- Processing requests.
- Timeline requests.
- Graph requests.
- Report generation.

### Intelligence Layer

Independent modules:

1. Document Extraction Engine.
2. OCR Engine.
3. Entity Extraction Engine.
4. Timestamp Normalization Engine.
5. Event Extraction Engine.
6. Evidence Correlation Engine.
7. Contradiction Detection Engine.
8. Timeline Reconstruction Engine.
9. Report Generation Engine.

### Database Layer

MongoDB stores:
- Investigations.
- Evidence metadata.
- Extracted events.
- Evidence relationships.
- Contradiction records.
- Processing status.

Uploaded original files should be stored separately from database metadata, using private local storage during development and a suitable private storage service for deployment.

# 12. Main Data Models

## Investigation

- id
- title
- description
- status
- created_at
- updated_at

## Evidence

- id
- investigation_id
- original_filename
- stored_filename
- file_type
- file_size
- extracted_text
- extraction_status
- metadata
- created_at

## Event

- id
- investigation_id
- description
- normalized_timestamp
- original_timestamp
- timestamp_precision
- source_evidence_ids
- entities
- extraction_method
- confidence
- uncertainty_notes

## Relationship

- id
- investigation_id
- source_type
- source_id
- target_type
- target_id
- relationship_type
- explanation
- confidence

## Contradiction

- id
- investigation_id
- contradiction_type
- description
- supporting_evidence_ids
- conflicting_values
- confidence
- status

# 13. Main API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /api/investigations | Create investigation |
| GET | /api/investigations | List investigations |
| GET | /api/investigations/{id} | Get investigation |
| DELETE | /api/investigations/{id} | Delete investigation |
| POST | /api/investigations/{id}/evidence | Upload evidence |
| GET | /api/investigations/{id}/evidence | List evidence |
| POST | /api/investigations/{id}/process | Start analysis |
| GET | /api/investigations/{id}/events | Get events |
| GET | /api/investigations/{id}/timeline | Get timeline |
| GET | /api/investigations/{id}/graph | Get relationship graph |
| GET | /api/investigations/{id}/contradictions | Get contradictions |
| GET | /api/investigations/{id}/report | Download PDF report |

# 14. System Workflow

1. User creates an investigation.
2. User uploads evidence files.
3. Backend validates files.
4. Extraction engine processes each file.
5. OCR extracts text from images and scanned documents.
6. NLP identifies entities and event descriptions.
7. Timestamp engine normalizes dates.
8. Correlation engine connects related information.
9. Contradiction engine identifies potential conflicts.
10. Timeline engine orders events.
11. Graph engine builds relationships.
12. Frontend displays the analysis.
13. User reviews and exports the report.

# 15. Expected Output

The final application should provide:

- A working investigation dashboard.
- Multiple file uploads.
- Automated text extraction.
- Structured event extraction.
- Evidence correlation.
- Potential contradiction detection.
- Interactive timeline.
- Interactive evidence relationship graph.
- Downloadable PDF report.

# 16. Acceptance Criteria

The project is considered complete when:

1. A user can create an investigation.
2. Multiple supported files can be uploaded.
3. PDF and TXT extraction works.
4. Image OCR works.
5. Extracted events retain source references.
6. Timestamps are normalized without losing original values.
7. Related evidence can be connected.
8. Potential contradictions can be displayed with supporting evidence.
9. The timeline is interactive.
10. The evidence graph is interactive.
11. A PDF report can be downloaded.
12. Error handling works for unsupported or corrupted files.
13. The application can be deployed and accessed publicly.

# 17. Innovation Statement

RealityTrace AI introduces an evidence-centric approach to incident analysis.

Instead of treating each document as an isolated input, it connects information across multiple sources, identifies possible relationships and contradictions, and reconstructs an explainable sequence of events.

Its main innovation is the integration of evidence extraction, temporal reasoning, relationship mapping and uncertainty-aware incident reconstruction into one unified application.

# 18. Ethical Considerations

RealityTrace AI is an investigation-support system, not an automated judge.

All extracted information is subject to errors. OCR, entity recognition and timestamp interpretation may be imperfect.

The system must distinguish:
- Directly extracted information.
- Inferred relationships.
- Conflicting statements.
- Unknown information.

Human review is required before relying on any result.

---

**End of SRS.md**