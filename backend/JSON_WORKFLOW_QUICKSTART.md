# Quick Reference: JSON Workflow

## 🚀 Quick Start (60 seconds)

### Step 1: Copy the Prompt (5 seconds)
1. Open the application
2. Click **"Paste JSON Data"** tab
3. Click **"Copy Prompt"** button ✅

### Step 2: Get JSON from LLM (30 seconds)
1. Go to ChatGPT/Claude/Gemini
2. Paste the prompt
3. Attach your resume PDF
4. Wait for JSON output
5. Copy the JSON

### Step 3: Load & Edit (25 seconds)
1. Return to the application
2. Paste JSON in the text area
3. Click **"Load JSON Data"**
4. Review and edit
5. Click **"Download Resume PDF"**

---

## 📋 The Exact Prompt to Copy

```
Please extract the following information from my resume and return it in this exact JSON format:

{
  "personal_information": {
    "full_name": "[Extract full name]",
    "current_position": "[Extract current job title/position]",
    "years_of_experience": "[Extract years of experience, e.g., '5+ years']",
    "specialization": "[Extract main area of expertise]"
  },
  "overview": "[Extract professional summary/overview in 2-3 sentences]",
  "education": [
    "[Degree, University/Institution, Year - e.g., 'Bachelor of Science in Computer Science, MIT, 2018']",
    "[Add more education entries as needed]"
  ],
  "skills": [
    "[Skill 1]",
    "[Skill 2]",
    "[Add all technical skills as separate array items]"
  ],
  "tools_and_certifications": [
    "[Tool or certification 1]",
    "[Tool or certification 2]",
    "[Add all tools, technologies, and certifications]"
  ],
  "projects": [
    {
      "project_name": "[Project or Company name]",
      "role": "[Your role/position]",
      "period": "[Time period, e.g., 'Jan 2020 - Dec 2022']",
      "achievements": [
        "[Achievement or responsibility 1]",
        "[Achievement or responsibility 2]",
        "[Add all key achievements as separate items]"
      ]
    }
  ],
  "languages": [
    "[Language 1 (Proficiency level)]",
    "[Language 2 (Proficiency level)]"
  ]
}

IMPORTANT:
- Return ONLY the JSON object, no additional text
- Use proper JSON formatting with double quotes
- Ensure all strings are properly escaped
- Include all relevant information from the resume
- For projects, include professional experience as well
```

---

## 🎯 Recommended LLMs

### Best for Accuracy
1. **Claude 3.5 Sonnet** - Most detailed extraction
2. **ChatGPT-4** - Excellent balance
3. **Gemini 1.5 Pro** - Great for complex resumes

### Best for Speed
1. **ChatGPT-4o** - Very fast
2. **Claude 3.5 Haiku** - Quick and accurate
3. **Gemini 1.5 Flash** - Rapid processing

### Free Options
1. **ChatGPT-3.5** - Good for simple resumes
2. **Gemini 1.5 Flash** (free tier) - Decent quality
3. **Perplexity** - Alternative option

---

## ⚠️ Common Mistakes & Fixes

### ❌ "Invalid JSON Data"
**Problem:** LLM added extra text
**Fix:** Remove any text before `{` and after `}`

### ❌ "Missing personal_information field"
**Problem:** LLM didn't follow format
**Fix:** Ask LLM: "Please provide ONLY the JSON, exactly as specified"

### ❌ "Parse error at line X"
**Problem:** Invalid JSON syntax
**Fix:** Copy and paste into [jsonlint.com](https://jsonlint.com) to find the error

### ❌ Empty arrays []
**Problem:** LLM couldn't extract that section
**Fix:** Add the information manually in the editor

---

## 💡 Pro Tips

### Get Better Results
1. **Use clear instructions:** "Return ONLY the JSON, no explanations"
2. **Specify completeness:** "Extract ALL skills, not just highlights"
3. **Request formatting:** "Use exact period format: 'Month YYYY - Month YYYY'"

### Save Time
1. **Save the prompt:** Bookmark or save in notes for future use
2. **Use keyboard shortcuts:** Ctrl+A, Ctrl+C to copy JSON from LLM
3. **Test once:** Try with a sample resume first

### Ensure Quality
1. **Preview before pasting:** Check JSON looks complete
2. **Validate syntax:** Use jsonlint.com if unsure
3. **Keep a copy:** Save the JSON in case you need to start over

---

## 🔄 When to Use Each Workflow

### Use "Upload Resume" When:
- ✅ You have Ollama installed locally
- ✅ Privacy is critical (data stays local)
- ✅ You want fully automated extraction
- ✅ You don't have external LLM access

### Use "Paste JSON Data" When:
- ✅ You don't want to install Ollama
- ✅ You have ChatGPT Plus/Claude Pro
- ✅ You want more control over extraction
- ✅ You want to use the best available models
- ✅ Your resume is in a non-standard format

---

## 🆘 Troubleshooting

### The JSON looks wrong
1. Check if LLM understood the structure
2. Ask LLM to regenerate with emphasis on format
3. Manually edit the JSON before pasting

### Application says "Invalid JSON"
1. Copy JSON to jsonlint.com
2. Fix any syntax errors shown
3. Re-paste corrected JSON

### Missing information in generated PDF
1. Check the JSON includes all data
2. Manually add missing info in the editor
3. Regenerate PDF

### LLM refuses to extract
1. Try a different LLM
2. Simplify your resume format
3. Extract sections separately and combine

---

## 📊 Sample JSON Output

```json
{
  "personal_information": {
    "full_name": "John Doe",
    "current_position": "Senior Software Engineer",
    "years_of_experience": "8+ years",
    "specialization": "Full-Stack Web Development"
  },
  "overview": "Experienced software engineer with 8+ years building scalable web applications. Expertise in React, Node.js, and cloud infrastructure.",
  "education": [
    "Bachelor of Science in Computer Science, MIT, 2015"
  ],
  "skills": [
    "JavaScript", "TypeScript", "React", "Node.js", "Python",
    "AWS", "Docker", "Kubernetes", "PostgreSQL", "MongoDB"
  ],
  "tools_and_certifications": [
    "AWS Certified Solutions Architect",
    "Git/GitHub", "Jenkins", "Terraform"
  ],
  "projects": [
    {
      "project_name": "TechCorp Inc.",
      "role": "Senior Software Engineer",
      "period": "Jan 2020 - Present",
      "achievements": [
        "Led team of 5 developers in building microservices architecture",
        "Reduced application latency by 40% through optimization",
        "Implemented CI/CD pipeline reducing deployment time by 60%"
      ]
    }
  ],
  "languages": [
    "English (Native)",
    "Spanish (Professional Working Proficiency)"
  ]
}
```

---

## 🎓 Learning Resources

### JSON Basics
- [JSON.org](https://www.json.org/) - Official JSON documentation
- [JSONLint](https://jsonlint.com/) - Validate JSON syntax

### Using LLMs
- ChatGPT: [chat.openai.com](https://chat.openai.com)
- Claude: [claude.ai](https://claude.ai)
- Gemini: [gemini.google.com](https://gemini.google.com)

---

## 📞 Need Help?

If you're stuck:
1. Check the error message carefully
2. Review the WORKFLOWS.md document
3. Validate your JSON at jsonlint.com
4. Try the Upload Resume workflow as alternative
5. Contact support with specific error details

---

**Last Updated:** January 2026
**Version:** 2.0 (Dual Workflow)
