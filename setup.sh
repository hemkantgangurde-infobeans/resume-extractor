#!/bin/bash

# Setup script for Resume Extractor standalone environment

echo "🚀 Setting up Resume Extractor virtual environment..."
echo ""

# Check if venv already exists
if [ -d "venv" ]; then
    echo "⚠️  Virtual environment already exists. Removing..."
    rm -rf venv
fi

# Create virtual environment
echo "📦 Creating virtual environment..."
python3.13 -m venv venv

# Activate virtual environment
echo "🔌 Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "⬆️  Upgrading pip..."
pip install --upgrade pip --quiet

# Install dependencies
echo "📥 Installing dependencies..."
pip install -r requirements.txt

echo ""
echo "✅ Setup complete!"
echo ""
echo "To use this environment:"
echo "  source venv/bin/activate"
echo ""
echo "To run the extractor:"
echo "  python resume_extractor_local.py your_resume.pdf"
echo ""
