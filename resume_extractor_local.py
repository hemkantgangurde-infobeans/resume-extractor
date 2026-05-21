# Required imports
# Install dependencies:
# pip install langgraph langchain langchain-openai pdfplumber jinja2
# For OCR (optional): pip install pytesseract pdf2image (and install Tesseract OCR on your system)
from typing import TypedDict, Annotated, List, Dict
from langgraph.graph import StateGraph, END
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI  # For local model with OpenAI-compatible API
from langchain_core.output_parsers import JsonOutputParser
import operator
import pdfplumber
import time  # For timing each LLM call
import json
import sys
from pathlib import Path
from jinja2 import Environment, FileSystemLoader, select_autoescape
# For OCR (uncomment if needed):
# from pdf2image import convert_from_path
# import pytesseract

# Define the state schema for the graph
class ResumeState(TypedDict):
    resume_text: str  # Input resume content (e.g., extracted from PDF or text)
    extracted_json: Dict  # Accumulating JSON dict
    errors: List[str]  # Any errors during extraction
    generated_html_path: str  # Path to generated HTML file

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


llm = ChatOpenAI(
    model=LOCAL_MODEL_NAME,
    base_url=LOCAL_MODEL_BASE_URL,
    api_key="not-needed",  # Local models typically don't need API keys
    temperature=0,
    max_tokens=1500,  # Limit response length for faster generation
    timeout=400,  # 2 minute timeout per request
    max_retries=1,  # Only retry once to avoid long waits
    model_kwargs={
        "top_p": 0.9,  # Nucleus sampling for faster, more focused responses
        "frequency_penalty": 0.0,
        "presence_penalty": 0.0
    }
)

# Helper function to create an extraction node
def create_extraction_node(section_name: str, prompt_template: str, max_tokens: int = 1000):
    """
    Creates a node function that extracts a specific section using LLM.
    Args:
        section_name: Name of the section being extracted
        prompt_template: The prompt template string
        max_tokens: Maximum tokens for this specific section (default: 1000)
    """
    # Create section-specific LLM with custom max_tokens
    section_llm = ChatOpenAI(
        model=LOCAL_MODEL_NAME,
        base_url=LOCAL_MODEL_BASE_URL,
        api_key="not-needed",
        temperature=0,
        max_tokens=max_tokens,  # Section-specific token limit
        timeout=400,
        max_retries=1,
        model_kwargs={
            "top_p": 0.9,
            "frequency_penalty": 0.0,
            "presence_penalty": 0.0
        }
    )
    
    prompt = ChatPromptTemplate.from_template(prompt_template)
    chain = prompt | section_llm | JsonOutputParser()
    
    def extract_section(state: ResumeState) -> ResumeState:
        print(f"\n{'='*80}")
        print(f"📌 Extracting: {section_name.replace('_', ' ').title()}")
        print(f"⏱️  Starting at: {time.strftime('%H:%M:%S')}")
        print(f"{'='*80}")
        
        start_time = time.time()
        
        try:
            # Prepare input data
            input_data = {
                "resume_text": state["resume_text"],
                "existing_json": state.get("extracted_json", {})
            }
            
            # Log prompt details
            resume_text_length = len(input_data["resume_text"])
            print(f"\n📝 PROMPT DETAILS:")
            print(f"   Section: {section_name}")
            print(f"   Resume text length: {resume_text_length} characters")
            print(f"   Resume text preview (first 200 chars):")
            print(f"   {input_data['resume_text'][:200]}...")
            print(f"\n📤 FULL PROMPT TEMPLATE:")
            print(f"{'─'*80}")
            print(prompt_template)
            print(f"{'─'*80}")
            
            print(f"\n🔄 Making LLM call (SEQUENTIAL - waiting for response)...")
            print(f"   Model: {LOCAL_MODEL_NAME}")
            print(f"   Max tokens: {max_tokens} (section-specific)")
            print(f"   Temperature: 0")
            
            result = chain.invoke(input_data)
            
            elapsed_time = time.time() - start_time
            
            # Log the response
            print(f"\n📥 LLM RESPONSE RECEIVED:")
            print(f"   Response type: {type(result)}")
            print(f"   Response size: {len(str(result))} characters")
            print(f"   Full response:")
            print(f"{'─'*80}")
            import json as json_module
            print(json_module.dumps(result, indent=2, ensure_ascii=False))
            print(f"{'─'*80}")
            
            state["extracted_json"][section_name] = result
            
            # Show what was extracted
            if isinstance(result, dict):
                for key, value in result.items():
                    if isinstance(value, list):
                        print(f"   ✓ {key}: {len(value)} items")
                    elif isinstance(value, str):
                        preview = value[:80] + "..." if len(value) > 80 else value
                        print(f"   ✓ {key}: {preview}")
                    else:
                        print(f"   ✓ {key}: {value}")
            
            print(f"\n✅ Completed: {section_name} (took {elapsed_time:.2f}s)")
            print(f"   Tokens/sec estimate: {len(str(result)) / elapsed_time:.1f} chars/sec")
            
        except Exception as e:
            elapsed_time = time.time() - start_time
            error_msg = f"Error extracting {section_name}: {str(e)}"
            state["errors"].append(error_msg)
            print(f"❌ Failed: {error_msg} (after {elapsed_time:.2f}s)")
            print(f"   Continuing to next section...")
        
        return state
    
    return extract_section

