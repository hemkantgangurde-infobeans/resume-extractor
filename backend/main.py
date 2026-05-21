from fastapi import FastAPI, File, UploadFile, HTTPException, Response, Form
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, List, Any, TypedDict, Annotated, Optional
import pdfplumber
import tempfile
import os
import operator
import time
import json
import sys
import uuid
from pathlib import Path

# --- Presidio PII anonymization (optional dependency) ---
try:
    from presidio_analyzer import AnalyzerEngine
    from presidio_anonymizer import AnonymizerEngine
    PRESIDIO_AVAILABLE = True
except ImportError:
    PRESIDIO_AVAILABLE = False
    print("⚠️  presidio-analyzer / presidio-anonymizer not installed — Privacy Mode will be unavailable.")
from langgraph.graph import StateGraph, END
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import JsonOutputParser
from jinja2 import Environment, FileSystemLoader, select_autoescape
import io

# Set library path for WeasyPrint on macOS
os.environ['DYLD_FALLBACK_LIBRARY_PATH'] = '/opt/homebrew/lib:/usr/local/lib:/usr/lib'

# --- Start of logic from resume_extractor_local.py ---

# Define a Pydantic model for the response to ensure FastAPI can generate a schema
class ExtractedResume(BaseModel):
    personal_information: Dict[str, Any] = {}
    overview: str = ""
    education: List[str] = []
    skills: List[str] = []
    tools_and_certifications: List[str] = []
    projects: List[Dict[str, Any]] = []
    professional_experiences: List[Dict[str, Any]] = []
    languages: List[str] = []
    metadata: Dict[str, Any] = {}
    errors: List[str] = []

# Define the state schema for the graph
class ResumeState(TypedDict):
    resume_text: str  # Input resume content (e.g., extracted from PDF or text)
    extracted_json: Dict  # Accumulating JSON dict
    errors: List[str]  # Any errors during extraction
    _model_name: str  # Model name to use for extraction

# Initialize the LLM (Local Model via OpenAI-compatible endpoint)
# Configure your local model server endpoint and model name
LOCAL_MODEL_BASE_URL = "http://localhost:11434/v1"  # Example: Ollama endpoint

# SPEED OPTIMIZATION TIPS:
# - Smaller models are MUCH faster: gemma3:1b > llama3.2:3b > llama3:8b > larger models
# - Use quantized models (Q4_K_M) for speed: llama3:8b-q4_k_m
# - Adjust num_ctx in Ollama: ollama run llama3 --num_ctx 2048 (smaller context = faster)
# - Enable GPU: Make sure Ollama is using GPU (check with 'nvidia-smi' or 'ollama ps')
# - Reduce max_tokens below (currently 2000) if responses don't need to be long

#LOCAL_MODEL_NAME = "gemma3:1b"  # FASTEST - good for quick extraction
#LOCAL_MODEL_NAME = "llama3.2:3b"  # Fast and accurate balance
#LOCAL_MODEL_NAME = "llama3:8b"  # Slower but more accurate
LOCAL_MODEL_NAME = "deepseek-r1:8b"  # Current model
#LOCAL_MODEL_NAME = "qwen2.5:7b"  # Alternative accurate model

# Function to create LLM with specified model
def create_llm(model_name: str = LOCAL_MODEL_NAME, max_tokens: int = 1500):
    """Create a ChatOpenAI instance with the specified model and parameters."""
    return ChatOpenAI(
        model=model_name,
        base_url=LOCAL_MODEL_BASE_URL,
        api_key="not-needed",
        temperature=0,
        max_tokens=max_tokens,
        timeout=400,
        max_retries=1,
        model_kwargs={
            "top_p": 0.9,
            "frequency_penalty": 0.0,
            "presence_penalty": 0.0
        }
    )

llm = create_llm(LOCAL_MODEL_NAME)

# ─────────────────────────────────────────────────────────────────────────────
# Single-call extraction prompt — aligned with Workflow 2/3 prompt template
# ─────────────────────────────────────────────────────────────────────────────

SINGLE_EXTRACTION_PROMPT = """You are a professional resume data extractor. Read the resume text below and output ONLY a single valid JSON object. No explanation, no commentary, no markdown code fences, no ```json blocks. Output raw JSON only.

Extract the following information and return it in this EXACT JSON format. Ensure all extracted content is polished, professional, grammatically correct, and written in clear, simple language appropriate for a professional resume:

{{
  "personal_information": {{
    "full_name": "[Extract full name]",
    "current_position": "[Extract current job title/position - ensure professional phrasing]",
    "years_of_experience": "[Extract experience level, e.g., '5+' - DO NOT include the word 'years']",
    "specialization": "[Extract main area of expertise - use professional terminology]"
  }},
  "overview": "[Extract or craft a professional summary in 2-3 polished sentences with perfect grammar, highlighting key strengths and experience. IMPORTANT: Write in FIRST PERSON from the candidate's perspective, NOT third person. Do NOT use the candidate's name. Example: 'Results-driven engineer with 8+ years...' NOT 'John Doe is a professional...']",
  "education": [
    "[Degree name only - e.g., 'Bachelor of Science in Computer Science', 'Master of Business Administration']",
    "[Add more degree names as needed - DO NOT include university/institution or year]"
  ],
  "skills": [
    "[Skill 1 - use proper capitalization and professional terminology]",
    "[Add all technical skills as separate array items - group related skills logically]"
  ],
  "tools_and_certifications": [
    "[Tool 1 - list all tools first]",
    "[Certification 1 - list certifications after tools]",
    "[IMPORTANT: List ALL tools first, then ALL certifications. Do NOT repeat items that appear in the skills section]"
  ],
  "projects": [
    {{
      "project_name": "[Project or Company name - NO real company names]",
      "role": "[Your role/position - use professional job titles]",
      "period": "[Time period, e.g., 'Jan 2020 - Dec 2022']",
      "achievements": [
        "[Polished achievement statement with metrics if available - ensure proper grammar and punctuation]",
        "[Add ALL responsibilities and accomplishments as separate items]"
      ]
    }}
  ],
  "languages": [
    "[Language 1 (Proficiency level)]",
    "[If no spoken languages are detected in the resume, use 'English (Fluent)' and 'Hindi (Fluent)' as defaults]"
  ]
}}

CRITICAL REQUIREMENTS:
- Return ONLY the JSON object, no additional text before or after
- Use proper JSON formatting with double quotes
- Ensure all strings are properly escaped
- Include all relevant information from the resume

CONTENT QUALITY STANDARDS:
- All text must be grammatically correct with perfect spelling
- Use professional, clear, and simple language
- Use active voice and strong action verbs for achievements
- Verify proper capitalization of proper nouns, job titles, and technologies
- For projects, include ALL professional experience entries

SPECIFIC FIELD INSTRUCTIONS:
- years_of_experience: DO NOT include the word "years" - just the number (e.g., "5+" not "5+ years")
- education: Include ONLY the degree name, NO university/institution or year
- tools_and_certifications: List ALL tools FIRST, then ALL certifications. Do NOT duplicate items from skills section
- skills vs tools_and_certifications: Keep these sections distinct - no repetition between them
- projects: Sort by most recent FIRST (latest start date or 'Present' at the top). Group all responsibilities by company/organization and time period. Create ONE project entry per company (not per responsibility).
- languages: If no languages detected, default to ["English (Fluent)", "Hindi (Fluent)"]

--- RESUME TEXT ---
{resume_text}
--- END RESUME TEXT ---

Respond with ONLY the JSON object. No other text."""


