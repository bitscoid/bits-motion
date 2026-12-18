#!/usr/bin/env python3
"""
The type gate for bits-motion — fails until a preset is chosen.

    python3 qc/type_gate.py              # run from the project root
    python3 qc/type_gate.py --root <dir>

The eight registers in qc/type-presets.json are the same data as the other
three BITS skills. A project chooses one in `render.py`:

    TYPE_PRESET = "editorial"

or, for a family the table does not list (still three distinct families):

    TYPE_PRESET = "custom"
    TYPE_CUSTOM = {"display": "Family A", "meta": "Family B", "accent": "Family C"}

Fails on:
  1. TYPE_PRESET is missing, empty, or not a known key / "custom"
  2. the chosen preset reuses a family across roles
  3. a family cannot be resolved: its name (or file stem) is not referenced in
     render.py and no non-empty font file sits in assets/fonts/
  4. a preset entry has no capRatio, a wrong key, or a ratio outside (0, 1)

Warns, never fails, when this folder repeats the previous run's preset.
"""

import argparse
import json
import re
import sys
from pathlib import Path

ap = argparse.ArgumentParser(description="bits-motion type gate")
ap.add_argument("--root", default=None)
a = ap.parse_args()

if a.root:
    ROOT = Path(a.root).expanduser().resolve()
elif (Path.cwd() / "render.py").exists():
    ROOT = Path.cwd()
else:
    ROOT = Path(__file__).resolve().parent.parent

RENDER = ROOT / "render.py"
PRESETS_FILE = ROOT / "qc" / "type-presets.json"
RECORD = ROOT / "work" / "type-used.json"

findings = []
warnings = []

if not RENDER.exists():
    sys.exit(f"missing {RENDER}")
if not PRESETS_FILE.exists():
    sys.exit(
        f"missing {PRESETS_FILE.relative_to(ROOT)} — copy qc/type-presets.json from the skill"
    )

try:
    presets = json.loads(PRESETS_FILE.read_text())
except Exception as e:
    sys.exit(f"qc/type-presets.json is not valid JSON: {e}")

source = RENDER.read_text(errors="replace")

# --- validate the preset data itself -----------------------------------------
for key, p in sorted(presets.items()):
    fams = [p.get("display"), p.get("meta"), p.get("accent")]
    ratios = p.get("capRatio")
    if not isinstance(ratios, dict):
        findings.append(f'preset "{key}" has no capRatio in qc/type-presets.json')
        continue
    for fam in fams:
        if fam not in ratios:
            findings.append(f'preset "{key}" capRatio has no entry for "{fam}"')
    for fam in sorted(set(ratios) - set(fams)):
        findings.append(
            f'preset "{key}" capRatio names "{fam}", not one of its families'
        )
    for fam, val in sorted(ratios.items()):
        if not isinstance(val, (int, float)) or not (0 < val < 1):
            findings.append(
                f'preset "{key}" capRatio for "{fam}" is {val!r}; expected 0 < r < 1'
            )

m = re.search(r"^\s*TYPE_PRESET\s*=\s*['\"]([^'\"]*)['\"]", source, re.M)
chosen = m.group(1) if m else ""

font_dir = ROOT / "assets" / "fonts"
font_files = []
if font_dir.exists():
    font_files = [
        p
        for p in font_dir.iterdir()
        if p.is_file()
        and p.suffix.lower() in (".ttf", ".otf", ".woff", ".woff2")
        and p.stat().st_size > 0
    ]


def norm(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())


# the custom-family names live in TYPE_CUSTOM itself; that is a declaration,
# not evidence the font is loaded. Strip that block before checking references.
source_no_custom = re.sub(r"^\s*TYPE_CUSTOM\s*=\s*\{.*?\}", "", source, flags=re.M | re.S)

if not font_files:
    findings.append(
        "no font files in assets/fonts/ — every family is downloaded from Google Fonts\n"
        "    into the project; fonts are never read from the machine"
    )


font_paths = re.findall(r"assets/fonts/[^'\"\s)]+", source_no_custom)
path_keys = [norm(Path(x).stem) for x in font_paths]


def family_resolved(fam):
    key = norm(fam)
    if not key:
        return False
    if any(key in pk or pk in key for pk in path_keys if pk):
        return True
    return any(key in norm(p.stem) or norm(p.stem) in key for p in font_files)


if not m:
    findings.append("TYPE_PRESET is not set in render.py.")
elif not chosen:
    findings.append(
        "TYPE_PRESET is empty in render.py. Pick the topic's register:\n    "
        + "\n    ".join(sorted(presets) + ["custom"])
    )
elif chosen == "custom":
    mc = re.search(r"^\s*TYPE_CUSTOM\s*=\s*\{(.*?)\}", source, re.M | re.S)
    if not mc:
        findings.append(
            'TYPE_PRESET is "custom" but TYPE_CUSTOM is not set in render.py.\n'
            "    Expected: TYPE_CUSTOM = {'display': 'Family', 'meta': 'Family', 'accent': 'Family'}"
        )
    else:
        fams = dict(
            re.findall(
                r"['\"]?(display|meta|accent)['\"]?\s*:\s*['\"]([^'\"]+)['\"]",
                mc.group(1),
            )
        )
        if sorted(fams) != ["accent", "display", "meta"]:
            findings.append("TYPE_CUSTOM must name display, meta and accent.")
        elif len(set(fams.values())) < 3:
            findings.append("TYPE_CUSTOM reuses a family across roles.")
        else:
            for role, fam in sorted(fams.items()):
                if not family_resolved(fam):
                    findings.append(
                        f'custom {role} family "{fam}" is not referenced in render.py and\n'
                        "    has no font file in assets/fonts/ — it would render in a fallback."
                    )
elif chosen not in presets:
    findings.append(
        f'TYPE_PRESET "{chosen}" is not a preset, and is not "custom". Valid keys:\n    '
        + "\n    ".join(sorted(presets) + ["custom"])
    )
else:
    fams = [
        presets[chosen]["display"],
        presets[chosen]["meta"],
        presets[chosen]["accent"],
    ]
    if len(set(fams)) < 3:
        findings.append(
            f'preset "{chosen}" reuses a family across roles ({", ".join(fams)}).'
        )
    for fam in fams:
        if not family_resolved(fam):
            findings.append(
                f'preset "{chosen}" names "{fam}", which is not referenced in render.py\n'
                "    and has no font file in assets/fonts/ — it would render in a fallback."
            )

previous = None
if RECORD.exists():
    try:
        previous = json.loads(RECORD.read_text()).get("preset")
    except Exception:
        previous = None
if previous and previous == chosen:
    warnings.append(
        f'this folder already ran with "{chosen}". Reruns are fine; a new film in the\n'
        "    same series should pick a different register."
    )

if warnings:
    for w in warnings:
        print(f"note: {w}")
if findings:
    print("\n".join(findings))
    sys.exit(1)

RECORD.parent.mkdir(parents=True, exist_ok=True)
RECORD.write_text(json.dumps({"preset": chosen}, indent=1))
print(f"type gate OK: {chosen}")
