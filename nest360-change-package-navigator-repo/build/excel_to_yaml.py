#!/usr/bin/env python3
"""
excel_to_yaml.py — NEST360 Change Package Navigator

Reads:  data/Change_Package.xlsx   (the team's Excel master)
Writes: data/cpap.yaml, kmc.yaml, hypothermia.yaml, phototherapy.yaml, ipc.yaml

Run manually:  python3 build/excel_to_yaml.py
Runs automatically in GitHub/GitLab CI before build.py

Resources column supports:
  • Comma-separated  (recommended going forward):  "BMET Technical Job Aids, Quality of care tool"
  • Space-concatenated (existing style):            "BMET Technical Job Aids Quality of care tool"
  Both are handled automatically.
"""

import sys, re, yaml
from pathlib import Path
from collections import defaultdict

try:
    from openpyxl import load_workbook
except ImportError:
    print("ERROR: openpyxl not installed. Run: pip install openpyxl")
    sys.exit(1)

BASE     = Path(__file__).parent.parent   # repo root
DATA_DIR = BASE / "data"
EXCEL    = DATA_DIR / "Change_Package.xlsx"

# ── Module metadata (never changes; Excel uses these names in column A) ────────
MODULE_META = {
    "CPAP": {
        "id": "cpap", "name": "CPAP", "short": "CPAP",
    },
    "KMC": {
        "id": "kmc", "name": "Kangaroo Mother Care (KMC)", "short": "KMC",
    },
    "Hypothermia": {
        "id": "hypothermia", "name": "Hypothermia", "short": "Hypothermia",
    },
    "Phototherapy": {
        "id": "phototherapy", "name": "Phototherapy", "short": "Phototherapy",
    },
    "Infection Prevention Control (IPC)": {
        "id": "ipc", "name": "Infection Prevention and Control (IPC)", "short": "IPC",
    },
}

# ── Normalise strings for fuzzy matching (handles minor punctuation diffs) ─────
def _norm(s):
    if not s:
        return ""
    s = str(s).lower().strip()
    s = re.sub(r'[,]', '', s)           # strip commas
    s = re.sub(r'[-]', ' ', s)          # hyphens → spaces (cross-contamination = cross contamination)
    s = re.sub(r'[():]', '', s)         # drop parens and colons
    s = re.sub(r'\s+', ' ', s).strip()  # collapse whitespace
    return s

# ── Slugify a gap title to a stable URL-safe id ────────────────────────────────
def _slugify(title):
    s = title.lower()
    s = re.sub(r'[^a-z0-9\s]', '', s)
    s = re.sub(r'\s+', '-', s.strip())
    # Shorten: keep the most distinctive first words
    parts = s.split('-')
    return '-'.join(parts[:6])

# ── Load existing YAML to preserve gap_ids and gap_type/category metadata ──────
def _load_existing_yaml():
    """Returns two dicts:
      gap_ids   : {mod_id: {norm_title: gap_id}}
      gap_meta  : {mod_id: {norm_title: {'gap_type': ..., 'category': ...}}}
    """
    gap_ids  = defaultdict(dict)
    gap_meta = defaultdict(dict)
    for xl_name, meta in MODULE_META.items():
        mod_id = meta["id"]
        path = DATA_DIR / f"{mod_id}.yaml"
        if not path.exists():
            continue
        with open(path) as f:
            mod = yaml.safe_load(f)
        for g in mod.get("gaps", []):
            nt = _norm(g["title"])
            gap_ids[mod_id][nt] = g["id"]
            gap_meta[mod_id][nt] = {
                "gap_type":  g.get("gap_type"),
                "category":  g.get("category"),
                "resources": g.get("resources") or [],   # gap-level resources
            }
    return gap_ids, gap_meta

# ── Resource parser ────────────────────────────────────────────────────────────
def _build_resource_parser():
    """Loads resource_links.yaml and returns a parse function that splits a cell
    value into a list of canonical resource names."""
    rl_path = DATA_DIR / "resource_links.yaml"
    if not rl_path.exists():
        return lambda s: [s.strip()] if s and s.strip() else []

    with open(rl_path) as f:
        rl = yaml.safe_load(f) or {}

    # Map normalised → canonical name, sorted longest-first for greedy matching
    norm_to_canon = {_norm(k): k for k in rl if k}
    sorted_norms  = sorted(norm_to_canon.keys(), key=len, reverse=True)

    def _parse(cell_value):
        if not cell_value:
            return []
        s = str(cell_value).strip()
        if not s:
            return []

        # ── Preferred: comma-separated ──────────────────────────────────────
        if ',' in s:
            parts = [p.strip() for p in s.split(',') if p.strip()]
            # Map each part to canonical name if possible
            result = []
            for p in parts:
                np = _norm(p)
                result.append(norm_to_canon.get(np, p))
            return result

        # ── Greedy match against known resource names ────────────────────────
        found    = []
        ns       = _norm(s)         # normalise the whole cell
        pos      = 0
        while pos < len(ns):
            matched = False
            for nn in sorted_norms:
                if ns.startswith(nn, pos):
                    found.append(norm_to_canon[nn])
                    pos += len(nn)
                    # skip whitespace
                    while pos < len(ns) and ns[pos] == ' ':
                        pos += 1
                    matched = True
                    break
            if not matched:
                # Rest doesn't match any known name — treat as one unknown resource
                # Map back to original-case substring if possible
                remaining_norm = ns[pos:]
                # Try to find a canonical match for the whole remaining text
                canon = norm_to_canon.get(remaining_norm, s[pos:])
                found.append(canon.strip())
                break

        return [r for r in found if r]

    return _parse