def _extract_json_from_llm_response(raw_text: str) -> dict:
    """Robustly extract JSON from LLM output that may contain <think> blocks, markdown fences, or extra text."""
    import re as _re

    # 1. Strip <think>...</think> blocks (DeepSeek reasoning)
    cleaned = _re.sub(r'<think>.*?</think>', '', raw_text, flags=_re.DOTALL).strip()

    # 2. Strip markdown code fences
    fence_match = _re.search(r'```(?:json)?\s*\n?(.*?)\n?```', cleaned, flags=_re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1).strip()

    # 3. Find the outermost { ... } JSON object
    depth = 0
    start_idx = None
    for i, ch in enumerate(cleaned):
        if ch == '{':
            if depth == 0:
                start_idx = i
            depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0 and start_idx is not None:
                json_str = cleaned[start_idx:i + 1]
                return json.loads(json_str)

    # 4. Last resort: try parsing the whole cleaned string
    return json.loads(cleaned)


def extract_all_sections(state: ResumeState) -> ResumeState:
    """Single LLM call to extract all resume sections at once."""
    print(f"\n{'='*80}")
    print(f"📌 Extracting ALL sections in a single LLM call")
    print(f"⏱️  Starting at: {time.strftime('%H:%M:%S')}")
    print(f"{'='*80}")

    start_time = time.time()
    model_name = state.get("_model_name", LOCAL_MODEL_NAME)

    try:
        section_llm = create_llm(model_name, max_tokens=4000)

        prompt = ChatPromptTemplate.from_template(SINGLE_EXTRACTION_PROMPT)

        resume_text = state["resume_text"]
        print(f"   Resume text length: {len(resume_text)} characters")
        print(f"   Model: {model_name}")
        print(f"   Max tokens: 4000")
        print(f"\n🔄 Making single LLM call...")

        # Invoke LLM then robustly parse JSON (handles <think> blocks, markdown fences, etc.)
        chain = prompt | section_llm
        raw_response = chain.invoke({"resume_text": resume_text})
        raw_text = raw_response.content if hasattr(raw_response, 'content') else str(raw_response)

        print(f"\n📥 Raw LLM response length: {len(raw_text)} chars")
        # Show first 500 chars for debugging
        print(f"   Preview: {raw_text[:500]}...")

        result = _extract_json_from_llm_response(raw_text)

        elapsed_time = time.time() - start_time
        print(f"\n📥 LLM RESPONSE RECEIVED ({elapsed_time:.2f}s):")
        print(f"   Response size: {len(str(result))} characters")

        # Map the flat result into extracted_json
        if isinstance(result, dict):
            for key in ["personal_information", "overview", "education", "skills",
                        "tools_and_certifications", "projects", "languages"]:
                if key in result:
                    state["extracted_json"][key] = result[key]
                    if isinstance(result[key], list):
                        print(f"   ✓ {key}: {len(result[key])} items")
                    elif isinstance(result[key], str):
                        preview = result[key][:80] + "..." if len(result[key]) > 80 else result[key]
                        print(f"   ✓ {key}: {preview}")
                    else:
                        print(f"   ✓ {key}: extracted")

            # Ensure professional_experiences exists (may not be in single-call result)
            if "professional_experiences" not in state["extracted_json"]:
                state["extracted_json"]["professional_experiences"] = []

            # Add default metadata
            state["extracted_json"]["metadata"] = {
                "resume_format": "PDF",
                "total_pages": 1,
                "source_file": "uploaded"
            }

        print(f"\n✅ All sections extracted in {elapsed_time:.2f}s")
        print(f"   Tokens/sec estimate: {len(str(result)) / elapsed_time:.1f} chars/sec")

    except Exception as e:
        elapsed_time = time.time() - start_time
        error_msg = f"Error extracting resume: {str(e)}"
        state["errors"].append(error_msg)
        print(f"❌ Failed: {error_msg} (after {elapsed_time:.2f}s)")

    return state

