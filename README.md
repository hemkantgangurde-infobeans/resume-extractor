# Resume Extractor - Standalone

This is a standalone version of the resume extractor that runs in its own virtual environment.

## Setup

Run the setup script to create the virtual environment and install dependencies:

```bash
./setup.sh
```

## Usage

1. Activate the virtual environment:
```bash
source venv/bin/activate
```

2. Run the extractor:
```bash
python resume_extractor_local.py your_resume.pdf
```

3. Output will be generated as:
   - `output_local.json` - Extracted structured data
   - `generated_resume_local.html` - HTML resume

## Requirements

- Python 3.13.5+
- Ollama running locally with deepseek-r1:8b model
- Ollama accessible at `http://localhost:11434/v1`

## Package Versions

- langchain==1.0.3
- langchain-openai==1.0.3
- langchain-core==1.2.7
- openai==2.8.0
- pdfplumber==0.11.8
- jinja2==3.1.4

See `requirements.txt` for complete list.
