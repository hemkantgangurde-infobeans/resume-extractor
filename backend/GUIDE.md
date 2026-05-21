# 🎯 Complete Setup & Usage Guide

## Overview

This web application provides a complete pipeline for resume extraction and formatting:

1. **Upload PDF Resume** → 2. **AI Extracts Data** → 3. **Edit in Browser** → 4. **Download Formatted PDF**

---

## 📦 Installation Steps

### Step 1: Navigate to Backend Directory

```bash
cd /Users/hemkant/Desktop/Resume\ 5.0/resume_extractor_standalone/backend
```

### Step 2: Install Python Dependencies

```bash
pip install -r requirements.txt
```

**Note:** If you get errors installing `weasyprint`, install system dependencies first:

**On macOS:**
```bash
brew install pango cairo gdk-pixbuf libffi
```

### Step 3: Verify Ollama is Running

```bash
# Check if Ollama is running
curl http://localhost:11434/api/tags

# If not running, start it
ollama serve

# In another terminal, pull a model if needed
ollama pull gemma3:1b
```

### Step 4: Add Company Logo (Optional)

Copy your company logo to:
```bash
backend/static/infobeans_logo.png
```

If you don't have a logo, the placeholder SVG will be used.

---

## 🚀 Running the Application

### Method 1: Using the Start Script (Recommended)

```bash
cd backend
./start.sh
```

This script will:
- ✅ Check for virtual environment
- ✅ Install dependencies
- ✅ Verify Ollama is running
- ✅ Start the web server

### Method 2: Manual Start

```bash
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Access the Application

Open your browser and go to:
```
http://localhost:8000
```

---

## 🎨 Using the Web Interface

### 1. Upload Resume
- Drag and drop a PDF file onto the upload area
- OR click to browse and select a PDF
- Click "Extract Resume Data" button

### 2. Wait for Processing
- You'll see a loading animation
- The AI processes each section sequentially:
  - Personal Information
  - Overview
  - Education
  - Skills
  - Tools & Certifications
  - Projects
  - Languages
  - Metadata
- Processing typically takes **1-2 minutes** (faster with smaller models)

### 3. Edit Information
Once processing is complete, you'll see an editable form with all extracted data:

**Personal Information:**
- Full Name
- Current Position
- Years of Experience
- Specialization

**Professional Overview:**
- Edit the summary text

**Education:**
- View all education entries
- Click **×** to remove an entry
- Click **+ Add Education** to add more

**Skills:**
- Each skill on a separate line
- Add/remove as needed

**Tools & Certifications:**
- Add/remove tools and certifications
- Each on a separate line

**Projects/Experience:**
- Each project shows:
  - Project Name (auto-generated: Project 1, Project 2, etc.)
  - Role
  - Period (e.g., "2020 - 2023")
  - Achievements (one per line)
- Companies are anonymized
- Projects sorted by most recent first

**Languages:**
- Add/remove spoken languages

### 4. Generate PDF
- Review all information
- Click **"Generate & Download PDF"**
- PDF will be automatically downloaded
- The PDF uses the professional template from `final_template.jinja`

### 5. Start Over (Optional)
- Click **"Start Over"** to upload a new resume

---

## 🔧 Configuration

### Change the AI Model

Edit `main.py` (around line 50):

```python
# Choose one:
LOCAL_MODEL_NAME = "gemma3:1b"        # Fastest (30-60 seconds total)
LOCAL_MODEL_NAME = "llama3.2:3b"     # Fast and accurate (1-2 minutes)
LOCAL_MODEL_NAME = "llama3:8b"       # More accurate (2-3 minutes)
LOCAL_MODEL_NAME = "deepseek-r1:8b"  # Most accurate (3-5 minutes)
```

**Recommendation:** Start with `gemma3:1b` for speed, use larger models if accuracy is insufficient.

### Change the Port

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8080
```

Then access at `http://localhost:8080`

### Adjust Token Limits

In `main.py`, find these lines:

```python
extract_personal = create_extraction_node("personal_information", personal_info_prompt, max_tokens=300)
extract_overview = create_extraction_node("overview", overview_prompt, max_tokens=500)
extract_education = create_extraction_node("education", education_prompt, max_tokens=200)
# etc...
```

Lower `max_tokens` values = faster processing but less content.

---

## 🐛 Troubleshooting

### Problem: "Connection refused to localhost:11434"

**Solution:**
```bash
# Start Ollama
ollama serve
```

### Problem: "Model not found"

**Solution:**
```bash
# Pull the model
ollama pull gemma3:1b
```

### Problem: WeasyPrint installation fails

**Solution 1 - macOS:**
```bash
brew install pango cairo gdk-pixbuf libffi
pip install weasyprint
```

**Solution 2 - Ubuntu/Debian:**
```bash
sudo apt-get install python3-cffi python3-brotli libpango-1.0-0
pip install weasyprint
```

**Solution 3 - Fallback:**
If WeasyPrint still fails, the app will return HTML instead. You can then:
1. Open the HTML file in your browser
2. Use browser's Print function
3. Select "Save as PDF"

