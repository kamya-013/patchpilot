# PatchPilot

**PatchPilot** is a beginner-friendly, AI-powered web application built with Python and Streamlit that turns a screenshot and a short bug description into a structured, evidence-backed Markdown bug report.

## Features (MVP)

- Upload a screenshot (`PNG`, `JPG`, `JPEG`, or `WEBP`, up to `10 MB`) with automatic preview and validation.
- Enter a short description of the bug.
- Generate a structured 7-section bug report using Google Gemini (`gemini-3.5-flash-lite` by default):
  1. Title
  2. Problem Description
  3. Reproduction Steps
  4. Expected Behaviour
  5. Actual Behaviour
  6. Evidence
  7. Uncertainties
- Explicitly separates directly observed facts from missing information or unverified guesses.
- Review, edit in Markdown, preview live, and download the final report as a `.md` file.

## Project Structure

```text
PATCHPILOT/
├── app.py                  # Main Streamlit web UI (upload, inputs, review editor, download)
├── ai_client.py            # Gemini Vision API client & friendly error translation
├── prompts.py              # System instructions & anti-hallucination prompt rules
├── image_utils.py          # Screenshot validation, text validation, and in-memory resizing
├── report_formatter.py     # 7-section report schema, Markdown formatting, and filename builder
├── requirements.txt        # Minimal Python dependencies
├── .env.example            # Template for your private Gemini API key
├── .gitignore              # Keeps .env and .venv/ out of Git
├── tests/
│   └── test_patchpilot.py  # Unit tests (no live API calls required)
└── samples/                # Sample bug screenshots, descriptions, and generated reports
```

## Setup & Installation (Windows PowerShell)

1. **Create and activate a virtual environment**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. **Install dependencies**
   ```powershell
   python -m pip install -r requirements.txt
   ```

3. **Add your Gemini API key**
   - Copy `.env.example` to `.env`:
     ```powershell
     Copy-Item .env.example .env
     ```
   - Open `.env` and replace `your_gemini_api_key_here` with your real Gemini API key:
     ```env
     GEMINI_API_KEY=your_actual_key
     ```
   - Optional: to override the default model (`gemini-3.5-flash-lite`), you can also add `GEMINI_MODEL=...` in `.env`.
   - Never commit `.env` to Git (it is already listed in `.gitignore`).

## Running PatchPilot

Start the Streamlit web app from the project folder:

```powershell
.\.venv\Scripts\streamlit.exe run app.py
```

Then open the local URL shown in the terminal (usually `http://localhost:8501`):
1. Upload a bug screenshot.
2. Enter a short description of what went wrong.
3. Click **Generate Bug Report**.
4. Review and edit the report in **Edit Markdown** or inspect it in **Preview**.
5. Click **Download Report (.md)** to save your report.

## Running Unit Tests

Run the unit test suite (uses a mocked AI client, so no API quota is consumed):

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Sample Test Cases & Evaluation

The `samples/` folder contains example test screenshots, bug descriptions (`samples/test_cases.json`), and generated Markdown reports (`samples/reports/`) demonstrating how PatchPilot handles complete, UI-layout, server-error, and intentionally underspecified bug reports.

## Limitations & Future Scope

- **Current MVP limitations:** Analyzes single static screenshots only; screenshots cannot reveal hidden backend/database causes unless an explicit error message is shown; uploaded screenshots should not contain passwords, API keys, or personal data.
- **Planned future features (see `PRD.md`):** Short screen-recording analysis, video timestamps, GitHub Issues integration, and duplicate bug detection.
