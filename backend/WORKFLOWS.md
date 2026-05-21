# Resume AI Studio - Workflow Guide

## Overview
The application now supports **two workflows** for generating professional resumes:

---

## Workflow 1: Upload Resume (Existing)
**Best for:** Users who want fully automated extraction using the built-in AI

### Steps:
1. Click on the **"Upload Resume"** tab (default)
2. Upload your PDF resume
3. Select an AI model (Gemma, Llama, DeepSeek, etc.)
4. Click "Extract Resume Data"
5. Wait for AI to analyze (30s - 2min depending on model)
6. Review and edit the extracted data
7. Generate PDF

### Features:
- Fully automated extraction
- Multiple AI model options
- Real-time progress tracking
- Timer showing elapsed time

---

## Workflow 2: Paste JSON Data (New)
**Best for:** Users who want to use external LLMs like ChatGPT, Claude, Gemini, etc.

### Steps:
1. Click on the **"Paste JSON Data"** tab
2. Copy the LLM prompt template provided
3. Go to your preferred LLM (ChatGPT, Claude, Gemini, etc.)
4. Paste the prompt and attach your resume PDF
5. Copy the JSON output from the LLM
6. Paste it in the text area in the application
7. Click "Load JSON Data & Continue to Editor"
8. Review and edit the data
9. Generate PDF

### Why Use This Workflow?
- **Use your preferred LLM:** ChatGPT Plus, Claude Pro, Gemini Advanced, etc.
- **No local setup:** No need to run Ollama or other local models
- **Flexibility:** Use the most powerful models available
- **Data control:** You can manually edit the JSON before pasting

### LLM Prompt Template
The application provides a ready-to-copy prompt that includes:
- Complete JSON structure specification
- Field descriptions and examples
- Instructions for the LLM
- Formatting requirements

### Required JSON Format
```json
{
  "personal_information": {
    "full_name": "Your Name",
    "current_position": "Your Position",
    "years_of_experience": "X+ years",
    "specialization": "Your Specialty"
  },
  "overview": "Professional summary...",
  "education": ["Degree, University, Year"],
  "skills": ["Skill 1", "Skill 2"],
  "tools_and_certifications": ["Tool 1", "Cert 1"],
  "projects": [
    {
      "project_name": "Project Name",
      "role": "Your Role",
      "period": "Jan 2020 - Dec 2022",
      "achievements": ["Achievement 1", "Achievement 2"]
    }
  ],
  "languages": ["English (Native)", "Spanish (Fluent)"]
}
```

---

## Tips for External LLM Workflow

### Best LLMs to Use:
1. **ChatGPT-4** (OpenAI) - Excellent accuracy
2. **Claude 3.5 Sonnet** (Anthropic) - Great for detailed extraction
3. **Gemini 1.5 Pro** (Google) - Good at handling complex resumes
4. **Perplexity AI** - Alternative option

### Instructions for LLMs:
1. **Be specific:** Attach your resume PDF
2. **Copy the entire prompt:** Including the JSON structure and instructions
3. **Request JSON only:** Ask the LLM to return ONLY the JSON, no explanations
4. **Validate:** Check that the JSON is properly formatted before pasting

### Common Issues:
- **Invalid JSON:** Make sure the LLM didn't add extra text before/after the JSON
- **Missing quotes:** Ensure all strings use double quotes (")
- **Escape characters:** The LLM should properly escape special characters
- **Complete structure:** Verify all required fields are present

---

## Choosing the Right Workflow

| Factor | Upload Resume | Paste JSON Data |
|--------|--------------|-----------------|
| **Setup** | Requires Ollama locally | No local setup needed |
| **Speed** | 30s - 2min | Depends on external LLM |
| **Cost** | Free (local) | May require LLM subscription |
| **Control** | Automated | More manual control |
| **Flexibility** | Limited to available models | Use any LLM you prefer |
| **Privacy** | Data stays local | Data sent to external LLM |

---

## Landing Page Update
The landing page now clearly shows **both workflows** with:
- **Tab-based interface** for easy switching
- **Visual indicators** showing which workflow is active
- **Workflow descriptions** explaining each option
- **Copy button** for the LLM prompt template
- **Validation** ensuring JSON format is correct

---

## Support
If you encounter issues with either workflow:
1. Check the JSON format matches the template
2. Ensure all required fields are present
3. Validate JSON syntax (use jsonlint.com if needed)
4. Contact support with error details