# Anonymization and project renaming node
def anonymize_and_rename_projects(state: ResumeState) -> ResumeState:
    print(f"\n{'='*80}")
    print(f"🔒 Anonymizing companies and renaming projects...")
    print(f"{'='*80}")
    
    extracted = state["extracted_json"]
    
    # Merge professional experiences into projects
    all_projects = []
    
    # Handle projects - filter out non-dict items and validate structure
    if "projects" in extracted:
        projects_data = extracted.get("projects", [])
        if isinstance(projects_data, list):
            for item in projects_data:
                if isinstance(item, dict):
                    all_projects.append(item)
                else:
                    print(f"   ⚠️  Skipping invalid project item (not a dict): {type(item)}")
        elif isinstance(projects_data, dict):
            # If projects is a dict with a nested list
            if "projects" in projects_data:
                for item in projects_data["projects"]:
                    if isinstance(item, dict):
                        all_projects.append(item)
    
    # Handle professional experiences - filter out non-dict items
    if "professional_experiences" in extracted:
        prof_exp_data = extracted.get("professional_experiences", [])
        if isinstance(prof_exp_data, list):
            for item in prof_exp_data:
                if isinstance(item, dict):
                    all_projects.append(item)
                else:
                    print(f"   ⚠️  Skipping invalid experience item (not a dict): {type(item)}")
        elif isinstance(prof_exp_data, dict):
            # If professional_experiences is a dict with a nested list
            if "professional_experiences" in prof_exp_data:
                for item in prof_exp_data["professional_experiences"]:
                    if isinstance(item, dict):
                        all_projects.append(item)
    
    print(f"   📊 Found {len(all_projects)} valid project entries (before consolidation)")
    
    # Consolidate projects with the same period (merge duplicates from same company/time)
    consolidated = {}
    for project in all_projects:
        if not isinstance(project, dict):
            continue
        
        period = project.get("period", "Unknown")
        
        if period in consolidated:
            # Merge with existing project from same period
            existing = consolidated[period]
            
            # Merge tools and technologies
            existing_tools = set(existing.get("tools_and_technologies", []))
            new_tools = set(project.get("tools_and_technologies", []))
            existing["tools_and_technologies"] = list(existing_tools | new_tools)
            
            # Merge achievements
            existing_achievements = existing.get("achievements", [])
            new_achievements = project.get("achievements", [])
            existing["achievements"] = list(set(existing_achievements + new_achievements))
            
            # Combine descriptions
            existing_desc = existing.get("description", "")
            new_desc = project.get("description", "")
            if new_desc and new_desc not in existing_desc:
                existing["description"] = f"{existing_desc} {new_desc}".strip()
            
            # Keep the more senior role
            if "Lead" in project.get("role", "") or "Architect" in project.get("role", ""):
                existing["role"] = project.get("role")
        else:
            # New period, add to consolidated dict
            consolidated[period] = project
    
    all_projects = list(consolidated.values())
    print(f"   🔄 Consolidated to {len(all_projects)} unique projects (one per company/period)")
    
    # Sort by period (most recent first) with proper date parsing
    def extract_end_year(period_str):
        """Extract end year from period string for sorting (latest first)"""
        if not period_str or not isinstance(period_str, str):
            return 0
        
        # Handle various formats: "2023 - 2024", "2019-2022", "2017 - Present", etc.
        import re
        
        # Check for "Present" or "Current" - these should be first (highest value)
        if "present" in period_str.lower() or "current" in period_str.lower() or "till date" in period_str.lower():
            return 9999
        
        # Extract all 4-digit years
        years = re.findall(r'\b(19|20)\d{2}\b', period_str)
        
        if years:
            # Return the latest year (last one in the string, typically the end year)
            return int(years[-1])
        
        return 0
    
    try:
        all_projects.sort(key=lambda x: extract_end_year(x.get("period", "")) if isinstance(x, dict) else 0, reverse=True)
        print(f"   📅 Sorted projects by date (latest first)")
    except Exception as e:
        print(f"   ⚠️  Could not sort projects: {e}")
        pass  # If sorting fails, keep original order
    
    # Rename projects sequentially and ensure they are dicts
    renamed_count = 0
    for idx, project in enumerate(all_projects, 1):
        if isinstance(project, dict):
            project["project_name"] = f"Project {idx}"
            renamed_count += 1
        else:
            print(f"   ⚠️  Skipping non-dict project at index {idx}")
    
    # Update the state
    extracted["projects"] = all_projects
    # Keep professional_experiences as empty array (to match source.json structure)
    extracted["professional_experiences"] = []
    
    print(f"   ✓ Anonymized and renamed {renamed_count} projects")
    print(f"✅ Anonymization completed")
    
    return state

