# Multi-Source Data Reconciliation Engine

Takes customer/order records from CSV, Excel, an API/JSON source, and PDF exports — files that disagree on schema, formatting, and sometimes the actual values — and merges them into one deduplicated, mismatch-flagged dataset.

## Why

A friend was complaining about how much manual work goes into reconciling data across different systems (a CRM export, a finance spreadsheet, an API dump, a scanned PDF) that all describe the same customers but never agree on field names or formats. I'd been meaning to test my Python skills on something outside of tutorials, so I built the whole pipeline: ingestion, normalization, fuzzy matching, and reporting.

## What's actually interesting here

**No `openpyxl`.** `xlsx_io.py` reads and writes `.xlsx` by treating it as what it actually is — a zip container with OOXML inside. It walks `xl/worksheets/sheet1.xml`, resolves shared-string indices against `xl/sharedStrings.xml`, and reconstructs rows from raw `<c>`/`<v>` cell nodes. Writing works the same way in reverse: hand-built `[Content_Types].xml`, `_rels`, and worksheet XML, zipped up directly.

**No PDF library required.** `pdf_io.py` can generate a minimal valid PDF from scratch — PDF object graph, xref table, trailer, byte offsets, all computed by hand — for test fixtures. Reading falls back the same way: if `pdfplumber` isn't installed, a regex pulls text runs directly out of the raw PDF content stream (`(...) Tj` operators).

**OCR-aware normalization.** Scanned/exported records show up with `O`↔`0`, `I`/`l`↔`1`, `S`/`B`↔`8` confusion. `utils.py` runs a character-substitution pass on phone numbers and dollar amounts before parsing, so `"55O-123-4567"` and `"$1,25O.0O"` resolve correctly instead of silently failing.

**Ambiguous number formats, resolved with actual logic, not a locale flag.** `to_float()` has to decide whether `"1,234"` means one thousand two hundred thirty-four or 1.234 — it checks digit-group length after the last separator to disambiguate US thousands-commas from European decimal-commas, instead of assuming a fixed locale.

**Two-pass entity matching.** `matching.py` first clusters records by hard identifiers (customer ID, email, phone), then runs a second fuzzy pass merging clusters that share a phone/DOB and a high name-similarity score (via `rapidfuzz`, with a `difflib` fallback if it's not installed) — catching the same person spelled two different ways across sources without over-merging unrelated near-matches.

## How it works
Ingestion → Normalization → Matching/Clustering → Mismatch detection → Golden record output

1. **Ingest** — CSV, Excel (own OOXML reader), API (local JSON/JSONL or live HTTP), PDF (via `pdfplumber` or the regex fallback).
2. **Normalize** — field aliasing (`customer_id`/`id`/`cust_id` all map to one canonical key), OCR correction, date/phone/currency parsing.
3. **Match** — hard-key clustering, then fuzzy merge pass on the leftovers.
4. **Reconcile** — for each cluster, pick the most-complete record per field (weighted by configured source priority) into one "golden" record, and flag any critical field where sources actually disagree.
5. **Output** — `normalized_records.csv`, `duplicate_records.csv`, `mismatch_report.csv`, `unified_dataset.csv`, `reconciliation_report.json`.

## Running it

```bash
pip install -r requirements.txt

# Generates sample data across all 4 source types, runs the full pipeline
python scripts/run_demo.py

# Or point it at your own sources via config
python -m src.recon_engine --config configs/reconciliation_config.json

# Or use the Streamlit UI to upload files and map fields interactively
streamlit run ui_streamlit.py
```

Config maps each source to a type/path, sets a similarity threshold for fuzzy matching, and lets you define field aliases per-source (e.g. one system calls it `order_total`, another calls it `net_amount` — both map to `amount`).

## Tests

```bash
python tests/test_engine.py
```

Runs the demo pipeline end-to-end against generated sample data and asserts on record counts, duplicate groups, and mismatch counts.

## Known limitations

- The PDF reader assumes a simple, roughly tabular text layout — it's not going to parse a scanned invoice with a complex multi-column layout.
- Fuzzy matching threshold is global, not per-field — a project-specific tuning pass would help if names and addresses need different tolerance.
- No persistence layer; each run is stateless and re-ingests everything from scratch.

## License

MIT