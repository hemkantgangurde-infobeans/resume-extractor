#!/bin/bash

# Resume Extractor Web App Startup Script

echo "🚀 Starting Resume Extractor Web Application..."
echo ""

# Check if we're in the backend directory
if [ ! -f "main.py" ]; then
    echo "❌ Error: main.py not found. Please run this script from the backend directory."
    exit 1
fi

# Check if virtual environment exists
if [ ! -d "venv" ] && [ ! -d "../venv" ]; then
    echo "📦 No virtual environment found. Creating one..."
    python3 -m venv venv
    source venv/bin/activate
    echo "✅ Virtual environment created"
else
    if [ -d "venv" ]; then
        source venv/bin/activate
    else
        source ../venv/bin/activate
    fi
    echo "✅ Virtual environment activated"
fi

# Check if dependencies are installed
echo ""
echo "📥 Checking dependencies..."
pip install -r requirements.txt -q

# Download spaCy model required by Presidio (Privacy Mode — Workflow 3)
echo "🔍 Checking spaCy model for Privacy Mode..."
python -m spacy info en_core_web_lg > /dev/null 2>&1 \
    && echo "✅ spaCy en_core_web_lg model ready" \
    || (echo "📥 Downloading en_core_web_lg (one-time, ~700 MB)..." && python -m spacy download en_core_web_lg -q && echo "✅ spaCy model downloaded")

# Check if Ollama is running
echo ""
echo "🔍 Checking Ollama..."
if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
    echo "✅ Ollama is running"
else
    echo "⚠️  Warning: Ollama doesn't seem to be running on localhost:11434"
    echo "   Please start Ollama with: ollama serve"
    echo "   Or if it's running on a different port, update LOCAL_MODEL_BASE_URL in main.py"
fi

# Start the server
echo ""
echo "🌐 Starting FastAPI server..."
echo "📍 Frontend will be available at: http://localhost:8001"
echo "📍 API docs will be available at: http://localhost:8001/docs"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

uvicorn main:app --reload --host 0.0.0.0 --port 8001