# Final formatting node to ensure exact structure match with source.json
def format_output(state: ResumeState) -> ResumeState:
    print(f"\n{'='*80}")
    print(f"📋 Formatting output to match source.json structure...")
    print(f"{'='*80}")
    
    extracted = state["extracted_json"]
    
    # Unwrap nested structures if they exist (in case LLM returned nested format)
    if "overview" in extracted and isinstance(extracted["overview"], dict):
        if "overview" in extracted["overview"]:
            extracted["overview"] = extracted["overview"]["overview"]
    
    # Clean up overview - remove third person references and candidate name
    if "overview" in extracted and isinstance(extracted["overview"], str):
        overview = extracted["overview"]
        personal_info = extracted.get("personal_information", {})
        full_name = personal_info.get("full_name", "")
        
        # Remove name from overview if present
        if full_name:
            import re
            # Remove exact name mentions
            overview = re.sub(rf'\b{re.escape(full_name)}\b', '', overview, flags=re.IGNORECASE)
            # Remove first/last name separately
            name_parts = full_name.split()
            for name_part in name_parts:
                if len(name_part) > 2:  # Avoid removing short words
                    overview = re.sub(rf'\b{re.escape(name_part)}\b', '', overview, flags=re.IGNORECASE)
        
        # Remove common third person patterns
        overview = re.sub(r'\b(He|She|They)\s+(is|has|possesses|holds)\b', '', overview, flags=re.IGNORECASE)
        overview = re.sub(r'^(is a|is an)\s+', '', overview, flags=re.IGNORECASE)  # Remove leading "is a"
        
        # Clean up extra spaces and capitalization
        overview = ' '.join(overview.split())  # Remove extra spaces
        if overview:
            overview = overview[0].upper() + overview[1:]  # Capitalize first letter
            extracted["overview"] = overview
            print(f"   ✓ Overview cleaned (removed third-person references)")
    
    if "education" in extracted and isinstance(extracted["education"], dict):
        if "education" in extracted["education"]:
            extracted["education"] = extracted["education"]["education"]
    
    if "skills" in extracted and isinstance(extracted["skills"], dict):
        if "skills" in extracted["skills"]:
            extracted["skills"] = extracted["skills"]["skills"]
    
    if "tools_and_certifications" in extracted and isinstance(extracted["tools_and_certifications"], dict):
        if "tools_and_certifications" in extracted["tools_and_certifications"]:
            extracted["tools_and_certifications"] = extracted["tools_and_certifications"]["tools_and_certifications"]
    
    if "languages" in extracted and isinstance(extracted["languages"], dict):
        if "languages" in extracted["languages"]:
            extracted["languages"] = extracted["languages"]["languages"]
    
    # Validate and clean languages - filter out non-language strings
    if "languages" in extracted:
        languages = extracted.get("languages", [])
        if isinstance(languages, list):
            # List of common invalid entries to filter out
            invalid_terms = {
                'bengaluru', 'bangalore', 'mumbai', 'delhi', 'pune', 'hyderabad',
                'india', 'usa', 'uk', 'java', 'python', 'javascript', 'c++', 
                'aws', 'azure', 'gcp', 'sql', 'nosql', 'rest', 'api'
            }
            # Valid common language names
            valid_languages = {
                'english', 'hindi', 'spanish', 'french', 'german', 'chinese',
                'japanese', 'korean', 'arabic', 'portuguese', 'russian',
                'italian', 'dutch', 'swedish', 'polish', 'turkish', 'vietnamese',
                'thai', 'indonesian', 'malay', 'bengali', 'tamil', 'telugu',
                'marathi', 'gujarati', 'kannada', 'malayalam', 'punjabi', 'urdu'
            }
            
            cleaned_languages = []
            for lang in languages:
                if isinstance(lang, str):
                    lang_lower = lang.lower().strip()
                    # Check if it's not an invalid term and is a valid language
                    if lang_lower not in invalid_terms and lang_lower in valid_languages:
                        cleaned_languages.append(lang)
            
            # If LLM returned too many languages (likely hallucinating) or none, use default
            # Most resumes have 1-4 languages, if more than 5, it's likely wrong
            if not cleaned_languages or len(cleaned_languages) > 5:
                extracted["languages"] = ["English", "Hindi"]
                if len(cleaned_languages) > 5:
                    print(f"   ⚠️  Too many languages detected ({len(cleaned_languages)}), likely LLM hallucination. Using default: English, Hindi")
                else:
                    print(f"   ⚠️  No valid languages found, using default: English, Hindi")
            else:
                extracted["languages"] = cleaned_languages
                print(f"   ✓ Languages extracted: {', '.join(cleaned_languages)}")
        else:
            # If languages is not a list, set default
            extracted["languages"] = ["English", "Hindi"]
    else:
        # If languages field doesn't exist, set default
        extracted["languages"] = ["English", "Hindi"]
    
    if "metadata" in extracted and isinstance(extracted["metadata"], dict):
        if "metadata" in extracted["metadata"]:
            extracted["metadata"] = extracted["metadata"]["metadata"]
    
    # Ensure professional_experiences exists as empty array
    if "professional_experiences" not in extracted:
        extracted["professional_experiences"] = []
    
    print(f"   ✓ Structure formatted to match source.json")
    print(f"✅ Formatting completed")
    
    return state

# Build the graph
def build_workflow(model_name: str = LOCAL_MODEL_NAME):
    """Build the workflow graph with the specified model — single LLM call."""
    workflow = StateGraph(ResumeState)

    # Single extraction node + post-processing
    workflow.add_node("extract_all", extract_all_sections)
    workflow.add_node("anonymize_and_rename", anonymize_and_rename_projects)
    workflow.add_node("format_output", format_output)

    workflow.set_entry_point("extract_all")
    workflow.add_edge("extract_all", "anonymize_and_rename")
    workflow.add_edge("anonymize_and_rename", "format_output")
    workflow.add_edge("format_output", END)

    return workflow.compile()

# Create default workflow
app_langchain = build_workflow()

# Function to extract text from PDF
def extract_text_from_pdf(pdf_path: str, use_ocr: bool = False) -> str:
    """
    Extracts raw text from a PDF, preserving layout where possible.
    If use_ocr=True, falls back to OCR for scanned PDFs.
    """
    text = ""
    try:
        if use_ocr:
            # OCR fallback: Convert PDF to images and extract text
            images = convert_from_path(pdf_path)
            for image in images:
                text += pytesseract.image_to_string(image) + "\n"
        else:
            # Layout-aware extraction with pdfplumber
            with pdfplumber.open(pdf_path) as pdf:
                for page in pdf.pages:
                    # Extract text, tables, etc.
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
                    # Optionally extract tables as text (if resumes have skill tables)
                    tables = page.extract_tables()
                    for table in tables:
                        for row in table:
                            text += " | ".join([str(cell) for cell in row if cell]) + "\n"
        # Basic cleaning: Remove extra newlines and whitespace
        text = "\n".join(line.strip() for line in text.splitlines() if line.strip())
    except Exception as e:
        raise ValueError(f"Error extracting from PDF: {str(e)}")
    return text

# Updated usage function for PDF input
def extract_resume_from_pdf(pdf_path: str, use_ocr: bool = False, model_name: str = LOCAL_MODEL_NAME) -> Dict:
    """Extract resume from PDF using specified model."""
    print(f"\n{'='*80}")
    print(f"🤖 Using model: {model_name}")
    print(f"{'='*80}\n")
    
    # Build workflow with specified model
    workflow = build_workflow(model_name)
    
    resume_text = extract_text_from_pdf(pdf_path, use_ocr=use_ocr)
    initial_state = {
        "resume_text": resume_text,
        "extracted_json": {},
        "errors": [],
        "_model_name": model_name,
    }
    result = workflow.invoke(initial_state)
    
    # Ensure the final dictionary has all keys from the Pydantic model for validation
    final_json = result.get("extracted_json", {})
    final_json["errors"] = result.get("errors", [])
    
    # Add missing keys with default values if they don't exist
    for key, value in ExtractedResume.model_fields.items():
        if key not in final_json:
            final_json[key] = value.default

    return final_json

