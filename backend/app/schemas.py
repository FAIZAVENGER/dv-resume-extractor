from typing import List, Optional
from pydantic import BaseModel, Field


class RawProject(BaseModel):
    """A single project exactly as pulled out of the resume by the LLM,
    before any duration formatting / categorization / merging rules run."""
    name: str
    start_date: Optional[str] = None   # e.g. "2023-01" (YYYY-MM) if known
    end_date: Optional[str] = None     # e.g. "2023-09" (YYYY-MM) if known
    duration_text: Optional[str] = None  # raw text like "2 years 3 months" / "7 months" if no dates given
    responsibilities_text: str = ""    # concatenated bullet/responsibility text for this project
    category_hint: Optional[str] = None  # LLM's best guess: "IP" | "SoC" | "MISC"


class ExtractionResult(BaseModel):
    raw_projects: List[RawProject] = Field(default_factory=list)


class FinalProject(BaseModel):
    name: str
    months: int
    duration_label: str        # e.g. "[1y3m]" or "[7m]"
    tb_creation: bool
    category: str               # "IP Verification" | "SoC Verification" | "MISC"
    line: str                   # e.g. "[1y3m] GPU Verification [TB Creation]"


class ProcessResponse(BaseModel):
    formatted_output: str
    projects: List[FinalProject]
    raw_resume_text: str


class ExportRequest(BaseModel):
    formatted_output: str
    file_format: str  # "txt" or "docx"
