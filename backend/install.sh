#!/bin/bash

# Installation script for Resume Extractor Web Application
# This script sets up everything needed to run the application

set -e  # Exit on error

echo "╔═══════════════════════════════════════════════════════════╗"
echo "║   Resume Extractor Web Application - Installation        ║"
echo "╚═══════════════════════════════════════════════════════════╝"
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Navigate to backend directory
cd "$(dirname "$0")"

echo "📍 Current directory: $(pwd)"
echo ""

# Check Python version
echo "🐍 Checking Python version..."
if command -v python3 &> /dev/null; then
    PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
    echo -e "${GREEN}✓${NC} Python 3 found: $PYTHON_VERSION"
else
    echo -e "${RED}✗${NC} Python 3 not found. Please install Python 3.8 or higher."
    exit 1
fi
echo ""

# Check if virtual environment should be created
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
    echo -e "${GREEN}✓${NC} Virtual environment created"
else
    echo -e "${YELLOW}⚠${NC} Virtual environment already exists"
fi
echo ""

# Activate virtual environment
echo "🔌 Activating virtual environment..."
source venv/bin/activate
echo -e "${GREEN}✓${NC} Virtual environment activated"
echo ""

# Upgrade pip
echo "⬆️  Upgrading pip..."
pip install --upgrade pip -q
echo -e "${GREEN}✓${NC} pip upgraded"
echo ""

# Install Python dependencies
echo "📥 Installing Python dependencies..."
echo "   This may take a few minutes..."
pip install -r requirements.txt -q
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓${NC} Python dependencies installed"
else
    echo -e "${RED}✗${NC} Failed to install some dependencies"
    echo "   Continuing anyway..."
fi
echo ""

# Check Ollama
echo "🤖 Checking Ollama..."
if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
    echo -e "${GREEN}✓${NC} Ollama is running"
    
    # Check for models
    MODELS=$(curl -s http://localhost:11434/api/tags | grep -o '"name":"[^"]*"' | wc -l)
    if [ "$MODELS" -gt 0 ]; then
        echo -e "${GREEN}✓${NC} Found $MODELS model(s)"
    else
        echo -e "${YELLOW}⚠${NC} No models found"
        echo "   Recommended: ollama pull gemma3:1b"
    fi
else
    echo -e "${YELLOW}⚠${NC} Ollama is not running on localhost:11434"
    echo "   Please start Ollama with: ollama serve"
    echo "   Then run: ollama pull gemma3:1b"
fi
echo ""

# Check WeasyPrint dependencies (optional)
echo "🖨️  Checking WeasyPrint (PDF generation)..."
if python3 -c "import weasyprint" 2>/dev/null; then
    echo -e "${GREEN}✓${NC} WeasyPrint is installed"
else
    echo -e "${YELLOW}⚠${NC} WeasyPrint is not installed"
    echo "   PDF generation will use HTML fallback"
    echo ""
    echo "   To install WeasyPrint on macOS:"
    echo "   brew install pango cairo gdk-pixbuf libffi"
    echo "   pip install weasyprint"
fi
echo ""

# Check required files
echo "📁 Checking required files..."
FILES_OK=true

if [ -f "main.py" ]; then
    echo -e "${GREEN}✓${NC} main.py found"
else
    echo -e "${RED}✗${NC} main.py not found"
    FILES_OK=false
fi

if [ -f "static/index.html" ]; then
    echo -e "${GREEN}✓${NC} static/index.html found"
else
    echo -e "${RED}✗${NC} static/index.html not found"
    FILES_OK=false
fi

if [ -f "../final_template.jinja" ]; then
    echo -e "${GREEN}✓${NC} final_template.jinja found"
else
    echo -e "${RED}✗${NC} final_template.jinja not found"
    FILES_OK=false
fi

if [ "$FILES_OK" = false ]; then
    echo -e "${RED}✗${NC} Some required files are missing"
    exit 1
fi
echo ""

# Run test script
echo "🧪 Running system tests..."
python3 test_setup.py
TEST_RESULT=$?
echo ""

# Summary
echo "╔═══════════════════════════════════════════════════════════╗"
echo "║                    Installation Summary                  ║"
echo "╚═══════════════════════════════════════════════════════════╝"
echo ""

if [ $TEST_RESULT -eq 0 ]; then
    echo -e "${GREEN}✅ Installation successful!${NC}"
    echo ""
    echo "🚀 To start the application:"
    echo "   ./start.sh"
    echo ""
    echo "   Or manually:"
    echo "   source venv/bin/activate"
    echo "   uvicorn main:app --reload --host 0.0.0.0 --port 8000"
    echo ""
    echo "📍 Then open: http://localhost:8000"
else
    echo -e "${YELLOW}⚠️  Installation completed with warnings${NC}"
    echo ""
    echo "Please review the messages above and fix any issues."
    echo ""
    echo "Common issues:"
    echo "• Ollama not running: ollama serve"
    echo "• No models: ollama pull gemma3:1b"
    echo "• Missing dependencies: pip install -r requirements.txt"
fi
echo ""
echo "📚 Documentation:"
echo "   README.md         - Technical documentation"
echo "   GUIDE.md          - User guide"
echo "   ARCHITECTURE.md   - System architecture"
echo "   PROJECT_SUMMARY.md - Project overview"
echo ""
echo "═══════════════════════════════════════════════════════════"