# --- End of logic from resume_extractor_local.py ---

# ─────────────────────────────────────────────────────────────────────────────
# Presidio PII anonymization helpers  (Workflow 3 — Privacy Mode)
# ─────────────────────────────────────────────────────────────────────────────

# In-memory store for PII token mappings keyed by session UUID.
# Kept in a simple dict — suitable for a single-user local server.
_pii_sessions: Dict[str, Dict] = {}

# Lazy Presidio engine singletons
_presidio_analyzer: Any = None
_presidio_anonymizer: Any = None


def _get_presidio_analyzer():
    global _presidio_analyzer
    if _presidio_analyzer is None:
        _presidio_analyzer = AnalyzerEngine()
    return _presidio_analyzer


def _get_presidio_anonymizer():
    global _presidio_anonymizer
    if _presidio_anonymizer is None:
        _presidio_anonymizer = AnonymizerEngine()
    return _presidio_anonymizer


def anonymize_text_with_presidio(
    text: str,
    entities: Optional[List[str]] = None,
) -> tuple:
    """
    Detect and replace PII tokens in *text* using Microsoft Presidio.

    Returns:
        (anonymized_text, token_mapping)
        token_mapping: {"<<PERSON_1>>": "John Doe", "<<EMAIL_ADDRESS_1>>": "john@example.com", ...}
    """
    if not PRESIDIO_AVAILABLE:
        raise ValueError(
            "presidio-analyzer is not installed. Run: pip install presidio-analyzer presidio-anonymizer && python -m spacy download en_core_web_lg"
        )

    if entities is None:
        # Exclude URL from default entities since it conflicts with EMAIL_ADDRESS
        entities = ["PERSON", "EMAIL_ADDRESS", "PHONE_NUMBER", "LOCATION"]

    if not text or not text.strip():
        return text, {}

    analyzer = _get_presidio_analyzer()
    # Use lower score_threshold (0.35 vs default 0.5) to catch more name variations, especially at doc start
    analysis_results = analyzer.analyze(text=text, language="en", entities=entities, score_threshold=0.35)

    # Fallback: detect capitalized name patterns at start of document  
    # (names like "John Doe" or "Sushant Sasidhar" often missed by NER on first occurrence)
    if not any(r.entity_type == "PERSON" for r in analysis_results):
        import re as _re2
        lines = text.split('\n')
        if lines:
            job_title_keywords = {"architect", "engineer", "manager", "analyst", "developer",
                                  "director", "officer", "specialist", "consultant", "lead",
                                  "associate", "executive", "coordinator", "administrator", "technician"}
            for line in lines[:6]:
                line_stripped = line.strip()
                # Match Title Case: "Sushant Sasidhar"
                name_match = _re2.match(r'^([A-Z][a-z]+)\s+([A-Z][a-z]+)\s*$', line_stripped)
                # Match ALL CAPS: "ASHISH RANJAN"
                if not name_match:
                    name_match = _re2.match(r'^([A-Z]{2,})\s+([A-Z]{2,})\s*$', line_stripped)
                if name_match:
                    g1, g2 = name_match.group(1), name_match.group(2)
                    full_name = f"{g1} {g2}"
                    # Skip common job title keywords
                    if not any(kw in full_name.lower() for kw in job_title_keywords):
                        pos = text.find(full_name)
                        if pos >= 0 and not any(full_name in text[r.start:r.end] for r in analysis_results):
                            class _PersonResult:
                                def __init__(self, s, e):
                                    self.entity_type = "PERSON"
                                    self.start = s
                                    self.end = e
                            analysis_results.append(_PersonResult(pos, pos + len(full_name)))
                            break

    if not analysis_results:
        return text, {}

    # ── Fix: drop PHONE_NUMBER detections that are actually dates ──────────────
    # Presidio often mistakes date strings like "2024", "09/2016", "01/2020 - 12/2022"
    # for phone numbers.  We skip any PHONE_NUMBER whose text looks like a date.
    import re as _re
    # Matches: "2024", "09/2016", "01/2020 - 12/2022", "Jan 2020", etc.
    DATE_LIKE = _re.compile(
        r'^\d{1,2}[/\-\s]+\d{4}'                            # "09/2016" or "09-2016"
        r'|^\d{4}$'                                          # bare 4-digit year
        r'|\d{1,2}[/\-]\d{4}.*\d{1,2}[/\-]\d{4}'           # "01/2020 - 12/2022"
        r'|[A-Za-z]{3,9}\s+\d{4}',                          # "January 2020", "Jan 2020"
        _re.IGNORECASE
    )
    DATE_CONTEXT = _re.compile(r'(\d{1,2}[/\-]\s*$|^\s*\d{1,2}[/\-])')

    filtered_for_dates = []
    for result in analysis_results:
        if result.entity_type == "PHONE_NUMBER":
            detected = text[result.start:result.end].strip()
            # Matches date-like pattern
            if DATE_LIKE.match(detected):
                continue
            # Pure 4-digit year that's a calendar year
            if _re.match(r'^\d{4}$', detected):
                year_val = int(detected)
                if 1990 <= year_val <= 2035:
                    continue
            # Short digit sequence that appears right after a MM/ prefix in context
            context_before = text[max(0, result.start - 4):result.start]
            context_after  = text[result.end:result.end + 4]
            if DATE_CONTEXT.search(context_before) or DATE_CONTEXT.search(context_after):
                continue
        filtered_for_dates.append(result)
    analysis_results = filtered_for_dates

    # Filter out overlapping/nested detections (e.g., URL inside EMAIL_ADDRESS)
    # Keep EMAIL over URL, PERSON over anything else
    analysis_results_filtered = []
    analysis_results = sorted(analysis_results, key=lambda r: (r.start, r.end - r.start))
    
    for i, result in enumerate(analysis_results):
        is_nested = False
        for j, other in enumerate(analysis_results):
            if i == j:
                continue
            # Check if result overlaps with other
            if result.start >= other.start and result.end <= other.end:
                # result is nested in other — keep the longer/higher-priority one
                if result.entity_type in ("PERSON", "EMAIL_ADDRESS") and other.entity_type in ("URL",):
                    # Keep result (higher priority)
                    continue
                else:
                    is_nested = True
                    break
        if not is_nested:
            analysis_results_filtered.append(result)
    
    analysis_results = analysis_results_filtered

    # Sort descending by start so we replace right-to-left (preserves positions).
    analysis_results = sorted(analysis_results, key=lambda r: r.start, reverse=True)

    entity_counts: Dict[str, int] = {}
    token_mapping: Dict[str, str] = {}     # token  -> original value  (for decryption)
    value_to_token: Dict[str, str] = {}    # "TYPE:value" -> token      (deduplication)

    anonymized = text
    for result in analysis_results:
        entity_type = result.entity_type
        original_value = text[result.start : result.end]  # positions from original text

        # Skip very short detections that might be fragments
        if len(original_value.strip()) < 2:
            continue

        dedup_key = f"{entity_type}:{original_value}"
        if dedup_key in value_to_token:
            token = value_to_token[dedup_key]
        else:
            entity_counts[entity_type] = entity_counts.get(entity_type, 0) + 1
            token = f"<<{entity_type}_{entity_counts[entity_type]}>>"
            value_to_token[dedup_key] = token
            token_mapping[token] = original_value

        # Replace in anonymized text (right-to-left keeps earlier positions intact)
        anonymized = anonymized[: result.start] + token + anonymized[result.end :]

    # Clean up: only whitespace cleanup, don't touch tokens
    import re
    # Clean whitespace: multiple spaces/tabs to single space
    anonymized = re.sub(r'[ \t]{2,}', ' ', anonymized)
    # RemoveTrailing spaces and normalize lines
    lines = [line.rstrip() for line in anonymized.split('\n')]
    anonymized = '\n'.join(lines)
    # Remove multiple consecutive empty lines (keep max 2)
    anonymized = re.sub(r'\n\n\n+', '\n\n', anonymized)

    return anonymized, token_mapping


