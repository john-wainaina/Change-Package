#!/usr/bin/env python3
"""
NEST360 Change Package Navigator — Build Script
Reads YAML data files from ../data/, assembles into data.json,
injects into template.html + app.js to produce the final HTML.

Usage:
    python3 build.py
    python3 build.py --validate-only   (check YAML syntax without building)
"""
import json, os, sys, glob, re
from pathlib import Path

try:
    import yaml
except ImportError:
    print("ERROR: PyYAML not installed. Run: pip install pyyaml")
    sys.exit(1)

BASE = Path(__file__).parent
DATA_DIR = BASE.parent / "data"
DIST_DIR = BASE.parent / "dist"
TEMPLATE = BASE / "template.html"
APP_JS = BASE / "app.js"
OUTPUT = DIST_DIR / "nest360-change-package-navigator.html"

VALIDATE_ONLY = "--validate-only" in sys.argv

REQUIRED_META_KEYS = {"version", "release_date", "intro_steps"}
REQUIRED_MODULE_KEYS = {"id", "name", "short", "gaps"}
REQUIRED_GAP_KEYS = {"id", "title", "ideas"}
REQUIRED_IDEA_KEYS = {"idea", "rationale", "measure"}

MODULE_ORDER = ["cpap", "kmc", "hypothermia", "phototherapy", "ipc", "oxygen", "breastfeeding"]


# ── Acronym expansion ────────────────────────────────────────────────────────
# Spells out technical acronyms in all displayed text, so content can keep using
# short forms in the Excel/YAML. First use in each text field becomes
# "Full name (ABBR)"; text that already defines the acronym is left alone.
# Organisation / product names (WHO, CDC, NHS, NEST360, NEST-IT) are not expanded.
# To add one, add a group below: [(pattern, replacement), ...] — first match wins.
ACRONYM_GROUPS = [
    [("CPAPs", "Continuous Positive Airway Pressure (CPAP) machines"),
     ("CPAP", "Continuous Positive Airway Pressure (CPAP)")],
    [("KMC", "Kangaroo Mother Care (KMC)")],
    [("IPC", "Infection Prevention and Control (IPC)")],
    [("OSCE", "Objective Structured Clinical Examination (OSCE)")],
    [("QI", "Quality Improvement (QI)")],
    [("NBU", "Newborn Unit (NBU)")],
    [("NNU", "Neonatal Unit (NNU)")],
    [("PPM", "Planned Preventive Maintenance (PPM)")],
    [("PDSA", "Plan-Do-Study-Act (PDSA)")],
    [("WIT", "Ward Improvement Team (WIT)")],
    [("BMET", "Biomedical Engineering Technician (BMET)")],
    [("HCWs", "Health Care Workers (HCWs)"), ("HCW", "Health Care Worker (HCW)")],
    [("SOPs", "Standard Operating Procedures (SOPs)"), ("SOP", "Standard Operating Procedure (SOP)")],
    [("HAIs", "Healthcare-Associated Infections (HAIs)"), ("HAI", "Healthcare-Associated Infection (HAI)")],
    [("CPDs", "Continuous Professional Development (CPD)"), ("CPD", "Continuous Professional Development (CPD)")],
    [("PPE", "Personal Protective Equipment (PPE)")],
    [("ANC", "Antenatal Care (ANC)")],
    [("IV", "Intravenous (IV)")],
    [("AC", "Air Conditioning (AC)")],
    [("CRP", "C-reactive protein (CRP)")],
    [("IP", "Infection Prevention (IP)")],
    [("SpO₂", "Oxygen saturation (SpO₂)"), ("SpO2", "Oxygen saturation (SpO2)"), ("SPO2", "Oxygen saturation (SpO2)")],
    [("FiO₂", "Fraction of inspired oxygen (FiO₂)"), ("FiO2", "Fraction of inspired oxygen (FiO2)")],
    [("VLBW", "very low birth weight (VLBW)")],
]
_SKIP_KEYS = {"id"}


def expand_acronyms_in_text(text):
    if not isinstance(text, str) or text.startswith(("http", "#/")):
        return text
    for group in ACRONYM_GROUPS:
        # already defined in this text, e.g. "... (KMC)" -> leave the group alone
        if any(f"({abbr})" in text for abbr, _ in group):
            continue
        for abbr, full in group:
            pat = re.compile(r"(?<![A-Za-z0-9])" + re.escape(abbr) + r"(?![A-Za-z0-9])")
            if pat.search(text):
                text = pat.sub(full, text, count=1)
                break
    return text


def expand_acronyms(obj):
    if isinstance(obj, dict):
        return {expand_acronyms_in_text(k) if isinstance(k, str) else k:
                (v if k in _SKIP_KEYS else expand_acronyms(v)) for k, v in obj.items()}
    if isinstance(obj, list):
        return [expand_acronyms(v) for v in obj]
    return expand_acronyms_in_text(obj)


