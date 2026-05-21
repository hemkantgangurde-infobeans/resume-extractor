# Resume Extractor - Complete System Architecture

## 🏗️ System Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        USER INTERFACE                           │
│                     (Browser: localhost:8000)                   │
└──────────────────────────┬──────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                    FRONTEND (index.html)                        │
│  ┌─────────────┐  ┌──────────────┐  ┌────────────────────┐    │
│  │   Upload    │  │    Loader    │  │  Editable Form     │    │
│  │    Area     │→ │  Animation   │→ │  (JSON Editor)     │    │
│  └─────────────┘  └──────────────┘  └────────────────────┘    │
│                                              │                   │
└──────────────────────────────────────────────┼───────────────────┘
                                               │
                    ┌──────────────────────────┼──────────────────┐
                    │          API Calls       ▼                  │
                    │  POST /extract-resume/                      │
                    │  POST /generate-pdf/                        │
                    └─────────────────────────────────────────────┘
                                               │
                                               ▼
┌─────────────────────────────────────────────────────────────────┐
│                   BACKEND (main.py - FastAPI)                   │
│                                                                  │
│  ┌────────────────────────────────────────────────────────┐   │
│  │  1. PDF Upload Handler                                  │   │
│  │     └→ Save to temp file                                │   │
│  └────────────────────────────────────────────────────────┘   │
│                                                                  │
│  ┌────────────────────────────────────────────────────────┐   │
│  │  2. PDF Text Extraction (pdfplumber)                    │   │
│  │     └→ Extract text, tables, layout                     │   │
│  └────────────────────────────────────────────────────────┘   │
│                                                                  │
│  ┌────────────────────────────────────────────────────────┐   │
│  │  3. LangGraph Processing (Sequential)                   │   │
│  │     ┌────────────────────────────────────────┐          │   │
│  │     │ Node 1:  Personal Information          │          │   │
│  │     │ Node 2:  Overview                      │          │   │
│  │     │ Node 3:  Education                     │          │   │
│  │     │ Node 4:  Skills                        │          │   │
│  │     │ Node 5:  Tools & Certifications        │          │   │
│  │     │ Node 6:  Projects                      │          │   │
│  │     │ Node 7:  Professional Experience       │          │   │
│  │     │ Node 8:  Languages                     │          │   │
│  │     │ Node 9:  Metadata                      │          │   │
│  │     │ Node 10: Anonymize & Rename Projects   │          │   │
│  │     │ Node 11: Format Output                 │          │   │
│  │     └────────────────────────────────────────┘          │   │
│  └────────────────────────────────────────────────────────┘   │
│                                                                  │
│  ┌────────────────────────────────────────────────────────┐   │
│  │  4. Return JSON to Frontend                             │   │
│  └────────────────────────────────────────────────────────┘   │
│                                                                  │
│  ┌────────────────────────────────────────────────────────┐   │
│  │  5. PDF Generation (on user request)                    │   │
│  │     ├→ Receive edited JSON from frontend               │   │
│  │     ├→ Render HTML using Jinja2 template               │   │
│  │     ├→ Convert HTML to PDF (WeasyPrint)                │   │
│  │     └→ Return PDF for download                         │   │
│  └────────────────────────────────────────────────────────┘   │
└─────────────────────────┬───────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────────┐
│                   OLLAMA (Local LLM Server)                     │
│              Running at http://localhost:11434                  │
│                                                                  │
│  Models:                                                        │
│  • gemma3:1b      (fastest, 30-60s)                            │
│  • llama3.2:3b    (balanced, 1-2min)                           │
│  • llama3:8b      (accurate, 2-3min)                           │
│  • deepseek-r1:8b (most accurate, 3-5min)                      │
└─────────────────────────────────────────────────────────────────┘
```

## 📊 Data Flow

### Phase 1: Upload & Extract
```
PDF File → FastAPI → pdfplumber → Plain Text
```

### Phase 2: AI Processing
```
Plain Text → LangGraph → Sequential LLM Calls → Structured JSON
         ↓
    Each section:
    - Personal Info
    - Overview
    - Education
    - Skills
    - Tools/Certs
    - Projects
    - Languages
    - Metadata
```

### Phase 3: User Editing
```
JSON → Frontend Form → User Edits → Updated JSON
```

### Phase 4: PDF Generation
```
Updated JSON → Jinja2 Template → HTML → WeasyPrint → PDF Download
```

## 🔄 Request/Response Flow

### Extract Resume Request
```
Client:
  POST /extract-resume/
  Content-Type: multipart/form-data
  Body: PDF file

Server Processing:
  1. Validate PDF
  2. Extract text
  3. Process with LLM (11 sequential steps)
  4. Format output

Server Response:
  200 OK
  Content-Type: application/json
  Body: {
    "personal_information": {...},
    "overview": "...",
    "education": [...],
    ...
  }
