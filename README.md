# DV Resume Project Extractor

Extracts **only** the project names and durations from a Design Verification (DV) resume,
categorizes them into **IP Verification / SoC Verification / MISC**, tags **[TB Creation]**
work, merges continuation projects, and prints a clean, recruiter-friendly block like:

```
------------------IP Verification----------------------

[5m] DDR Verification [TB Creation]
[8m] PCIe Verification

--------------------SoC Verification--------------------

[1y3m] GPU Verification

-------------------MISC-------------------------------

[4m] GLS Verification
```

## How it works (matches the spec step-by-step)

1. **Upload** — React frontend accepts a `.pdf` or `.docx` resume.
2. **Extract text** — FastAPI backend reads the file with `pdfplumber` (PDF) or `python-docx` (DOCX).
3. **Send text to AI** — only the extracted *text* (never the raw file) is sent to **Groq**
   with a strict prompt that extracts project names, dates/durations, and responsibility text.
4. **Rule engine** (deterministic Python, no LLM involved) then:
   - formats durations into `[XyYm]` / `[Xm]`
   - detects `[TB Creation]` from keywords (UVM Environment, Testbench, VIP, Driver, Monitor,
     Scoreboard, Agent, Sequencer, Environment from Scratch, RAL, Reusable Verification Component)
   - categorizes into IP / SoC / MISC using the keyword lists from the spec
   - merges duplicate/continuation projects and sums their durations
   - builds the final formatted text block, exactly, with no bullets or extra commentary
5. **Display / Export** — the React UI shows the result and lets you download it as `.txt` or `.docx`.

```
Resume (PDF/DOCX)
     │
     ▼
FastAPI: text extraction (pdfplumber / python-docx)
     │
     ▼
Groq LLM: extracts raw project name + dates/duration + responsibilities
     │
     ▼
Rule engine: duration formatting, TB detection, categorization, merging
     │
     ▼
Final formatted output  →  displayed in React  →  export .txt / .docx
```

---

## Project structure

```
dv-resume-extractor/
├── backend/
│   ├── app/
│   │   ├── main.py          FastAPI app + routes
│   │   ├── parser.py        Step 2: PDF/DOCX → text
│   │   ├── ai_extractor.py  Step 3-4: Groq call
│   │   ├── rules.py         Step 5-9: rule engine
│   │   ├── export.py        txt/docx export
│   │   └── schemas.py       Pydantic models
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    ├── src/
    │   ├── App.jsx
    │   ├── api.js
    │   └── components/
    │       ├── UploadBox.jsx
    │       └── ResultDisplay.jsx
    ├── package.json
    └── .env.example
```

---

## Prerequisites

- **Python 3.10+**
- **Node.js 18+** and npm
- A free **Groq API key** → https://console.groq.com/keys

---

## 1. Backend setup

```bash
cd dv-resume-extractor/backend

# create & activate a virtual environment
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# install dependencies
pip install -r requirements.txt

# configure environment variables
cp .env.example .env
# then open .env and paste your real GROQ_API_KEY

# run the API server
uvicorn app.main:app --reload --port 8000
```

The backend is now running at **http://localhost:8000**.
Check it's alive: open http://localhost:8000/api/health → should return `{"status":"ok"}`.
Interactive API docs: http://localhost:8000/docs

---

## 2. Frontend setup

Open a **new terminal** (leave the backend running):

```bash
cd dv-resume-extractor/frontend

npm install

cp .env.example .env
# default VITE_API_URL=http://localhost:8000 is correct if you didn't change the backend port

npm run dev
```

The app is now running at **http://localhost:5173**. Open it in your browser.

---

## 3. Use it

1. Drag a DV resume (`.pdf` or `.docx`) onto the input port, or click to browse.
2. Click **Analyze Resume**.
3. The output channel shows the categorized, formatted project list.
4. Click **Export .txt** or **Export .docx** to download it.

---

## Notes / tuning

- **Model**: set `GROQ_MODEL` in `backend/.env` to any Groq-hosted chat model
  (defaults to `llama-3.3-70b-versatile`). Check https://console.groq.com/docs/models
  for the current list if a model is deprecated.
- **Categorization keywords** (IP / SoC / MISC) and **TB Creation keywords** live at the top
  of `backend/app/rules.py` — edit those lists to match your own resume vocabulary; no LLM
  prompt changes needed.
- **Duration math**: `Jan 2023 → Sep 2023` is counted inclusively as 9 months, matching the
  spec's example. Adjust `months_between()` in `rules.py` if you'd rather count exclusively.
- The rule engine is fully deterministic — the LLM only does extraction, so re-running the
  same resume always produces the same formatting.

## Troubleshooting

| Problem | Fix |
|---|---|
| `GROQ_API_KEY is not set` | Make sure `backend/.env` exists and has a real key (not the placeholder). Restart `uvicorn` after editing `.env`. |
| CORS error in browser console | Confirm `FRONTEND_ORIGIN` in `backend/.env` matches the URL you're opening the frontend from. |
| "No projects were found" | The resume text extraction may have failed (scanned/image-only PDF). Try a text-based PDF or a DOCX. |
| `pip install` fails on `python-docx` | Make sure you're using Python 3.10+ and a fresh virtual environment. |