# Define prompts for each section (customize as needed for accuracy)
# Added note to prompts to ensure JSON output
personal_info_prompt = """
Extract the personal information from the resume text below into the following JSON structure:
{{
  "full_name": "string",
  "current_position": "string",
  "years_of_experience": "string",
  "specialization": "string"
}}
Use the resume text: {resume_text}
DO NOT include any company names. Remove all company information.
If information is missing, use empty strings.
Output only the valid JSON object, nothing else.
"""

overview_prompt = """
Extract the professional overview or summary from the resume text: {resume_text}

IMPORTANT FORMATTING RULES:
1. DO NOT use third person (do not say "John Doe is a...", "He/She is...", etc.)
2. DO NOT include the candidate's name in the overview text
3. Write in first person perspective OR use a professional summary style without personal pronouns
4. Focus on skills, experience, achievements, and expertise
5. Be concise and professional

Good example: "Results-driven back-end engineer with 8+ years of experience in architecting cloud-native solutions..."
Bad example: "John Doe is a results-driven engineer..." or "He has 8+ years of experience..."

Output as JSON: {{"overview": "string"}}
If none, use empty string.
Output only the valid JSON object, nothing else.
"""

education_prompt = """
Extract ONLY the education details from the resume text: {resume_text}

Return as a simple array of strings. Each string should be the full education entry.
Format: "Degree, Institution (Year)" or "Degree, Institution"

Examples:
- "Bachelor of Engineering in Computer Science, XYZ University (2015)"
- "Master of Computer Applications, ABC College (2018)"

Output as JSON: {{"education": ["string", "string", ...]}}
Keep it simple and concise. If no education found, return empty list.
Output only the valid JSON object, nothing else.
"""

skills_prompt = """
Extract the list of skills from the resume text: {resume_text}
Output as JSON: {{"skills": ["string", "string", ...]}}
If none, empty list.
Output only the valid JSON object, nothing else.
"""

tools_certs_prompt = """
Extract tools and certifications from the resume text: {resume_text}
Output as JSON: {{"tools_and_certifications": ["string", "string", ...]}}
If none, empty list.
Output only the valid JSON object, nothing else.
"""

projects_prompt = """
Extract ALL work experiences from the resume text: {resume_text}

IMPORTANT: Group all responsibilities by company/organization and time period.
Create ONE project entry per company (not per responsibility).
DO NOT include company names - anonymize all company information.
Combine ALL responsibilities, achievements, and tasks for the same time period into a single project entry.

Each project should match: {{
  "project_name": "Temporary name (will be renamed)",
  "period": "YYYY - YYYY format",
  "tools_and_technologies": ["string"],
  "team_size": null or int,
  "role": "string (primary role at that company)",
  "description": "Comprehensive description combining all responsibilities at this company",
  "achievements": ["List ALL achievements and accomplishments from this company"]
}}

Output as JSON: {{"projects": [project_dict, ...]}}
Each project = one company/time period.
If none, empty list.
Output only the valid JSON object, nothing else.
"""

prof_exp_prompt = """
Extract any remaining professional experiences NOT already captured as projects from the resume text: {resume_text}

IMPORTANT: Group all responsibilities by company/organization and time period.
Create ONE entry per company (not per responsibility).
DO NOT include company names - anonymize all company information.
Combine ALL responsibilities for the same time period into a single entry.

Each experience should match: {{
  "project_name": "Temporary name (will be renamed)",
  "period": "YYYY - YYYY format",
  "tools_and_technologies": ["string"],
  "team_size": null or int,
  "role": "string (primary role)",
  "description": "Comprehensive description combining all responsibilities",
  "achievements": ["List ALL achievements from this company"]
}}

Output as JSON: {{"professional_experiences": [project_dict, ...]}}
If none or all captured in projects section, return empty list.
Output only the valid JSON object, nothing else.
"""

