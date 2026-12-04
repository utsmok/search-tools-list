---
name: search-tools-add
description: "Add or update research search tools in SearchToolsOverview.xlsx from a URL, rebuild tools.json, verify the entry, and deploy to list.samuelmok.cc."
---

# Add a tool to the Search Tools Overview list

Use this skill whenever the user provides a URL, tool name, or list of tools to add to the research search tools register (`https://list.samuelmok.cc/`).

## Source of truth and paths

- Spreadsheet (source of truth): `/mnt/c/Users/Sam/Downloads/SearchToolsOverview.xlsx` (sheet `Search Tools`, Excel table `Table2`, 15 columns `A:O`)
- Project directory: `/home/sam/dev/search-tools-list`
- Scripts:
  - `add_tool.py` validates controlled values, checks for duplicates, appends a formatted row with `Table2` formulas (`clean_title` and `ID`), expands `Table2.ref`, and runs `build.py`.
  - `build.py` converts the sheet into `tools.json` (with a fallback calculation for `cleanTitle` and `id` if Excel has not recalculated formula caches yet).
- Production host: `192.168.2.122` (reached from WSL2 via Tailscale jump host `servtop-ts`), webroot `/usr/local/list/`.

## Step 1: Inspect the tool from primary pages

Fetch the provided URL first (prefer `read` on static pages; fall back to `browser` only if the site requires JavaScript rendering). Also inspect secondary pages when present:

- `/about` or `/company` for `Company / Owner`
- `/pricing` or `/plans` for `Cost`
- `/sources`, `/coverage`, `/docs`, or `/faq` for `Data Sources / Coverage`
- `/terms` or `/privacy` when owner or scope is unclear

Never guess pricing, coverage, or ownership. If a detail is not published on primary pages, keep the field factual and concise.

## Step 2: Check for duplicates before writing

Check `/home/sam/dev/search-tools-list/tools.json` for an existing entry by normalized title or domain. `add_tool.py` also rejects duplicate normalized URLs and duplicate `clean_title` values unless `--force` is passed. If the tool already exists (for example under an old brand name or URL), ask or update the existing row instead of adding a duplicate.

## Step 3: Map all 15 columns

Every column must follow the spreadsheet's exact controlled vocabularies and house style.

### Required controlled vocabularies

- **`Cost`** (one value):
  - `Free` — core product free with no paid tiers
  - `Free basic usage` — freemium (free tier with limits, plus paid plans)
  - `Paid` — paid subscription or institutional license required (even if a short trial exists)
  - `Trial` — time-limited trial evaluation only
- **`Phase`** (one value, primary research workflow stage):
  - `Search` — query-driven literature, database, repository, or preprint searching
  - `Discovery` — AI deep research, citation mapping, literature exploration, topic scoping
  - `Review` — systematic review, screening, extraction, AI reading and synthesis
  - `Data` — datasets, metadata registries, APIs, bibliometrics
  - `Reference` — reference managers, bibliography generators
  - `Publishing` — journal/policy finders, writing/drafting, open-access compliance
  - `Analysis` — text/data analysis, visualization
  - `Access` — full-text finders, OA browser extensions, link resolvers
  - `Misc` — tools spanning general utilities or research integrity checks
- **`Type`** (one value):
  - `Classic Database`, `Data & Metadata`, `Repository`, `Systematic Review`, `AI Reading & Synthesis`, `AI Search`, `Reference Work`, `Bibliometrics`, `Browser Extension`, `AI Deep Research`, `Preprint Server`, `Directory / Meta-tool`, `Journal & Policy Finder`, `Reference Manager`, `Citation Mapping`, `Clinical & Guidelines`, `Research Integrity`, `Funding & Grants`, `Open Educational Resources`, `API / MCP`
- **`Status`** (one value, default `Active`):
  - `Active`, `Caution`, `Unmaintained`, `Deprecated / Redirected`, `Discontinued`, `Unreachable / Check`

### Free-text field conventions

