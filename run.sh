#!/bin/bash

# Quick run script - activates venv and runs extractor

cd "$(dirname "$0")"

if [ ! -d "venv" ]; then
    echo "❌ Virtual environment not found. Run ./setup.sh first"
    exit 1
fi

source venv/bin/activate

if [ "$1" == "" ]; then
    echo "Usage: ./run.sh <resume.pdf>"
    echo ""
    echo "Example:"
    echo "  ./run.sh resume.pdf"
    exit 1
fi

echo "🚀 Running resume extractor..."
echo "   PDF: $1"
echo "   Model: deepseek-r1:8b"
echo "   Endpoint: http://localhost:11434/v1"
echo ""

python resume_extractor_local.py "$1"

echo ""
echo "✅ Done! Check output_local.json and generated_resume_local.html"
