"""
Step 5: Categorize Projects
Step 6: Duration Formatting
Step 7: TB Creation Detection
Step 8: Merge Duplicate Projects
Step 9: Final Output

Everything here is deterministic Python -- no LLM calls -- so the output
format is always exactly consistent, no matter what the model returns.
"""
import re
from datetime import datetime
from collections import defaultdict
from typing import List, Optional

from .schemas import RawProject, FinalProject

# ---------------------------------------------------------------------------
# Category keyword lists (from the spec)
# ---------------------------------------------------------------------------

IP_KEYWORDS = [
    "uart", "spi", "i2c", "ddr", "usb", "pcie", "pci-e", "pci express",
    "ethernet", "memory controller", "sdram", "flash controller",
    "i3c", "mipi", "hdmi", "sata", "nand", "emmc", "axi", "ahb", "apb",
]

SOC_KEYWORDS = [
    "gpu subsystem", "gpu ", "cpu cluster", "camera soc", "automotive soc",
    "mobile soc", "security subsystem", "soc verification", " soc",
    "subsystem verification", "chip level", "top level verification",
    "full chip",
]

MISC_KEYWORDS = [
    "gls", "pagls", "sdf simulation", "sdf", "timing validation",
    "bring-up", "bringup", "bring up", "post layout verification",
    "post-layout", "rtl regression", "gls regression",
]

TB_CREATION_KEYWORDS = [
    "uvm environment", "testbench", "test bench", "vip", "driver",
    "monitor", "scoreboard", "agent", "sequencer",
    "environment from scratch", "ral", "reusable verification component",
]

CATEGORY_ORDER = ["IP Verification", "SoC Verification", "MISC"]

HEADERS = {
    "IP Verification": "------------------IP Verification----------------------",
    "SoC Verification": "--------------------SoC Verification--------------------",
    "MISC": "-------------------MISC-------------------------------",
}


# ---------------------------------------------------------------------------
# Step 6: Duration parsing / formatting
# ---------------------------------------------------------------------------

def months_between(start_ym: str, end_ym: str) -> int:
    """start_ym / end_ym are 'YYYY-MM'. Inclusive month counting
    (Jan 2023 - Sep 2023 => 9 months, matching the spec's example)."""
    start = datetime.strptime(start_ym, "%Y-%m")
    end = datetime.strptime(end_ym, "%Y-%m")
    months = (end.year - start.year) * 12 + (end.month - start.month) + 1
    return max(months, 1)


def parse_duration_text(text: str) -> Optional[int]:
    """Parses free-form duration text like '2 years 3 months' or '7 months'
    into a total month count."""
    if not text:
        return None
    text = text.lower()
    years = 0
    months = 0
    y_match = re.search(r"(\d+)\s*(?:years?|yrs?|y\b)", text)
    m_match = re.search(r"(\d+)\s*(?:months?|mos?|m\b)", text)
    if y_match:
        years = int(y_match.group(1))
    if m_match:
        months = int(m_match.group(1))
    if not y_match and not m_match:
        return None
    return years * 12 + months


def resolve_months(project: RawProject) -> int:
    if project.start_date and project.end_date:
        try:
            return months_between(project.start_date, project.end_date)
        except ValueError:
            pass
    parsed = parse_duration_text(project.duration_text or "")
    if parsed is not None:
        return parsed
    return 0


def format_duration(total_months: int) -> str:
    total_months = max(total_months, 0)
    years, months = divmod(total_months, 12)
    if years and months:
        return f"[{years}y{months}m]"
    if years and not months:
        return f"[{years}y]"
    return f"[{months}m]"


# ---------------------------------------------------------------------------
# Step 7: TB Creation Detection
# ---------------------------------------------------------------------------

def detect_tb_creation(text: str) -> bool:
    lower = (text or "").lower()
    return any(kw in lower for kw in TB_CREATION_KEYWORDS)


# ---------------------------------------------------------------------------
# Step 5: Categorization
# ---------------------------------------------------------------------------

def categorize(name: str, responsibilities_text: str, category_hint: Optional[str]) -> str:
    haystack = f"{name} {responsibilities_text}".lower()

    if any(kw in haystack for kw in MISC_KEYWORDS):
        return "MISC"
    if any(kw in haystack for kw in IP_KEYWORDS):
        return "IP Verification"
    if any(kw in haystack for kw in SOC_KEYWORDS):
        return "SoC Verification"

    # Fall back to the LLM's guess if keyword matching was inconclusive
    hint = (category_hint or "").strip().lower()
    if hint == "ip":
        return "IP Verification"
    if hint == "soc":
        return "SoC Verification"
    if hint == "misc":
        return "MISC"

    # Default: treat unknown subsystem-style projects as SoC Verification
    return "SoC Verification"


# ---------------------------------------------------------------------------
# Step 8: Merge duplicate / continuation projects
# ---------------------------------------------------------------------------

def normalize_name(name: str) -> str:
    n = name.lower().strip()
    n = re.sub(r"\bverification\b", "", n)
    n = re.sub(r"\bsubsystem\b", "", n)
    n = re.sub(r"[^a-z0-9]+", " ", n)
    return n.strip()


def merge_projects(raw_projects: List[RawProject]) -> List[FinalProject]:
    groups = defaultdict(list)
    for p in raw_projects:
        if not p.name or not p.name.strip():
            continue
        groups[normalize_name(p.name)].append(p)

    final_projects = []
    for key, items in groups.items():
        display_name = items[0].name.strip()
        # Prefer a name that literally contains "Verification" for consistency
        for it in items:
            if "verification" in it.name.lower():
                display_name = it.name.strip()
                break
        if not display_name.lower().endswith("verification"):
            display_name = f"{display_name} Verification"

        total_months = sum(resolve_months(it) for it in items)
        combined_resp = " ".join(it.responsibilities_text or "" for it in items)
        tb_flag = any(detect_tb_creation(it.responsibilities_text) for it in items)
        hints = [it.category_hint for it in items if it.category_hint]
        category = categorize(display_name, combined_resp, hints[0] if hints else None)

        duration_label = format_duration(total_months)
        line = f"{duration_label} {display_name}"
        if tb_flag:
            line += " [TB Creation]"

        final_projects.append(
            FinalProject(
                name=display_name,
                months=total_months,
                duration_label=duration_label,
                tb_creation=tb_flag,
                category=category,
                line=line,
            )
        )

    return final_projects


# ---------------------------------------------------------------------------
# Step 9: Final Output
# ---------------------------------------------------------------------------

def build_final_output(final_projects: List[FinalProject]) -> str:
    by_category = defaultdict(list)
    for p in final_projects:
        by_category[p.category].append(p)

    for cat in by_category:
        by_category[cat].sort(key=lambda p: p.months, reverse=True)

    blocks = []
    for cat in CATEGORY_ORDER:
        projects = by_category.get(cat, [])
        if not projects:
            continue
        lines = [HEADERS[cat], ""]
        lines.extend(p.line for p in projects)
        blocks.append("\n".join(lines))

    return "\n\n".join(blocks)


def run_rule_engine(raw_projects: List[RawProject]):
    final_projects = merge_projects(raw_projects)
    output_text = build_final_output(final_projects)
    return output_text, final_projects