- **`Title`**: Official product name as written by the vendor (for example `PaperTrace`, `Semantic Scholar`). Add `(formerly X)` only when a well-known rename matters for searchability.
- **`Adress`** (`--url`): Canonical `https://` homepage URL with trailing slash when it is a bare origin (`https://papertrace.co/`).
- **`Description`**: 1 to 2 dense, factual sentences (roughly 15 to 30 words) stating what the tool does, key capabilities, and scale. No marketing superlatives or fluff.
- **`Company / Owner`**: Organization, university, publisher, or company name (for example `PaperTrace`, `Allen Institute for AI (Ai2)`).
- **`Data Sources / Coverage`**: Concise comma-separated list of indexed corpora, databases, scale, or input types (for example `300M+ papers & abstracts (open research index, biomedical archives, preprints, clinical trial registries, user PDFs)`).
- **`Notes`** (`--notes`, optional): Concise operational details useful to researchers or guide editors (pricing tiers, notable limits, integrations, recent rebrands, or verification dates). Leave empty if nothing extra adds value.

### Auto-computed and curation columns

- **`clean_title`** and **`ID`**: Written automatically by `add_tool.py` using the sheet's `Table2` Excel formulas (`=UPPER(_xlfn.REGEXREPLACE(...))` and `=_xlfn.CONCAT(LEFT(...,3),RIGHT(...,3))`). Never hardcode plain text over those formulas in Excel.
- **`in A-Z?`** (`--in-az`): Leave **unset** unless the user confirms the tool is live in the University of Twente A-Z database list.
- **`Included in discipline guides for:`** (`--guides`): Leave **empty** unless the user confirms the tool is published in specific UT discipline guides.
- **`Candidate to include in...`** (`--candidates`): Leave **empty** by default unless the user asks to flag candidate guides or disciplines. When used, pass semicolon-separated lowercase values from the 26 allowed keys (`databases-a-z` plus the 25 UT discipline guide slugs validated by `add_tool.py`).

## Step 4: Append to Excel and rebuild `tools.json`

Run `add_tool.py` from `/home/sam/dev/search-tools-list`:

```bash
cd /home/sam/dev/search-tools-list
uv run add_tool.py \
  --title "Tool Name" \
  --url "https://example.org/" \
  --description "Concise factual description." \
  --cost "Free basic usage" \
  --phase "Discovery" \
  --type "AI Deep Research" \
  --owner "Owner Name" \
  --status "Active" \
  --sources "Indexed corpora and coverage" \
  --notes "Optional concise notes"
```

Confirm that:
1. `add_tool.py` prints the new row number, `cleanTitle`, and `id` with exit code 0.
2. `build.py` prints the updated tool count (`N+1 tools from SearchToolsOverview.xlsx`).
3. `jq '.tools[-1]' tools.json` shows all fields populated cleanly (including non-null `cleanTitle` and `id`).

## Step 5: Deploy to `list.samuelmok.cc`

Upload the regenerated `tools.json` to the Caddy webroot on `192.168.2.122` via `servtop-ts` and verify the live response:

```bash
scp -o ProxyJump=servtop-ts /home/sam/dev/search-tools-list/tools.json root@192.168.2.122:/usr/local/list/tools.json
ssh -J servtop-ts root@192.168.2.122 'chmod 644 /usr/local/list/tools.json'
curl -fsS https://list.samuelmok.cc/tools.json | jq '{updated, count: (.tools|length), last: .tools[-1].title}'
```

Copy `index.html` the same way when it changed, with `chmod 644`.

When `uv run fetch_icons.py` changed `icons/`, sync the icons too. Caddy runs as user `caddy`, so the directory must keep its execute bit:

```bash
rsync -rlt --checksum -e "ssh -J servtop-ts" /home/sam/dev/search-tools-list/icons/ root@192.168.2.122:/usr/local/list/icons/
ssh -J servtop-ts root@192.168.2.122 'chmod 755 /usr/local/list/icons; chmod 644 /usr/local/list/icons/*'
```

Never run `chmod 644 /usr/local/list/*`. The glob removes the execute bit from `icons/`, and every icon returns `403`.

## Step 6: Report what was added

Show the user a compact table of the added row's fields (title, URL, phase, type, cost, status, owner, coverage, notes, curation flags) plus the updated total tool count and live verification result.