```

### Generate PDF Request
```
Client:
  POST /generate-pdf/
  Content-Type: application/json
  Body: {
    "personal_information": {...},
    "overview": "...",
    ...
  }

Server Processing:
  1. Validate JSON
  2. Load Jinja2 template
  3. Render HTML
  4. Convert to PDF (WeasyPrint)

Server Response:
  200 OK
  Content-Type: application/pdf
  Content-Disposition: attachment; filename="Name_formatted.pdf"
  Body: [PDF binary data]
```

## 🎯 Technology Stack

### Frontend
- **HTML5** - Structure
- **CSS3** - Styling (gradient backgrounds, animations)
- **Vanilla JavaScript** - Interactivity
- **Fetch API** - AJAX requests

### Backend
- **FastAPI** - Web framework
- **Uvicorn** - ASGI server
- **Pydantic** - Data validation
- **LangChain** - LLM framework
- **LangGraph** - Workflow orchestration

### AI/ML
- **Ollama** - Local LLM server
- **Local Models** - gemma3, llama3, deepseek-r1
- **LangChain OpenAI** - LLM interface

### Document Processing
- **pdfplumber** - PDF text extraction
- **Jinja2** - HTML templating
- **WeasyPrint** - HTML to PDF conversion

## 📁 File Dependencies

```
backend/
├── main.py
│   ├── Imports FastAPI, LangChain, etc.
│   ├── Uses: final_template.jinja (from parent dir)
│   └── Serves: static/index.html
│
├── static/
│   ├── index.html (standalone, no dependencies)
│   └── infobeans_logo.png (referenced by template)
│
└── requirements.txt
    └── Lists all Python packages

Parent Directory:
└── final_template.jinja
    └── Used by both main.py and resume_extractor_local.py
```

## ⚡ Performance Characteristics

### Upload & Extract Text
- **Time**: < 1 second
- **Operation**: Local file I/O

### AI Processing (gemma3:1b)
- **Time**: 30-60 seconds
- **Operations**: 11 sequential LLM calls
- **Bottleneck**: Model inference speed

### AI Processing (llama3:8b)
- **Time**: 2-3 minutes
- **Operations**: Same as above
- **Bottleneck**: Larger model = slower

### PDF Generation
- **Time**: 2-5 seconds
- **Operation**: HTML rendering + PDF conversion

### Total End-to-End
- **With gemma3:1b**: ~1 minute
- **With llama3:8b**: ~3 minutes

## 🔐 Security Considerations

### Current State (Development)
- ✅ Runs locally (no external data transmission)
- ✅ Temporary files deleted after processing
- ✅ No data persistence
- ❌ No authentication
- ❌ No rate limiting
- ❌ No HTTPS

### Production Recommendations
- Use HTTPS (reverse proxy with nginx)
- Add authentication (OAuth, JWT)
- Implement rate limiting
- Add input validation & sanitization
- Use production ASGI server (gunicorn)
- Add monitoring & logging
- Implement CORS properly

## 🎨 UI/UX Flow

```
┌─────────────┐
│   Landing   │  "Upload your resume"
│    Page     │
└──────┬──────┘
       │ [User uploads PDF]
       ▼
┌─────────────┐
│   Loader    │  "Processing your resume..."
│  Animation  │  "AI is analyzing section by section"
└──────┬──────┘
       │ [Processing complete]
       ▼
┌─────────────┐
│   Editor    │  "Edit Extracted Information"
│    Form     │  - Personal Info
│             │  - Overview
│             │  - Education (+ Add / × Remove)
│             │  - Skills (+ Add / × Remove)
│             │  - Tools/Certs (+ Add / × Remove)
│             │  - Projects (inline editing)
│             │  - Languages (+ Add / × Remove)
└──────┬──────┘
       │ [User clicks "Generate & Download PDF"]
       ▼
┌─────────────┐
│   Loader    │  "Generating PDF..."
│  Animation  │
└──────┬──────┘
       │ [PDF generated]
       ▼
┌─────────────┐
│   Success   │  "PDF downloaded!"
│   Message   │  [Start Over button]
└─────────────┘
```

## 🧪 Testing Strategy

### Unit Tests (Future)
- Test each LLM prompt
- Test PDF extraction
- Test data formatting

### Integration Tests
- Test full pipeline
- Test API endpoints

### Manual Testing
- Run `test_setup.py`
- Upload sample PDFs
- Verify extracted data
- Test PDF generation

## 📈 Scalability Considerations

### Current Limitations
- Single-threaded LLM processing
- No request queuing
- No caching
- In-memory processing only

### Potential Improvements
- Implement job queue (Celery, RQ)
- Add Redis for caching
- Parallel processing for multiple files
- Database for storing results
- WebSocket for real-time progress updates

---

*This architecture matches the functionality of resume_extractor_local.py but adds a web interface and editing capabilities.*