def decrypt_json_recursive(obj: Any, mapping: Dict[str, str]) -> Any:
    """Recursively traverse a JSON-compatible object and replace all PII tokens."""
    if isinstance(obj, str):
        result = obj
        for token, original in mapping.items():
            result = result.replace(token, original)
        return result
    elif isinstance(obj, dict):
        return {k: decrypt_json_recursive(v, mapping) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [decrypt_json_recursive(item, mapping) for item in obj]
    else:
        return obj


def generate_pii_safe_prompt(anonymized_text: str, entities_found: List[str]) -> str:
    """
    Build a self-contained LLM prompt that includes the anonymized resume text
    and instructs the LLM to preserve all PII tokens verbatim.
    Uses the same rich extraction instructions as the Workflow 2 prompt, with
    privacy-token rules prepended.
    """
    token_note = ""
    if entities_found:
        examples = ", ".join(f"<<{e}_1>>" for e in entities_found[:3])
        token_note = (
            f"⚠️  PRIVACY TOKENS: This resume text contains anonymized placeholders such as "
            f"{examples}. You MUST copy these tokens EXACTLY as they appear into your JSON output. "
            f"Do NOT replace, guess, or expand any <<TOKEN>> placeholder.\n\n"
        )

    return f"""{token_note}Please extract the following information from my resume and return it in this exact JSON format. Ensure all extracted content is polished, professional, grammatically correct, and written in clear, simple language appropriate for a professional resume:

{{
  "personal_information": {{
    "full_name": "[Extract full name — or preserve the <<PERSON_N>> token if the name was anonymized]",
    "current_position": "[Extract current job title/position — ensure professional phrasing]",
    "years_of_experience": "[Extract experience level, e.g., '5+' — DO NOT include the word 'years']",
    "specialization": "[Extract main area of expertise — use professional terminology]"
  }},
  "overview": "[Extract or craft a professional summary in 2-3 polished sentences with perfect grammar, highlighting key strengths and experience. IMPORTANT: Write in FIRST PERSON from the candidate's perspective, NOT third person. Do NOT use the candidate's name. Example: 'Results-driven engineer with 8+ years...' NOT 'John Doe is a professional...']",
  "education": [
    "[Degree name only — e.g., 'Bachelor of Science in Computer Science', 'Master of Business Administration']",
    "[Add more degree names as needed — DO NOT include university/institution or year]"
  ],
  "skills": [
    "[Skill 1 — use proper capitalization and professional terminology]",
    "[Add all technical skills as separate array items — group related skills logically]"
  ],
  "tools_and_certifications": [
    "[Tool 1 — list all tools first]",
    "[Certification 1 — list certifications after tools]",
    "[IMPORTANT: List ALL tools first, then ALL certifications. Do NOT repeat items that appear in the skills section]"
  ],
  "projects": [
    {{
      "project_name": "[Project or Company name — NO real company names]",
      "role": "[Your role/position — use professional job titles]",
      "period": "[Time period, e.g., 'Jan 2020 - Dec 2022']",
      "achievements": [
        "[Polished achievement statement with metrics if available]",
        "[Add ALL responsibilities and accomplishments as separate items]"
      ]
    }}
  ],
  "languages": [
    "[Language 1 (Proficiency level)]",
    "[If no spoken languages detected, use 'English (Fluent)' and 'Hindi (Fluent)' as defaults]"
  ]
}}

CRITICAL REQUIREMENTS:
- Return ONLY the JSON object, no additional text before or after
- Use proper JSON formatting with double quotes
- Ensure all strings are properly escaped
- PRESERVE ALL <<TYPE_N>> tokens exactly — never replace or modify them
- Include ALL relevant information from the resume

CONTENT QUALITY STANDARDS:
- All text must be grammatically correct with perfect spelling
- Use professional, clear, and simple language
- Use active voice and strong action verbs for achievements
- Verify proper capitalization of proper nouns, job titles, and technologies
- For projects, include ALL professional experience entries

SPECIFIC FIELD INSTRUCTIONS:
- years_of_experience: DO NOT include the word "years" — just the number (e.g., "5+" not "5+ years")
- education: Include ONLY the degree name, NO university/institution or year
- tools_and_certifications: List ALL tools FIRST, then ALL certifications. Do NOT duplicate items from skills section
- skills vs tools_and_certifications: Keep these sections distinct — no repetition between them
- projects: Sort by most recent FIRST (latest start date or 'Present' at the top)
- languages: If no languages detected, default to ["English (Fluent)", "Hindi (Fluent)"]

--- RESUME TEXT (anonymized) ---
{anonymized_text}
--- END RESUME TEXT ---"""


# Pydantic model for the decrypt endpoint
class PiiDecryptRequest(BaseModel):
    session_token: str
    llm_json: Dict[str, Any]


# FastAPI app
app = FastAPI(title="Resume Extractor API", version="1.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, replace with specific origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
static_dir = Path(__file__).parent / "static"
static_dir.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

@app.get("/")
def read_root():
    """Serve the frontend HTML"""
    html_path = static_dir / "index.html"
    if html_path.exists():
        return FileResponse(html_path)
    return {"message": "Resume Extractor API is running. Frontend not found. Use the /extract-resume/ endpoint to upload a PDF."}

@app.post("/extract-resume/", response_model=ExtractedResume)
async def extract_resume_endpoint(file: UploadFile = File(...), model: str = Form(LOCAL_MODEL_NAME)):
    """Extract resume data from uploaded PDF with specified model"""
    if file.content_type != "application/pdf":
        raise HTTPException(status_code=400, detail="Invalid file type. Please upload a PDF.")

    # Validate model name
    valid_models = ["gemma3:1b", "llama3.2:3b", "llama3:8b", "deepseek-r1:8b", "qwen2.5:7b", "gpt-oss:20b"]
    if model not in valid_models:
        raise HTTPException(status_code=400, detail=f"Invalid model. Choose from: {', '.join(valid_models)}")

    print(f"\n{'='*80}")
    print(f"📥 RECEIVED REQUEST")
    print(f"   File: {file.filename}")
    print(f"   Model selected: {model}")
    print(f"{'='*80}\n")

    try:
        # Save the uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as temp_pdf:
            temp_pdf.write(await file.read())
            temp_pdf_path = temp_pdf.name

        # Process the PDF with selected model
        extracted_data = extract_resume_from_pdf(temp_pdf_path, model_name=model)

        # Clean up the temporary file
        os.unlink(temp_pdf_path)

        return extracted_data

    except Exception as e:
        # Clean up the temp file in case of an error during processing
        if 'temp_pdf_path' in locals() and os.path.exists(temp_pdf_path):
            os.unlink(temp_pdf_path)
        raise HTTPException(status_code=500, detail=f"An error occurred during resume processing: {str(e)}")

@app.post("/generate-pdf/")
async def generate_pdf_endpoint(data: ExtractedResume):
    """Generate PDF from extracted/edited resume data using the same template as resume_extractor_local.py"""
    try:
        print(f"\n{'='*80}")
        print(f"📄 Generating PDF/HTML from edited data...")
        print(f"{'='*80}")
        
        # Setup Jinja2 environment - look for template in parent directory (same as resume_extractor_local.py)
        template_dir = Path(__file__).parent.parent
        print(f"Template directory: {template_dir}")
        
        env = Environment(
            loader=FileSystemLoader(str(template_dir)),
            autoescape=select_autoescape(['html', 'xml'])
        )
        
        # Load Jinja2 template
        template_file = 'final_template.jinja'
        template_path = template_dir / template_file
        
        if not template_path.exists():
            raise HTTPException(
                status_code=500, 
                detail=f"Template file not found: {template_path}"
            )
        
        print(f"✓ Template found: {template_path}")
        template = env.get_template(template_file)
        
        # Prepare data with safe defaults (same structure as resume_extractor_local.py)
        personal_info = data.personal_information
        
        template_data = {
            'personal_information': {
                'full_name': personal_info.get('full_name', ''),
                'current_position': personal_info.get('current_position', ''),
                'years_of_experience': personal_info.get('years_of_experience', '0'),
                'specialization': personal_info.get('specialization', ''),
                'current_company': personal_info.get('current_company', '')
            },
            'overview': data.overview,
            'education': data.education,
            'skills': data.skills,
            'tools_and_certifications': data.tools_and_certifications,
            'projects': [p.dict() if hasattr(p, 'dict') else p for p in data.projects],
            'languages': data.languages
        }
        
        print(f"✓ Data prepared for template")
        print(f"  Name: {template_data['personal_information']['full_name']}")
        print(f"  Projects: {len(template_data['projects'])}")
        
        # Render the template to HTML
        html_output = template.render(**template_data)
        print(f"✓ HTML rendered ({len(html_output)} characters)")
        
        # Try to convert HTML to PDF using weasyprint
        try:
            from weasyprint import HTML, CSS
            import shutil
            
            print(f"🖨️  Converting HTML to PDF with WeasyPrint...")
            
            # Copy logo to template directory for WeasyPrint to find it
            static_logo = Path(__file__).parent / "static" / "infobeans_logo.png"
            template_logo = template_dir / "infobeans_logo.png"
            
            if static_logo.exists() and not template_logo.exists():
                shutil.copy2(static_logo, template_logo)
                print(f"✓ Copied logo to template directory")
            elif static_logo.exists():
                print(f"✓ Logo already exists in template directory")
            else:
                print(f"⚠️  Logo not found at {static_logo}")
            
            # Create PDF from HTML with base_url for relative paths
            pdf_bytes = HTML(string=html_output, base_url=str(template_dir)).write_pdf()
            
            print(f"✅ PDF generated successfully ({len(pdf_bytes)} bytes)")
            
            # Return PDF as response
            return Response(
                content=pdf_bytes,
                media_type="application/pdf",
                headers={
                    "Content-Disposition": f"attachment; filename={personal_info.get('full_name', 'resume').replace(' ', '_')}_formatted.pdf"
                }
            )
        except ImportError:
            # Fallback: If weasyprint not available, return HTML
            print(f"⚠️  WeasyPrint not installed, returning HTML fallback")
            print(f"   User can use browser's Print to PDF feature")
            
            return Response(
                content=html_output.encode('utf-8'),
                media_type="text/html",
                headers={
                    "Content-Disposition": f"inline; filename={personal_info.get('full_name', 'resume').replace(' ', '_')}_formatted.html"
                }
            )
        except Exception as weasy_error:
            # If WeasyPrint fails for any reason, return HTML
            print(f"⚠️  WeasyPrint error: {str(weasy_error)}")
            print(f"   Returning HTML fallback")
            
            return Response(
                content=html_output.encode('utf-8'),
                media_type="text/html",
                headers={
                    "Content-Disposition": f"inline; filename={personal_info.get('full_name', 'resume').replace(' ', '_')}_formatted.html"
                }
            )
    
    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        print(f"❌ Error generating PDF/HTML:")
        print(error_trace)
        raise HTTPException(status_code=500, detail=f"Error generating resume: {str(e)}\n\nCheck server logs for details.")


# ─────────────────────────────────────────────────────────────────────────────
# Workflow 3 — Privacy Mode endpoints
# ─────────────────────────────────────────────────────────────────────────────

@app.post("/extract-and-anonymize/")
async def extract_and_anonymize_endpoint(file: UploadFile = File(...)):
    """
    Workflow 3 – Step 1:
    Extract text from an uploaded PDF, anonymize PII with Microsoft Presidio,
    and return an LLM-ready prompt together with a session token used for
    decryption later.  No raw PII leaves the server.
    """
    if not PRESIDIO_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail=(
                "Presidio is not installed on this server. "
                "Run: pip install presidio-analyzer presidio-anonymizer "
                "&& python -m spacy download en_core_web_lg"
            ),
        )

    if file.content_type != "application/pdf":
        raise HTTPException(status_code=400, detail="Invalid file type. Please upload a PDF.")

    temp_pdf_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            tmp.write(await file.read())
            temp_pdf_path = tmp.name

        print(f"\n{'='*80}")
        print(f"🔒 PRIVACY MODE: Extracting + anonymizing PDF: {file.filename}")
        print(f"{'='*80}")

        # 1. Extract raw text from PDF
        resume_text = extract_text_from_pdf(temp_pdf_path)
        os.unlink(temp_pdf_path)
        temp_pdf_path = None

        # 2. Anonymize PII with Presidio (URL excluded — conflicts with EMAIL_ADDRESS)
        pii_entities = ["PERSON", "EMAIL_ADDRESS", "PHONE_NUMBER", "LOCATION"]
        anonymized_text, token_mapping = anonymize_text_with_presidio(resume_text, pii_entities)

        entity_count = len(token_mapping)
        entities_found = sorted(set(t.split("_")[0].lstrip("<") for t in token_mapping))

        print(f"   ✓ Anonymized {entity_count} unique PII values: {', '.join(entities_found) or 'none'}")

        # 3. Generate LLM-ready prompt
        prompt = generate_pii_safe_prompt(anonymized_text, entities_found)

        # 4. Store mapping server-side under a session token
        session_token = str(uuid.uuid4())
        _pii_sessions[session_token] = {
            "mapping": token_mapping,
            "original_text": resume_text,
        }

        print(f"   ✓ Session token created: {session_token[:8]}…")
        print(f"✅ Privacy Mode extraction complete")

        return {
            "session_token": session_token,
            "prompt": prompt,
            "entity_count": entity_count,
            "entities_found": entities_found,
        }

    except HTTPException:
        raise
    except Exception as exc:
        if temp_pdf_path and os.path.exists(temp_pdf_path):
            os.unlink(temp_pdf_path)
        raise HTTPException(status_code=500, detail=f"Error processing PDF: {str(exc)}")


@app.post("/decrypt-resume-json/")
async def decrypt_resume_json_endpoint(request: PiiDecryptRequest):
    """
    Workflow 3 – Step 2:
    Accept JSON produced by an external LLM (which still contains <<TOKEN>>
    placeholders), look up the session mapping on the server, and return the
    fully decrypted JSON ready for the editor.
    """
    if request.session_token not in _pii_sessions:
        raise HTTPException(
            status_code=404,
            detail="Session not found or expired. Please re-upload your PDF.",
        )

    mapping = _pii_sessions[request.session_token]["mapping"]

    try:
        decrypted = decrypt_json_recursive(request.llm_json, mapping)

        # Sort projects most-recent-first (same logic as workflow 1)
        if isinstance(decrypted.get("projects"), list):
            import re as _re
            def _end_year(project: Any) -> int:
                period = project.get("period", "") if isinstance(project, dict) else ""
                if "present" in period.lower() or "current" in period.lower():
                    return 9999
                years = _re.findall(r'\b(19|20)\d{2}\b', period)
                return int(years[-1]) if years else 0
            decrypted["projects"] = sorted(
                decrypted["projects"],
                key=_end_year,
                reverse=True
            )

        print(f"✅ Privacy Mode: decrypted JSON for session {request.session_token[:8]}…")
        return decrypted
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Error decrypting JSON: {str(exc)}")


@app.get("/health")
def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "default_model": LOCAL_MODEL_NAME,
        "available_models": [
            "gemma3:1b",
            "llama3.2:3b",
            "llama3:8b",
            "deepseek-r1:8b",
            "qwen2.5:7b",
            "gpt-oss:20b"
        ]
    }

# To run this app:
# 1. Make sure you are in the 'backend' directory.
# 2. Run: uvicorn main:app --reload --host 0.0.0.0 --port 8000
# 3. Open browser: http://localhost:8000
# 4. The frontend will be served at the root URL
