"""
Step 3: Send text to AI
Step 4: Extract Projects

We send ONLY the extracted resume text (never the raw PDF/DOCX bytes) to Groq,
along with a strict prompt that tells the model to pull out project names,
dates/durations, responsibility text (used later for TB-creation detection),
and a rough category guess. All formatting / merging / final categorization
is enforced afterwards by the deterministic rule engine in rules.py -- we
don't trust the LLM to get formatting exactly right, only extraction.
"""
import os
import json
from groq import Groq
from .schemas import ExtractionResult, RawProject

GROQ_MODEL = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")

SYSTEM_PROMPT = """You are a strict information-extraction engine for Design Verification (DV) resumes.

Analyze the uploaded Design Verification (DV) resume text and extract ONLY the project names and durations.
Ignore skills, education, certifications, awards, tools lists, and any other non-project content.

For every distinct project you find, extract:
- name: a clean, short project/subsystem name (e.g. "GPU Subsystem Verification", "DDR Verification"). Do not include the word "Project".
- start_date and end_date in "YYYY-MM" format if explicit dates are given (e.g. "Jan 2023" -> "2023-01"). If no explicit dates are given but a duration is stated in words (e.g. "7 months", "2 years 3 months"), leave start_date/end_date null and put that text in duration_text instead.
- responsibilities_text: concatenate the responsibility/bullet lines under that project into one string (used later to detect testbench-creation work). Include terms verbatim if present, such as UVM Environment, Testbench, VIP, Driver, Monitor, Scoreboard, Agent, Sequencer, Environment from Scratch, RAL, Reusable Verification Component.
- category_hint: your best guess of "IP" (individual IP block verification like UART, SPI, I2C, DDR, USB, PCIe, Ethernet, Memory Controller), "SoC" (subsystem/SoC-level verification like GPU Subsystem, CPU Cluster, Camera SoC, Automotive SoC, Mobile SoC, Security Subsystem), or "MISC" (GLS, PAGLS, SDF Simulation, Timing Validation, Bring-up, Post Layout Verification, RTL Regression, GLS Regression). If unsure, guess your best fit.

Rules:
- Only real projects/subsystems count. Do not extract skills, tools, education, or certifications as projects.
- If the same project/subsystem appears multiple times with different date ranges (a continuation), still return them as SEPARATE entries with the same "name" -- a later merge step will combine them. Do not merge them yourself.
- Return STRICT JSON only, no markdown, no commentary, matching this schema exactly:

{"raw_projects": [
  {"name": "string", "start_date": "YYYY-MM or null", "end_date": "YYYY-MM or null", "duration_text": "string or null", "responsibilities_text": "string", "category_hint": "IP | SoC | MISC"}
]}
"""


def extract_projects_with_groq(resume_text: str) -> ExtractionResult:
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GROQ_API_KEY is not set. Add it to backend/.env (see .env.example)."
        )

    client = Groq(api_key=api_key)

    response = client.chat.completions.create(
        model=GROQ_MODEL,
        temperature=0,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"RESUME TEXT:\n\n{resume_text}\n\nReturn the JSON now.",
            },
        ],
    )

    content = response.choices[0].message.content
    try:
        data = json.loads(content)
    except json.JSONDecodeError as e:
        raise RuntimeError(f"Groq returned non-JSON output: {e}\nRaw content: {content}")

    raw_projects = [RawProject(**p) for p in data.get("raw_projects", [])]
    return ExtractionResult(raw_projects=raw_projects)
