# WeasyPrint Installation Guide

## 🖨️ PDF Generation Setup

The application can generate either **PDF** or **HTML** files. For PDF generation, WeasyPrint needs to be installed.

### Current Status
- ❌ WeasyPrint not installed
- ✅ HTML fallback available (you can convert HTML to PDF using your browser)

## 🔧 How to Install WeasyPrint

### Option 1: Install System Dependencies + WeasyPrint (Recommended)

#### On macOS:
```bash
# Install system dependencies
brew install pango cairo gdk-pixbuf libffi

# Install WeasyPrint
pip install weasyprint

# Verify installation
python3 -c "import weasyprint; print('✅ WeasyPrint installed successfully')"
```

#### On Ubuntu/Debian:
```bash
# Install system dependencies
sudo apt-get update
sudo apt-get install python3-cffi python3-brotli libpango-1.0-0 libpangoft2-1.0-0 libgdk-pixbuf2.0-0

# Install WeasyPrint
pip install weasyprint

# Verify installation
python3 -c "import weasyprint; print('✅ WeasyPrint installed successfully')"
```

#### On Windows:
1. Download and install GTK3 runtime:
   https://github.com/tschoonj/GTK-for-Windows-Runtime-Environment-Installer/releases

2. Install WeasyPrint:
```bash
pip install weasyprint
```

### Option 2: Use HTML Fallback (No Installation Needed)

If you don't install WeasyPrint, the application will generate HTML instead of PDF.

**To convert HTML to PDF:**
1. Download the HTML file
2. Open it in your browser (Chrome, Firefox, Safari)
3. Press `Cmd+P` (Mac) or `Ctrl+P` (Windows)
4. Select "Save as PDF" as the destination
5. Click Save

The output quality is identical!

## 🧪 Test Your Installation

After installing, test the PDF generation:

```bash
cd backend
python3 -c "
from weasyprint import HTML
html = '<h1>Test</h1><p>PDF generation works!</p>'
pdf = HTML(string=html).write_pdf()
with open('test.pdf', 'wb') as f:
    f.write(pdf)
print('✅ PDF created: test.pdf')
"
```

If you see "✅ PDF created: test.pdf", WeasyPrint is working!

## 🔄 Restart Server After Installation

After installing WeasyPrint, restart the server:

```bash
# Stop the server (Ctrl+C)
# Then start again
./start.sh
```

## ⚠️ Troubleshooting

### Error: "cannot find library"
**Solution:** System dependencies not installed. Follow the installation steps for your OS above.

### Error: "DLL load failed" (Windows)
**Solution:** Reinstall GTK3 runtime from the link above.

### Error: "Permission denied"
**Solution:** Run with `sudo` on Linux/Mac, or run terminal as Administrator on Windows.

### Still not working?
**Fallback:** Use the HTML output method described in Option 2. The quality is the same!

## 📊 Comparison

| Method | Setup Time | Quality | Convenience |
|--------|------------|---------|-------------|
| WeasyPrint (PDF) | 5 minutes | Excellent | High - One click |
| HTML + Browser | 0 minutes | Excellent | Medium - Two steps |

Both methods produce identical output using the same template!

## ✅ Current Recommendation

For now, use the **HTML fallback** method:
1. Generate HTML from the web app
2. Open in browser
3. Print to PDF

This requires **no installation** and produces the same quality output!

---

*Optional: Install WeasyPrint later if you want direct PDF generation*
