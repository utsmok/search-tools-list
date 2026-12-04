# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

User's choice (2026-12-04): plain static HTML, CSS and JavaScript. No framework, no CDN library. Web fonts
were not discussed; the build uses system font stacks.
The page (`index.html`) and the data (`tools.json`) are separate files. The page loads the data at runtime,
so it needs an HTTP server and does not open from `file://`.
Deploy target: Caddy `file_server` in `/usr/local/list` on the home server, public through the Cloudflare
proxy at `list.samuelmok.cc`.

## Users

Confirmed 2026-12-04: two audiences of equal weight.

- Researchers and students at the University of Twente. They need the right search tool for their research
  phase and discipline.
- Guide editors and information specialists. They check which tools sit in which discipline guide and
  which are candidates.

## Product Purpose

A read-only web view of the search tools list that Excel serves poorly: sort, search, filter and group
more than 500 tools on one page. [Inferred from the brief: the spreadsheet stays the source of truth, and
the page is regenerated from it.]

## Operating Context

- Source file: `SearchToolsOverview.xlsx`, sheet `Search Tools`, 507 rows and 15 filled columns
  (December 4, 2026). The user edits it by hand in Excel.
- `build.py` converts the sheet into `tools.json`.
- The page is public. There is no login.

## Capabilities and Constraints

From the brief:

- Sorting on every column.
- Full-text search.
- Filtering by facet.
- Grouping the list by facet.

Confirmed 2026-12-04:

- All 15 columns are published, including the three curation columns (`in A-Z?`,
  `Included in discipline guides for:`, `Candidate to include in...`). The bookkeeping columns `ID` and
  `clean_title` appear only inside a row's details.
- The first view is grouped by phase. Every other facet, an A–Z view and a flat list are one menu choice away.
- The 17 tools with a non-active status are shown by default, marked in colour.

## Evidence on Hand

- The sheet itself: 507 tools. Facets and their value counts: Cost (4), Phase (9), Status (6), Type (20),
  in A–Z (yes or empty), discipline guides (25 values), candidates (26 values). Guides and candidates are
  multi-valued, separated by semicolons.
- Known data quirks: three IDs are each used twice; 15 notes cells carry stray whitespace; two URLs use
  `http://`.

## Product Principles

1. The spreadsheet is the only source of truth. The page never stores edits.
2. Two clicks take a visitor from the full list to the tools for one phase, discipline or cost.
3. Nothing is hidden by surprise: every count is visible, and every field of the sheet is reachable.
4. The page works from a plain static file server and makes no external requests.