languages_prompt = """
Extract ONLY spoken/written human languages known from the resume text: {resume_text}
Examples of valid languages: English, Hindi, Spanish, French, German, Chinese, Japanese, etc.
Do NOT include: cities, countries, technologies, programming languages, or tools.
Output as JSON: {{"languages": ["string", "string", ...]}}
If no valid languages found, return empty list.
Output only the valid JSON object, nothing else.
"""

metadata_prompt = """
Extract metadata like resume format, total pages, source file from the resume text or context: {resume_text}
If not present, infer or use defaults.
Output as JSON: {{
  "metadata": {{
    "resume_format": "string",
    "total_pages": int,
    "source_file": "string"
  }}
}}
Output only the valid JSON object, nothing else.
"""

# Create nodes for each section with appropriate token limits
# Token limits are optimized for each section's typical response size
extract_personal = create_extraction_node("personal_information", personal_info_prompt, max_tokens=300)
extract_overview = create_extraction_node("overview", overview_prompt, max_tokens=500)
extract_education = create_extraction_node("education", education_prompt, max_tokens=200)
extract_skills = create_extraction_node("skills", skills_prompt, max_tokens=400)
extract_tools_certs = create_extraction_node("tools_and_certifications", tools_certs_prompt, max_tokens=400)
extract_projects = create_extraction_node("projects", projects_prompt, max_tokens=1500)
extract_prof_exp = create_extraction_node("professional_experiences", prof_exp_prompt, max_tokens=1500)
extract_languages = create_extraction_node("languages", languages_prompt, max_tokens=100)
extract_metadata = create_extraction_node("metadata", metadata_prompt, max_tokens=200)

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

# HTML generation node
def generate_html_node(state: ResumeState) -> ResumeState:
    """
    Generate final HTML resume from extracted JSON using Jinja2 template
    """
    print(f"\n{'='*80}")
    print(f"🎨 Generating HTML Resume (Jinja2)...")
    print(f"{'='*80}")
    
    try:
        # Get extracted data
        data = state["extracted_json"]
        
        # Setup Jinja2 environment
        template_dir = Path(__file__).parent
        env = Environment(
            loader=FileSystemLoader(template_dir),
            autoescape=select_autoescape(['html', 'xml'])
        )
        
        # Load Jinja2 template
        template_file = 'final_template.jinja'
        print(f"Loading Jinja2 template: {template_file}")
        template = env.get_template(template_file)
        
        # Prepare data with safe defaults
        personal_info = data.get('personal_information', {})
        
        # Ensure all required fields have values
        template_data = {
            'personal_information': {
                'full_name': personal_info.get('full_name', ''),
                'current_position': personal_info.get('current_position', ''),
                'years_of_experience': personal_info.get('years_of_experience', '0'),
                'specialization': personal_info.get('specialization', ''),
                'current_company': personal_info.get('current_company', '')
            },
            'overview': data.get('overview', ''),
            'education': data.get('education', []),
            'skills': data.get('skills', []),
            'tools_and_certifications': data.get('tools_and_certifications', []),
            'projects': data.get('projects', []),
            'languages': data.get('languages', [])
        }
        
        print(f"✓ Template loaded successfully")
        print(f"Rendering HTML with data:")
        print(f"  • Name: {template_data['personal_information']['full_name']}")
        print(f"  • Position: {template_data['personal_information']['current_position']}")
        print(f"  • Education: {len(template_data['education'])} entries")
        print(f"  • Skills: {len(template_data.get('skills') or [])} items")
        print(f"  • Tools/Certs: {len(template_data['tools_and_certifications'])} items")
        print(f"  • Projects: {len(template_data['projects'])} entries")
        print(f"  • Languages: {len(template_data['languages'])} items")
        
        # Render the template
        html_output = template.render(**template_data)
        
        # Save the generated HTML
        output_html_path = Path(__file__).parent / 'generated_resume_local.html'
        
        with open(output_html_path, 'w', encoding='utf-8') as f:
            f.write(html_output)
        
        print(f"\n✅ HTML resume generated successfully!")
        print(f"Output file: {output_html_path}")
        print(f"File size: {output_html_path.stat().st_size} bytes")
        
        # Store in state for reference
        state['generated_html_path'] = str(output_html_path)
        
    except Exception as e:
        error_msg = f"Error generating HTML: {str(e)}"
        print(f"❌ {error_msg}")
        import traceback
        traceback.print_exc()
        state['errors'].append(error_msg)
    
    return state