def load_yaml(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def validate_meta(meta, path):
    missing = REQUIRED_META_KEYS - set(meta.keys())
    if missing:
        raise ValueError(f"{path}: missing keys {missing}")
    if not isinstance(meta["intro_steps"], list):
        raise ValueError(f"{path}: intro_steps must be a list")


def validate_module(mod, path):
    missing = REQUIRED_MODULE_KEYS - set(mod.keys())
    if missing:
        raise ValueError(f"{path}: missing module keys {missing}")
    for i, gap in enumerate(mod["gaps"]):
        gm = REQUIRED_GAP_KEYS - set(gap.keys())
        if gm:
            raise ValueError(f"{path} gap[{i}] '{gap.get('id','?')}': missing keys {gm}")
        for j, idea in enumerate(gap["ideas"]):
            im = REQUIRED_IDEA_KEYS - set(idea.keys())
            if im:
                raise ValueError(f"{path} gap[{i}] idea[{j}]: missing keys {im}")


def main():
    errors = []

    # Load and validate meta
    meta_path = DATA_DIR / "_meta.yaml"
    if not meta_path.exists():
        print(f"ERROR: {meta_path} not found"); sys.exit(1)
    meta = load_yaml(meta_path)
    try:
        validate_meta(meta, meta_path)
    except ValueError as e:
        errors.append(str(e))

    # Load and validate modules
    modules = []
    for mod_id in MODULE_ORDER:
        path = DATA_DIR / f"{mod_id}.yaml"
        if not path.exists():
            errors.append(f"Missing module file: {path}")
            continue
        mod = load_yaml(path)
        try:
            validate_module(mod, path)
        except ValueError as e:
            errors.append(str(e))
        modules.append(mod)

    # Load additional resources
    ar_path = DATA_DIR / "additional_resources.yaml"
    additional_resources = load_yaml(ar_path) if ar_path.exists() else []

    rl_path = DATA_DIR / "resource_links.yaml"
    resource_links = load_yaml(rl_path) if rl_path.exists() else {}

    if errors:
        print("\n=== VALIDATION ERRORS ===")
        for e in errors:
            print(f"  ✗ {e}")
        print(f"\n{len(errors)} error(s) found. Fix before building.")
        sys.exit(1)

    total_gaps = sum(len(m["gaps"]) for m in modules)
    total_ideas = sum(len(g["ideas"]) for m in modules for g in m["gaps"])
    print(f"✓ Validation passed: {len(modules)} modules, {total_gaps} gaps, {total_ideas} ideas")

    if VALIDATE_ONLY:
        print("Validate-only mode — not building HTML.")
        return

    # Assemble data
    data = {
        "version": meta["version"],
        "release_date": meta.get("release_date", ""),
        "introSteps": [[s["label"], s["text"]] for s in meta["intro_steps"]],
        "modules": modules,
        "additionalResources": additional_resources,
        "resourceLinks": resource_links,
    }

    # Normalise gaps: ensure gap_type and category are present even if null
    for mod in data["modules"]:
        for g in mod["gaps"]:
            g.setdefault("gap_type", None)
            g.setdefault("category", None)
            g.setdefault("resources", [])
            for idea in g["ideas"]:
                idea.setdefault("resources", [])

    # Spell out acronyms in all displayed text (ids are left untouched)
    data = expand_acronyms(data)

    # Read template and JS
    if not TEMPLATE.exists():
        print(f"ERROR: {TEMPLATE} not found"); sys.exit(1)
    if not APP_JS.exists():
        print(f"ERROR: {APP_JS} not found"); sys.exit(1)

    template = TEMPLATE.read_text(encoding="utf-8")
    app_js = APP_JS.read_text(encoding="utf-8")

    # Embed
    safe_json = json.dumps(data, separators=(",", ":"), ensure_ascii=False)
    safe_json = safe_json.replace("</script", "<\\/script")

    assert template.count("__DATA_JSON__") == 1, "template must contain exactly one __DATA_JSON__"
    assert template.count("__APP_JS__") == 1, "template must contain exactly one __APP_JS__"

    final = template.replace("__DATA_JSON__", safe_json).replace("__APP_JS__", app_js)

    DIST_DIR.mkdir(exist_ok=True)
    OUTPUT.write_text(final, encoding="utf-8")

    size_kb = OUTPUT.stat().st_size / 1024
    print(f"✓ Built: {OUTPUT} ({size_kb:.0f} KB)")
    print(f"  Modules : {len(modules)}")
    for m in modules:
        n_ideas = sum(len(g['ideas']) for g in m['gaps'])
        print(f"    {m['id']}: {len(m['gaps'])} gaps, {n_ideas} ideas")
    print(f"  Total   : {total_gaps} gaps, {total_ideas} ideas")
    linked = sum(1 for v in resource_links.values() if v)
    print(f"  Resource links: {linked}/{len(resource_links)} have a verified URL")


if __name__ == "__main__":
    main()
