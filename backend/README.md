# Resume Extractor Web Application

A complete web application for extracting and formatting resume data using AI (Local LLM via Ollama).

## 🌟 Features

- **Upload Resume**: Drag & drop or browse to upload PDF resumes
- **AI Extraction**: Automatically extracts all resume sections using local LLM
- **Visual Loader**: Beautiful loading animation during AI processing
- **Editable Form**: Edit all extracted information in a user-friendly form
- **PDF Generation**: Download professionally formatted PDF using the same template as resume_extractor_local.py
- **Real-time Processing**: See the progress as AI analyzes each section

## 📋 Prerequisites

1. **Python 3.8+** installed
2. **Ollama** installed and running with a model (e.g., `gemma3:1b`, `deepseek-r1:8b`)
3. **WeasyPrint dependencies** (for PDF generation)

### Installing WeasyPrint Dependencies

**macOS:**
```bash
brew install pango cairo gdk-pixbuf libffi
```

**Ubuntu/Debian:**
```bash
sudo apt-get install python3-cffi python3-brotli libpango-1.0-0 libpangoft2-1.0-0
```

**Windows:**
Download and install GTK3: https://github.com/tschoonj/GTK-for-Windows-Runtime-Environment-Installer

## 🚀 Quick Start

### 1. Install Dependencies

```bash
cd backend
pip install -r requirements.txt
```

### 2. Start Ollama (if not already running)

```bash
# Pull a model if you haven't already
ollama pull gemma3:1b

# Ollama should be running on http://localhost:11434
```

### 3. Configure the Model (Optional)

Edit `main.py` to change the model:

```python
# Line ~50 in main.py
LOCAL_MODEL_NAME = "gemma3:1b"  # Change to your preferred model
```

Available models (in order of speed):
- `gemma3:1b` - Fastest, good for quick extraction
- `llama3.2:3b` - Fast and accurate balance
- `llama3:8b` - Slower but more accurate
- `deepseek-r1:8b` - Current default in resume_extractor_local.py

### 4. Run the Server

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 5. Open in Browser

Navigate to: **http://localhost:8000**

## 🎯 How to Use

### Step 1: Upload Resume
1. Open http://localhost:8000 in your browser
2. Drag and drop a PDF resume or click to browse
3. Click "Extract Resume Data"

### Step 2: Wait for AI Processing
- The AI will analyze your resume section by section
- This typically takes 1-2 minutes (faster with smaller models)
- You'll see a loading animation with progress updates

### Step 3: Edit Information
- Review all extracted information in the editable form
- Edit any fields as needed:
  - Personal Information
  - Professional Overview
  - Education
  - Skills
  - Tools & Certifications
  - Projects/Experience
  - Languages
- Add or remove items using the + and × buttons

### Step 4: Generate PDF
1. Click "Generate & Download PDF"
2. The system will create a professionally formatted PDF
3. PDF will be downloaded automatically
4. The PDF uses the exact same template as `resume_extractor_local.py`

## 📁 Project Structure

```
backend/
├── main.py                 # FastAPI application with all logic
├── requirements.txt        # Python dependencies
├── README.md              # This file
└── static/
    ├── index.html         # Frontend application
    └── infobeans_logo.png # Company logo (add manually)
```

## 🔧 API Endpoints

### `GET /`
Serves the frontend web application

### `POST /extract-resume/`
Upload a PDF and get extracted JSON data

**Request:**
- File upload (multipart/form-data)
- Accept: PDF files only

**Response:**
```json
{
  "personal_information": {...},
  "overview": "...",
  "education": [...],
  "skills": [...],
  "tools_and_certifications": [...],
  "projects": [...],
  "languages": [...],
  "metadata": {...},
  "errors": [...]
}
```

### `POST /generate-pdf/`
Generate PDF from JSON data

**Request:**
```json
{
  "personal_information": {...},
  "overview": "...",
  "education": [...],
  "skills": [...],
  ...
}
```

**Response:**
- PDF file download (if WeasyPrint is installed)
- HTML file (fallback if WeasyPrint is not available)

### `GET /health`
Health check endpoint

**Response:**
```json
{
  "status": "healthy",
  "model": "gemma3:1b"
}
```

## ⚡ Performance Tips

1. **Use Smaller Models**: `gemma3:1b` is much faster than `llama3:8b`
2. **Enable GPU**: Ensure Ollama is using GPU acceleration
3. **Reduce Context**: Smaller context windows = faster processing
4. **Quantized Models**: Use Q4_K_M quantized versions for speed

## 🐛 Troubleshooting

### Issue: "Model not found"
**Solution:** Pull the model using `ollama pull gemma3:1b`

### Issue: "Connection refused to localhost:11434"
**Solution:** Start Ollama: `ollama serve`

### Issue: "WeasyPrint not installed" or PDF generation fails
**Solution:** 
1. Install WeasyPrint dependencies (see above)
2. Or use the HTML fallback - open the downloaded HTML in a browser and use "Print to PDF"

### Issue: "Slow processing"
**Solution:**
1. Switch to a smaller model (`gemma3:1b`)
2. Check if GPU is being used: `ollama ps`
3. Reduce `max_tokens` in the code

### Issue: "Module not found"
**Solution:** Reinstall dependencies: `pip install -r requirements.txt`

## 🔄 Pipeline Flow

```
1. User uploads PDF
   ↓
2. Backend extracts text from PDF
   ↓
3. LangGraph processes text sequentially:
   - Personal Information
   - Overview
   - Education
   - Skills
   - Tools & Certifications
   - Projects
   - Professional Experience
   - Languages
   - Metadata
   ↓
4. Anonymization & Project Renaming
   ↓
5. Format Output (clean & structure data)
   ↓
6. Return JSON to frontend
   ↓
7. User edits data in form
   ↓
8. User clicks "Generate PDF"
   ↓
9. Backend renders HTML using Jinja2 template
   ↓
10. WeasyPrint converts HTML to PDF
   ↓
11. PDF downloaded to user's computer
```

## 📝 Notes

- The same logic from `resume_extractor_local.py` is used in `main.py`
- The only difference: `main.py` serves as REST API, while `resume_extractor_local.py` generates HTML directly
- Both use the same `final_template.jinja` for HTML generation
- All LLM processing is sequential (one section at a time) for accuracy
- Detailed logging is available in the terminal where uvicorn is running

## 🎨 Customization

### Change the Model
Edit line ~50 in `main.py`:
```python
LOCAL_MODEL_NAME = "your-preferred-model"
```

### Modify Template
Edit `../final_template.jinja` to customize the PDF appearance

### Adjust Token Limits
Edit the `max_tokens` parameter for each section in `main.py`

### Change Port
```bash
uvicorn main:app --reload --port 8080
```

## 📄 License

This project uses the same license as the parent resume_extractor_standalone project.

## 🤝 Support

For issues or questions:
1. Check the troubleshooting section above
2. Review terminal logs where uvicorn is running
3. Ensure Ollama is running with the correct model

## ✨ Credits

Built with:
- FastAPI - Web framework
- LangGraph - LLM orchestration
- Ollama - Local LLM server
- WeasyPrint - HTML to PDF conversion
- Jinja2 - Template engine
- pdfplumber - PDF text extraction