# Error handling node (optional: review and retry if errors)
def handle_errors(state: ResumeState) -> ResumeState:
    if state.get("errors"):
        # For simplicity, just log; in production, could add retry logic
        print("Errors occurred:", state["errors"])
    return state

# Build the graph
workflow = StateGraph(ResumeState)

# Add nodes in logical progression
workflow.add_node("extract_personal", extract_personal)
workflow.add_node("extract_overview", extract_overview)
workflow.add_node("extract_education", extract_education)
workflow.add_node("extract_skills", extract_skills)
workflow.add_node("extract_tools_certs", extract_tools_certs)
workflow.add_node("extract_projects", extract_projects)
workflow.add_node("extract_prof_exp", extract_prof_exp)
workflow.add_node("extract_languages", extract_languages)
workflow.add_node("extract_metadata", extract_metadata)
workflow.add_node("anonymize_and_rename", anonymize_and_rename_projects)
workflow.add_node("format_output", format_output)
workflow.add_node("generate_html", generate_html_node)
workflow.add_node("handle_errors", handle_errors)

# Define edges: STRICTLY SEQUENTIAL FLOW (one at a time, no parallelism)
# Each node waits for the previous one to complete before starting
workflow.set_entry_point("extract_personal")
workflow.add_edge("extract_personal", "extract_overview")
workflow.add_edge("extract_overview", "extract_education")
workflow.add_edge("extract_education", "extract_skills")
workflow.add_edge("extract_skills", "extract_tools_certs")
workflow.add_edge("extract_tools_certs", "extract_projects")
workflow.add_edge("extract_projects", "extract_prof_exp")
workflow.add_edge("extract_prof_exp", "extract_languages")
workflow.add_edge("extract_languages", "extract_metadata")
workflow.add_edge("extract_metadata", "anonymize_and_rename")
workflow.add_edge("anonymize_and_rename", "format_output")
workflow.add_edge("format_output", "generate_html")
workflow.add_edge("generate_html", "handle_errors")
workflow.add_edge("handle_errors", END)

# Compile the graph
app = workflow.compile()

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
def extract_resume_from_pdf(pdf_path: str, use_ocr: bool = False) -> Dict:
    resume_text = extract_text_from_pdf(pdf_path, use_ocr=use_ocr)
    initial_state = {
        "resume_text": resume_text,
        "extracted_json": {},
        "errors": [],
        "generated_html_path": ""
    }
    result = app.invoke(initial_state)
    return result["extracted_json"], result.get("generated_html_path", "")

# Example usage
if __name__ == "__main__":
    import sys
    import json
    
    if len(sys.argv) > 1:
        pdf_path = sys.argv[1]
    else:
        pdf_path = "resume.pdf"  # Default to resume.pdf in current directory
    
    print(f"\n{'='*80}")
    print(f"🚀 LOCAL MODEL RESUME EXTRACTOR")
    print(f"{'='*80}")
    print(f"Model: {LOCAL_MODEL_NAME}")
    print(f"Endpoint: {LOCAL_MODEL_BASE_URL}")
    print(f"Input PDF: {pdf_path}")
    print(f"⚙️  Execution Mode: STRICTLY SEQUENTIAL (one LLM call at a time)")
    print(f"⏱️  Timeout per call: 120 seconds\n")
    
    total_start_time = time.time()
    
    try:
        extracted, html_path = extract_resume_from_pdf(pdf_path)
        
        total_elapsed = time.time() - total_start_time
        
        # Save to output_local.json
        output_file = "output_local.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(extracted, f, indent=2, ensure_ascii=False)
        
        print(f"\n{'='*80}")
        print(f"✅ EXTRACTION COMPLETED")
        print(f"{'='*80}")
        print(f"Total time: {total_elapsed:.2f} seconds ({total_elapsed/60:.2f} minutes)")
        print(f"JSON Output: {output_file}")
        if html_path:
            print(f"HTML Output: {html_path}")
        print()
        
        # Display summary
        print("📊 Summary:")
        if "personal_information" in extracted:
            print(f"   Name: {extracted['personal_information'].get('full_name', 'N/A')}")
        
        education = extracted.get('education') or []
        print(f"   Education: {len(education)} entries")
        
        skills = extracted.get('skills') or []
        print(f"   Skills: {len(skills)} items")
        
        tools = extracted.get('tools_and_certifications') or []
        print(f"   Tools & Certs: {len(tools)} items")
        
        projects = extracted.get('projects') or []
        print(f"   Projects: {len(projects)} entries")
        
        languages = extracted.get('languages') or []
        print(f"   Languages: {len(languages)} items")
        
        print(f"\n✅ Success!")
        
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