### Problem: Processing is very slow

**Solutions:**
1. Use a smaller model: `gemma3:1b` instead of `llama3:8b`
2. Check GPU usage: `ollama ps` (should show GPU if available)
3. Reduce context window in Ollama config
4. Close other applications using GPU/CPU

### Problem: Extracted data is incomplete or incorrect

**Solutions:**
1. Use a larger model: `llama3:8b` or `deepseek-r1:8b`
2. Increase `max_tokens` for specific sections
3. Check the resume PDF quality (OCR might be needed for scanned PDFs)
4. Edit the data manually in the web interface

### Problem: "Module not found" errors

**Solution:**
```bash
pip install -r requirements.txt --upgrade
```

---

## 📊 Performance Benchmarks

Typical processing times (on Apple M1/M2 or modern CPU with GPU):

| Model | Time | Accuracy |
|-------|------|----------|
| gemma3:1b | 30-60s | Good |
| llama3.2:3b | 1-2 min | Very Good |
| llama3:8b | 2-3 min | Excellent |
| deepseek-r1:8b | 3-5 min | Excellent+ |

---

## 🔄 Workflow Comparison

### resume_extractor_local.py (Original)
```
PDF → Extract Text → AI Processing → JSON → HTML → Save to File
```

### main.py + Frontend (New Web App)
```
Upload PDF → Extract Text → AI Processing → JSON → 
Edit in Browser → Generate PDF → Download
```

**Both use the exact same:**
- ✅ AI prompts
- ✅ Processing logic
- ✅ Template file (final_template.jinja)
- ✅ Output format

---

## 📁 File Structure

```
backend/
├── main.py                      # FastAPI app with AI logic
├── requirements.txt             # Python dependencies
├── start.sh                     # Startup script
├── README.md                    # Technical documentation
├── GUIDE.md                     # This file
└── static/
    ├── index.html              # Web interface
    ├── infobeans_logo.png      # Company logo (add yours)
    └── infobeans_logo.svg      # Placeholder logo

Parent Directory:
├── final_template.jinja         # HTML template for PDF
└── resume_extractor_local.py   # Original CLI version
```

---

## 🎯 API Endpoints

### Frontend: `GET /`
Returns the web interface

### Extract: `POST /extract-resume/`
Upload PDF, get JSON

**Example:**
```bash
curl -X POST -F "file=@resume.pdf" http://localhost:8000/extract-resume/
```

### Generate PDF: `POST /generate-pdf/`
Send JSON, get PDF

**Example:**
```bash
curl -X POST -H "Content-Type: application/json" \
  -d @data.json http://localhost:8000/generate-pdf/ \
  --output resume.pdf
```

### Health Check: `GET /health`
Check if service is running

**Example:**
```bash
curl http://localhost:8000/health
```

---

## 💡 Tips & Best Practices

### For Best Accuracy:
1. Use clear, well-formatted PDF resumes
2. Use larger models (llama3:8b or deepseek-r1:8b)
3. Review and edit the extracted data before generating PDF

### For Best Speed:
1. Use gemma3:1b model
2. Ensure GPU acceleration is enabled
3. Close other GPU-intensive applications

### For Production Use:
1. Use a reverse proxy (nginx) in front of uvicorn
2. Enable HTTPS
3. Add authentication if needed
4. Consider using a production ASGI server (gunicorn + uvicorn workers)

---

## 🔒 Security Notes

- This application runs locally and doesn't send data to external servers
- All AI processing happens on your machine via Ollama
- Uploaded files are temporarily stored and deleted after processing
- No data is logged or persisted (except the generated PDF you download)

---

## 📞 Support

### Check Logs
Terminal where uvicorn is running shows detailed logs of:
- Each AI processing step
- Extracted data
- Any errors

### Common Issues
1. **Slow processing**: Use smaller model
2. **Incorrect extraction**: Use larger model or edit manually
3. **PDF generation fails**: Check WeasyPrint installation
4. **Connection errors**: Ensure Ollama is running

---

## 🎓 Learning More

### About the Models:
```bash
# List all available models
ollama list

# Get model info
ollama show gemma3:1b

# Pull a new model
ollama pull llama3:8b
```

### About the Code:
- `main.py` contains all the logic (same as resume_extractor_local.py)
- Frontend is a single HTML file with vanilla JavaScript
- Template uses Jinja2 (same as Flask/Django)
- PDF generation uses WeasyPrint (HTML/CSS to PDF)

---

## ✅ Quick Start Checklist

- [ ] Ollama installed and running
- [ ] Model pulled (e.g., `ollama pull gemma3:1b`)
- [ ] Python dependencies installed (`pip install -r requirements.txt`)
- [ ] Server started (`./start.sh` or `uvicorn main:app --reload`)
- [ ] Browser opened to `http://localhost:8000`
- [ ] PDF resume ready to upload

**You're all set! 🎉**

---

*Last Updated: January 2026*
