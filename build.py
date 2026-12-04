# /// script
# requires-python = ">=3.10"
# dependencies = ["openpyxl"]
# ///
"""Convert the search tools spreadsheet into tools.json next to this script.

Usage: uv run build.py [SearchToolsOverview.xlsx]
"""

import datetime
import json
import re
import sys
from pathlib import Path

import openpyxl

SOURCE = Path("/mnt/c/Users/Sam/Downloads/SearchToolsOverview.xlsx")
COLUMNS = {  # sheet header -> tools.json field
    "Title": "title",
    "clean_title": "cleanTitle",
    "ID": "id",
    "Description": "description",
    "Adress": "url",
    "Cost": "cost",
    "Phase": "phase",
    "Company / Owner": "owner",
    "Status": "status",
    "Type": "type",
    "Data Sources / Coverage": "sources",
    "Notes": "notes",
    "in A-Z?": "inAZ",
    "Included in discipline guides for:": "guides",
    "Candidate to include in...": "candidates",
    "Recommended?": "recommended",
}
LISTS = ("guides", "candidates")
REQUIRED = ("title", "url", "description", "phase", "type", "cost", "status")
URL = re.compile(r"^https?://\S+$")


def text(value):
    return str(value).strip() or None if value is not None else None

def find_icon(clean_title: str, icons_dir: Path) -> str | None:
    slug = re.sub(r"[^a-z0-9]+", "-", clean_title.lower()).strip("-")
    for ext in ("svg", "png"):
        if (icons_dir / f"{slug}.{ext}").is_file():
            return f"icons/{slug}.{ext}"
    return None


def convert(src):
    sheet = openpyxl.load_workbook(src, data_only=True).active
    rows = sheet.iter_rows(values_only=True)
    header = [text(h) for h in next(rows)]
    if unknown := [h for h in header if h and h not in COLUMNS]:
        raise SystemExit(f"{src}: unknown columns {unknown}; update COLUMNS in build.py")
    if missing := [h for h in COLUMNS if h not in header]:
        raise SystemExit(f"{src}: missing columns {missing}")

    tools, problems = [], []
    for n, row in enumerate(rows, start=2):
        if not any(v not in (None, "") for v in row):
            continue
        raw = {COLUMNS[h]: v for h, v in zip(header, row) if h}
        tool = {k: text(v) for k, v in raw.items() if k not in LISTS and k not in ("inAZ", "recommended")}
        tool["inAZ"] = bool(raw["inAZ"])
        tool["recommended"] = bool(raw.get("recommended"))
        if tool["title"] and not tool["cleanTitle"]:
            tool["cleanTitle"] = re.sub(r"[()\s,.]", "", tool["title"]).upper()
        if tool["cleanTitle"] and not tool["id"]:
            tool["id"] = tool["cleanTitle"][:3] + tool["cleanTitle"][-3:]
        for k in LISTS:
            tool[k] = [part.strip() for part in (raw[k] or "").split(";") if part.strip()]
        for k in REQUIRED:
            if not tool[k]:
                problems.append(f"row {n}: {k} is empty")
        if tool["url"] and not URL.match(tool["url"]):
            problems.append(f"row {n}: url is not http(s): {tool['url']!r}")
        if tool["cleanTitle"] and (icon := find_icon(tool["cleanTitle"], Path(__file__).with_name("icons"))):
            tool["icon"] = icon
        tools.append(tool)
    if problems:
        raise SystemExit(f"{src}: fix the sheet first\n  " + "\n  ".join(problems))
    return tools


def main():
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else SOURCE
    tools = convert(src)
    modified = datetime.date.fromtimestamp(src.stat().st_mtime)
    out = Path(__file__).with_name("tools.json")
    out.write_text(
        json.dumps({"updated": modified.isoformat(), "tools": tools}, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"{out.name}: {len(tools)} tools from {src.name} (modified {modified.isoformat()})")


if __name__ == "__main__":
    main()
