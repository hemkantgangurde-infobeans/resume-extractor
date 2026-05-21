#!/usr/bin/env python3
"""
Test script to verify the resume extractor backend setup
"""

import sys
import requests
from pathlib import Path

def check_color(text, status):
    """Add color to output"""
    colors = {
        'green': '\033[92m',
        'red': '\033[91m',
        'yellow': '\033[93m',
        'blue': '\033[94m',
        'end': '\033[0m'
    }
    
    if status == 'ok':
        return f"{colors['green']}✓ {text}{colors['end']}"
    elif status == 'error':
        return f"{colors['red']}✗ {text}{colors['end']}"
    elif status == 'warning':
        return f"{colors['yellow']}⚠ {text}{colors['end']}"
    else:
        return f"{colors['blue']}ℹ {text}{colors['end']}"

def test_dependencies():
    """Test if required Python packages are installed"""
    print("\n📦 Testing Python Dependencies...")
    
    required_packages = [
        'fastapi',
        'uvicorn',
        'pdfplumber',
        'jinja2',
        'langchain',
        'langgraph',
        'langchain_openai'
    ]
    
    all_ok = True
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
            print(check_color(f"{package} installed", 'ok'))
        except ImportError:
            print(check_color(f"{package} NOT installed", 'error'))
            all_ok = False
    
    # Test WeasyPrint separately (optional)
    try:
        __import__('weasyprint')
        print(check_color("weasyprint installed (PDF generation available)", 'ok'))
    except ImportError:
        print(check_color("weasyprint NOT installed (will use HTML fallback)", 'warning'))
    
    return all_ok

def test_ollama():
    """Test if Ollama is running and accessible"""
    print("\n🤖 Testing Ollama Connection...")
    
    try:
        response = requests.get('http://localhost:11434/api/tags', timeout=5)
        if response.status_code == 200:
            print(check_color("Ollama is running on localhost:11434", 'ok'))
            
            # List available models
            models = response.json().get('models', [])
            if models:
                print(check_color(f"Found {len(models)} model(s):", 'info'))
                for model in models[:5]:  # Show first 5
                    print(f"  - {model.get('name', 'unknown')}")
            else:
                print(check_color("No models found. Run: ollama pull gemma3:1b", 'warning'))
            
            return True
        else:
            print(check_color(f"Ollama responded with status {response.status_code}", 'error'))
            return False
    except requests.exceptions.ConnectionError:
        print(check_color("Cannot connect to Ollama at localhost:11434", 'error'))
        print(check_color("Start Ollama with: ollama serve", 'info'))
        return False
    except Exception as e:
        print(check_color(f"Error testing Ollama: {str(e)}", 'error'))
        return False

def test_files():
    """Test if required files exist"""
    print("\n📁 Testing File Structure...")
    
    base_dir = Path(__file__).parent
    parent_dir = base_dir.parent
    
    required_files = {
        'main.py': base_dir / 'main.py',
        'requirements.txt': base_dir / 'requirements.txt',
        'static/index.html': base_dir / 'static' / 'index.html',
        'final_template.jinja': parent_dir / 'final_template.jinja'
    }
    
    all_ok = True
    for name, path in required_files.items():
        if path.exists():
            print(check_color(f"{name} found", 'ok'))
        else:
            print(check_color(f"{name} NOT found at {path}", 'error'))
            all_ok = False
    
    # Check for logo (optional)
    logo_paths = [
        base_dir / 'static' / 'infobeans_logo.png',
        base_dir / 'static' / 'infobeans_logo.svg',
    ]
    
    logo_found = any(p.exists() for p in logo_paths)
    if logo_found:
        print(check_color("Logo file found", 'ok'))
    else:
        print(check_color("Logo file not found (will use placeholder)", 'warning'))
    
    return all_ok

def test_server():
    """Test if the FastAPI server is running"""
    print("\n🌐 Testing FastAPI Server...")
    
    try:
        response = requests.get('http://localhost:8000/health', timeout=5)
        if response.status_code == 200:
            data = response.json()
            print(check_color("Server is running at http://localhost:8000", 'ok'))
            print(check_color(f"Using model: {data.get('model', 'unknown')}", 'info'))
            return True
        else:
            print(check_color(f"Server responded with status {response.status_code}", 'error'))
            return False
    except requests.exceptions.ConnectionError:
        print(check_color("Server is not running", 'warning'))
        print(check_color("Start the server with: ./start.sh or uvicorn main:app --reload", 'info'))
        return False
    except Exception as e:
        print(check_color(f"Error testing server: {str(e)}", 'error'))
        return False

def main():
    """Run all tests"""
    print("=" * 60)
    print("🔍 Resume Extractor Backend - System Check")
    print("=" * 60)
    
    # Run tests
    deps_ok = test_dependencies()
    files_ok = test_files()
    ollama_ok = test_ollama()
    server_ok = test_server()
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 Summary")
    print("=" * 60)
    
    if deps_ok and files_ok and ollama_ok:
        print(check_color("All critical components are ready! ✓", 'ok'))
        
        if server_ok:
            print(check_color("\n🎉 Everything is working! Open http://localhost:8000 in your browser", 'ok'))
        else:
            print(check_color("\n▶ Ready to start! Run: ./start.sh or uvicorn main:app --reload", 'info'))
    else:
        print(check_color("Some components need attention ✗", 'error'))
        
        if not deps_ok:
            print(check_color("→ Install dependencies: pip install -r requirements.txt", 'info'))
        if not files_ok:
            print(check_color("→ Ensure all required files are present", 'info'))
        if not ollama_ok:
            print(check_color("→ Start Ollama: ollama serve", 'info'))
    
    print("=" * 60)
    
    # Return appropriate exit code
    sys.exit(0 if (deps_ok and files_ok and ollama_ok) else 1)

if __name__ == '__main__':
    main()