# ── Main conversion ────────────────────────────────────────────────────────────
def convert():
    if not EXCEL.exists():
        print(f"ERROR: {EXCEL} not found.")
        sys.exit(1)

    print(f"Reading {EXCEL.name} …")
    wb = load_workbook(str(EXCEL), read_only=True)

    if "Template" not in wb.sheetnames:
        print("ERROR: Sheet named 'Template' not found in the Excel file.")
        sys.exit(1)

    ws   = wb["Template"]
    rows = list(ws.iter_rows(values_only=True))
    header = rows[0]
    data   = [r for r in rows[1:] if any(r)]

    # Expected columns (0-indexed): Intervention, Care Gap, Change Ideas,
    # Rationale, Process measure, Resource
    print(f"  {len(data)} change ideas found across all modules.")
    print()

    gap_ids, gap_meta = _load_existing_yaml()
    parse_resources   = _build_resource_parser()

    # ── Group rows: module → gap → ideas ──────────────────────────────────────
    modules_data = defaultdict(lambda: defaultdict(list))
    unknown_modules = set()

    for row in data:
        xl_mod  = str(row[0]).strip() if row[0] else ""
        xl_gap  = str(row[1]).strip() if row[1] else ""
        idea    = str(row[2]).strip() if row[2] else ""
        rat     = str(row[3]).strip() if row[3] else ""
        measure = str(row[4]).strip() if row[4] else ""
        res_raw = row[5]

        if xl_mod not in MODULE_META:
            unknown_modules.add(xl_mod)
            continue
        if not xl_gap or not idea:
            continue

        resources = parse_resources(res_raw)
        modules_data[xl_mod][xl_gap].append({
            "idea":      idea,
            "rationale": rat,
            "measure":   measure,
            "resources": resources,
        })

    if unknown_modules:
        print(f"WARNING: Skipped unrecognised module names: {unknown_modules}")
        print(f"  Recognised names: {list(MODULE_META.keys())}")
        print()

    # ── Build and write YAML per module ────────────────────────────────────────
    warnings = []
    for xl_mod, meta in MODULE_META.items():
        mod_id   = meta["id"]
        mod_gaps = modules_data[xl_mod]

        if not mod_gaps:
            print(f"  WARNING: No data found for {xl_mod} — skipping.")
            continue

        gaps_out = []
        for gap_title, ideas in mod_gaps.items():
            nt = _norm(gap_title)

            # Stable gap ID: reuse existing if title matches, else generate new
            if nt in gap_ids[mod_id]:
                gid = gap_ids[mod_id][nt]
            else:
                gid = _slugify(gap_title)
                warnings.append(
                    f"  NEW gap in {xl_mod}: '{gap_title}' → id='{gid}' "
                    f"(add gap_type/category to resource_links.yaml if needed)"
                )

            # Preserve gap_type, category, and gap-level resources from YAML
            existing = gap_meta[mod_id].get(nt, {})
            gap_obj  = {"id": gid, "title": gap_title}
            if existing.get("gap_type"):
                gap_obj["gap_type"] = existing["gap_type"]
            if existing.get("category"):
                gap_obj["category"] = existing["category"]
            if existing.get("resources"):
                gap_obj["resources"] = existing["resources"]

            # Ideas
            ideas_out = []
            for idea in ideas:
                io = {
                    "idea":      idea["idea"],
                    "rationale": idea["rationale"],
                    "measure":   idea["measure"],
                }
                if idea["resources"]:
                    io["resources"] = idea["resources"]
                ideas_out.append(io)
            gap_obj["ideas"] = ideas_out
            gaps_out.append(gap_obj)

        mod_yaml = {
            "id":    mod_id,
            "name":  meta["name"],
            "short": meta["short"],
            "gaps":  gaps_out,
        }

        out_path = DATA_DIR / f"{mod_id}.yaml"
        with open(out_path, "w", encoding="utf-8") as f:
            yaml.dump(mod_yaml, f, allow_unicode=True, default_flow_style=False,
                      sort_keys=False, width=120, indent=2)

        n_ideas = sum(len(g["ideas"]) for g in gaps_out)
        print(f"  ✓ {out_path.name}  —  {len(gaps_out)} gaps, {n_ideas} ideas")

    if warnings:
        print()
        print("Warnings (review before deploying):")
        for w in warnings:
            print(w)

    print()
    print("Done. Run  python3 build/build.py  to rebuild the HTML.")

if __name__ == "__main__":
    convert()
