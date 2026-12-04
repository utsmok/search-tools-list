# /// script
# requires-python = ">=3.10"
# dependencies = ["openpyxl"]
# ///
"""Append a validated search tool row to SearchToolsOverview.xlsx and rebuild tools.json.

Usage:
  uv run add_tool.py --title "PaperTrace" --url "https://papertrace.co/" ...
"""

import argparse
from copy import copy
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlparse

import openpyxl

from build import SOURCE, convert, main as run_build

COSTS = ("Free", "Paid", "Free basic usage", "Trial")
PHASES = ("Search", "Data", "Review", "Discovery", "Publishing", "Reference", "Analysis", "Access", "Misc")
STATUSES = (
    "Active",
    "Discontinued",
    "Deprecated / Redirected",
    "Caution",
    "Unmaintained",
    "Unreachable / Check",
)
TYPES = (
    "Classic Database",
    "Data & Metadata",
    "Repository",
    "Systematic Review",
    "AI Reading & Synthesis",
    "AI Search",
    "Reference Work",
    "Bibliometrics",
    "Browser Extension",
    "AI Deep Research",
    "Preprint Server",
    "Directory / Meta-tool",
    "Journal & Policy Finder",
    "Reference Manager",
    "Citation Mapping",
    "Clinical & Guidelines",
    "Research Integrity",
    "Funding & Grants",
    "Open Educational Resources",
    "API / MCP",
)
GUIDES = (
    "advanced technology",
    "applied mathematics",
    "applied physics",
    "biomedical technology",
    "business & it",
    "business administration",
    "chemical engineering",
    "civil engineering",
    "communication science",
    "computer science",
    "creative technology",
    "educational science",
    "electrical engineering",
    "european studies",
    "geo information sciences",
    "health sciences",
    "industrial design",
    "industrial engineering and management",
    "mechanical engineering",
    "nanotechnology",
    "philosophy",
    "professional learning",
    "psychology",
    "public administration",
    "technical medicine",
)
CANDIDATES = ("databases-a-z",) + GUIDES

CLEAN_FORMULA = '=UPPER(_xlfn.REGEXREPLACE(Table2[[#This Row],[Title]],"(\\(|\\)|\\s|,|\\.)",""))'
ID_FORMULA = "=_xlfn.CONCAT(LEFT(Table2[[#This Row],[clean_title]],3),RIGHT(Table2[[#This Row],[clean_title]],3))"


def clean_title(title: str) -> str:
    return re.sub(r"[()\s,.]", "", title).upper()


def norm_url(url: str) -> str:
    p = urlparse(url.strip())
    host = p.netloc.lower().removeprefix("www.")
    path = p.path.rstrip("/")
    return f"{host}{path}"


def parse_semicolon_list(raw: str, allowed: tuple[str, ...], field: str) -> str:
    if not raw.strip():
        return ""
    items = [part.strip() for part in raw.split(";") if part.strip()]
    bad = [x for x in items if x not in allowed]
    if bad:
        raise SystemExit(f"Invalid {field} value(s): {bad}\nAllowed: {', '.join(allowed)}")
    return "; ".join(items)


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Add a validated tool row to SearchToolsOverview.xlsx.")
    p.add_argument("--source", type=Path, default=SOURCE, help="Path to SearchToolsOverview.xlsx")
    p.add_argument("--title", required=True)
    p.add_argument("--url", required=True)
    p.add_argument("--description", required=True)
    p.add_argument("--cost", required=True, choices=COSTS)
    p.add_argument("--phase", required=True, choices=PHASES)
    p.add_argument("--owner", required=True, help="Company / Owner")
    p.add_argument("--status", default="Active", choices=STATUSES)
    p.add_argument("--type", required=True, choices=TYPES)
    p.add_argument("--sources", required=True, help="Data Sources / Coverage")
    p.add_argument("--notes", default="")
    p.add_argument("--in-az", action="store_true", help="Mark as included in UT A-Z list")
    p.add_argument("--guides", default="", help="Semicolon-separated discipline guides")
    p.add_argument("--candidates", default="", help="Semicolon-separated candidate guides")
    p.add_argument("--recommended", action="store_true", help="Mark as recommended by Samuel Mok")
    p.add_argument("--force", action="store_true", help="Allow duplicate title or URL")
    p.add_argument("--no-build", action="store_true", help="Skip regenerating tools.json")
    return p.parse_args()


def main() -> None:
    args = parse_args()
    if not re.match(r"^https?://\S+$", args.url.strip()):
        raise SystemExit(f"URL must start with http:// or https://: {args.url!r}")
    guides = parse_semicolon_list(args.guides, GUIDES, "guides")
    candidates = parse_semicolon_list(args.candidates, CANDIDATES, "candidates")

    ct = clean_title(args.title.strip())
    tid = ct[:3] + ct[-3:]
    target_url = norm_url(args.url)

    existing = convert(args.source)
    if not args.force:
        for t in existing:
            if t["cleanTitle"] == ct or norm_url(t["url"]) == target_url:
                raise SystemExit(f"Duplicate tool already exists: {t['title']} ({t['url']}). Pass --force to add anyway.")

    wb = openpyxl.load_workbook(args.source)
    ws = wb["Search Tools"]
    headers = [str(ws.cell(1, c).value).strip() if ws.cell(1, c).value is not None else "" for c in range(1, ws.max_column + 1)]
    col = {h: i + 1 for i, h in enumerate(headers) if h}

    # Find last populated row inside Table2 (or sheet)
    last_row = ws.max_row
    while last_row > 1 and not any(ws.cell(last_row, c).value not in (None, "") for c in range(1, ws.max_column + 1)):
        last_row -= 1
    new_row = last_row + 1

    values = {
        "Title": args.title.strip(),
        "clean_title": CLEAN_FORMULA,
        "ID": ID_FORMULA,
        "Description": args.description.strip(),
        "Adress": args.url.strip(),
        "Cost": args.cost,
        "Phase": args.phase,
        "Company / Owner": args.owner.strip(),
        "Status": args.status,
        "Type": args.type,
        "Data Sources / Coverage": args.sources.strip(),
        "Notes": args.notes.strip() or None,
        "in A-Z?": True if args.in_az else None,
        "Included in discipline guides for:": guides,
        "Candidate to include in...": candidates,
        "Recommended?": True if args.recommended else None,
    }

    for header_name, val in values.items():
        c = col[header_name]
        dst = ws.cell(new_row, c, val)
        src = ws.cell(last_row, c)
        if src.has_style:
            dst.font = copy(src.font)
            dst.fill = copy(src.fill)
            dst.border = copy(src.border)
            dst.alignment = copy(src.alignment)
            dst.number_format = src.number_format

    if "Table2" in ws.tables:
        tbl = ws.tables["Table2"]
        start_cell, end_cell = tbl.ref.split(":")
        end_col = re.match(r"[A-Z]+", end_cell).group(0)
        tbl.ref = f"{start_cell}:{end_col}{new_row}"

    wb.save(args.source)
    print(json.dumps({"row": new_row, "title": values["Title"], "cleanTitle": ct, "id": tid, "url": values["Adress"]}))

    if not args.no_build:
        sys.argv = ["build.py", str(args.source)]
        run_build()


if __name__ == "__main__":
    main()
