# Search tools overview

A static web viewer for browsing, searching, filtering, sorting, grouping, and exporting the University of Twente research search tools register.

Live site: [list.samuelmok.cc](https://list.samuelmok.cc/)

## What is in this repository

- `index.html` — Single-file static HTML, CSS, and JavaScript viewer with no frameworks or external requests. Loads `tools.json` at runtime, groups entries by research phase by default, folds and unfolds single groups, supports full-text search, multi-facet cross-filtering, interactive reference marks, expandable 15-column detail records, and full-table CSV export.
- `tools.json` — Generated data snapshot loaded by `index.html`.
- `build.py` — Standalone Python script (`uv run build.py`) that validates `SearchToolsOverview.xlsx` and generates `tools.json`.
- `add_tool.py` — Standalone Python script (`uv run add_tool.py ...`) that validates controlled vocabularies, checks for duplicates, appends a formatted row with Excel `Table2` formulas to `SearchToolsOverview.xlsx`, expands `Table2`, and rebuilds `tools.json`.
- `skills/search-tools-add/SKILL.md` — Agent skill with instructions for researching a tool URL, mapping all 15 spreadsheet columns, appending it to Excel, rebuilding `tools.json`, and deploying to production.
- `PRODUCT.md` and `DESIGN.md` — Product specification and design system documentation.

## Running locally

Because `index.html` fetches `tools.json` over HTTP, serve the directory with any static web server instead of opening `index.html` via `file://`:

```bash
uv run --no-project python -m http.server 8765 --bind 127.0.0.1
```

Then open `http://127.0.0.1:8765/`.

## Updating data from Excel

Regenerate `tools.json` from the spreadsheet:

```bash
uv run build.py /path/to/SearchToolsOverview.xlsx
```

If you omit the path, `build.py` reads `/mnt/c/Users/Sam/Downloads/SearchToolsOverview.xlsx`.

## Adding a new tool

Use `add_tool.py` to append a validated row directly to `SearchToolsOverview.xlsx` and rebuild `tools.json`:

```bash
uv run add_tool.py \
  --title "PaperTrace" \
  --url "https://papertrace.co/" \
  --description "AI research and literature review workspace searching 300M+ papers and abstracts with passage-level checked citations." \
  --cost "Free basic usage" \
  --phase "Discovery" \
  --type "AI Deep Research" \
  --owner "PaperTrace" \
  --status "Active" \
  --sources "300M+ papers & abstracts, preprints, clinical trial registries, user PDFs" \
  --notes "Free ($0), Pro ($20/mo), Max ($100/mo)."
```

Run `uv run add_tool.py --help` to see all options and allowed values for `Cost`, `Phase`, `Type`, `Status`, `guides`, and `candidates`.

To install the agent update skill in an agent harness that supports `SKILL.md` skills, copy `skills/search-tools-add/` into your skills directory (for example `~/.omp/agent/skills/search-tools-add/`).

## Deploying

Serve `index.html` and `tools.json` from any static file server (such as Caddy `file_server`). Only those two files are required in the webroot.

## License

Apache License 2.0. See [LICENSE](LICENSE).
