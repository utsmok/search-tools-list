---
name: Search tools overview
description: Library A–Z index for browsing and filtering 507 research search tools.
colors:
  petrol: "#0b5d70"
  paper: "#ffffff"
  ink: "#14181b"
  ink-secondary: "#4b535a"
  ink-muted: "#66707a"
  rule: "#d5dade"
  rule-strong: "#9aa4ac"
  petrol-tint: "#e8f0f2"
  petrol-tint-subtle: "#f3f7f8"
  status-warn: "#8a5400"
  status-bad: "#a52a2a"
typography:
  masthead:
    fontFamily: "system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif"
    fontSize: "20px"
    fontWeight: 600
    lineHeight: 1.2
    letterSpacing: "-0.01em"
  entry:
    fontFamily: "Georgia, 'Noto Serif', 'DejaVu Serif', serif"
    fontSize: "15px"
    fontWeight: 400
    lineHeight: 1.3
    letterSpacing: "0em"
  caps:
    fontFamily: "system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif"
    fontSize: "12px"
    fontWeight: 600
    lineHeight: 1.3
    letterSpacing: "0.07em"
  ui:
    fontFamily: "system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: 1.4
    letterSpacing: "0em"
  control:
    fontFamily: "system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif"
    fontSize: "13px"
    fontWeight: 500
    lineHeight: 1.3
    letterSpacing: "0em"
rounded:
  control: "3px"
  badge: "9px"
spacing:
  xs: "6px"
  sm: "8px"
  md: "16px"
  lg: "24px"
components:
  key-toggle:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    borderColor: "{colors.rule}"
    rounded: "{rounded.control}"
    padding: "0 10px"
  key-toggle-active:
    backgroundColor: "{colors.petrol}"
    textColor: "{colors.paper}"
    borderColor: "{colors.petrol}"
    rounded: "{rounded.control}"
    padding: "0 10px"
  guide-chip:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    borderColor: "{colors.rule-strong}"
    rounded: "{rounded.control}"
    padding: "0 8px"
---

## Overview

**Creative North Star: "The Library A–Z Index"**

The interface treats 507 research search tools like a printed library database register brought onto the web. Bold serif titles, hanging-indent annotations, small-caps section heads, dot-leader counts, and a three-mark reference key orient the reader without cards, shadows, or badge clutter.

## Colors

White paper (`#ffffff`) and near-black ink (`#14181b`) carry the register. One petrol accent (`#0b5d70`) anchors the 64px masthead band, reference marks, links on hover, active filter states, and browser selection surfaces. Pale petrol tints (`#e8f0f2`, `#f3f7f8`) distinguish the left facet rail, row hover states, and expanded detail records.

Amber (`#8a5400`) and red (`#a52a2a`) belong exclusively to non-active tool statuses (`Caution` and `Unmaintained` in amber; `Discontinued` and similar statuses in red).

## Typography

Two system font stacks separate content from apparatus with zero network font requests:

- **Entry voice:** Georgia serif (falling back to Noto Serif and DejaVu Serif) at a single 15px size for tool titles (bold), annotations (roman, `1.25em` hanging indent), and table attribute columns.
- **Apparatus voice:** System sans-serif for the masthead heading (20px), small-caps labels and column headers (`12px`, `0.07em` tracking, uppercase), facet controls (14px), and tabular-numeral counts.

## Layout & Spacing

Desktop uses a 260px sticky left facet rail paired with a fluid 5-column fixed-layout table inside a full-width ledger beneath the 64px sticky masthead and key bar. Hairline rules (`1px #d5dade`) separate entries; heavy ink rules (`2px #14181b` and `1.5px #14181b`) frame the key bar, column headers, group headers, and expanded detail rows.

- **Below 1180px:** The five table columns fold into stacked entry blocks with inline small-caps attribute labels, and column headers become a wrapped sort bar.
- **Below 760px:** Sticky positioning releases, controls wrap cleanly, and the facet rail collapses behind the `Filters` toggle button.

## Components

- **Reference marks (`◆`, `▲`, `△`):** Authored 9px inline SVG symbols following tool titles (`In the A–Z list`, `In a discipline guide`, `Candidate for a guide`). Their legend in the key bar doubles as interactive toggle buttons that reverse to white on petrol when active.
- **Facet rail:** Collapsible `<details>` groups with small-caps headers, selected-count pills, checkbox rows, dotted leaders, and live cross-filtered counts.
- **Expandable record:** Clicking any row opens a full-width petrol-tinted detail record showing the unwrapped description, owner, website, coverage, notes, A–Z status, clickable discipline/candidate filter chips, and internal ID/clean title.

## Do's and Don'ts

- **Do** keep all data density inside typographic rules, tabular numerals, and reference marks.
- **Do** reserve amber and red strictly for non-active status text.
- **Don't** introduce card containers, drop shadows, or colored pill badges for ordinary attributes.
- **Don't** add external CDN scripts, CSS frameworks, or web-font requests.
