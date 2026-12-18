#!/usr/bin/env python3
"""CI smoke test for bits-motion: layout/audit checks, compile, gate fixtures."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FAIL = []


def check(cond, msg):
    if not cond:
        FAIL.append(msg)


def run(cmd, cwd=None, expect=0):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    check(r.returncode == expect, f"{' '.join(map(str, cmd))} (cwd {cwd}) -> {r.returncode}, expected {expect}\n{r.stdout[-500:]}\n{r.stderr[-500:]}")
    return r


# static / audit
skill = (ROOT / "SKILL.md").read_text()
check(re.search(r"^name:\s*bits-motion\s*$", skill, re.M), "frontmatter name")
check(re.search(r"^description:", skill, re.M), "frontmatter description")
docs = "\n".join(p.read_text() for p in ROOT.rglob("*.md") if ".git" not in p.parts)
for sec in ("§9", "§10", "§11", "§12", "§13", "§14"):
    check(re.search(r"aturan-bersama\.md`?\s*" + sec, docs), f"missing shared pointer {sec}")
check("pembagian-aturan.md" in docs, "missing pembagian-aturan pointer")
check("kinetic typography" in docs.lower() and "default" in docs.lower(), "kinetic typography default missing")
check("opener-konsep" not in docs, "removed opener reference present")
for p in ROOT.rglob("*"):
    if not p.is_file() or ".git" in p.parts or p.suffix not in (".md", ".py", ".mjs", ".js", ".json"):
        continue
    if p.name == "smoke.py":
        continue
    t = p.read_text(errors="ignore")
    for bad in ("/root/", "/Users/", "/tmp/opencode"):
        check(bad not in t, f"absolute path {bad} in {p.relative_to(ROOT)}")

# manifests
for f in (".claude-plugin/plugin.json", ".claude-plugin/marketplace.json"):
    p = ROOT / f
    check(p.exists(), f"missing {f}")
    if p.exists():
        try:
            json.loads(p.read_text())
        except Exception as e:
            check(False, f"{f} invalid JSON: {e}")

# compile
for p in list((ROOT / "qc").glob("*.py")) + list((ROOT / "scripts").glob("*.py")):
    run([sys.executable, "-m", "py_compile", str(p)])
for p in (ROOT / "scripts").glob("*.mjs"):
    run(["node", "--check", str(p)])

with tempfile.TemporaryDirectory() as td:
    d = Path(td)
    (d / "qc").mkdir(); (d / "assets" / "fonts").mkdir(parents=True); (d / "audio").mkdir(); (d / "output").mkdir()
    shutil.copy2(ROOT / "qc" / "type-presets.json", d / "qc")
    shutil.copy2(ROOT / "qc" / "type_gate.py", d / "qc")
    for f in ("Fraunces", "JetBrainsMono", "Caveat"):
        (d / "assets" / "fonts" / f"{f}.ttf").write_bytes(b"x" * 2048)
    (d / "render.py").write_text('TYPE_PRESET = "editorial"\nD = "assets/fonts/Fraunces.ttf"\nM = "assets/fonts/JetBrainsMono.ttf"\nA = "assets/fonts/Caveat.ttf"\n')
    run([sys.executable, "qc/type_gate.py"], cwd=d)
    (d / "render.py").write_text('TYPE_PRESET = ""\n')
    run([sys.executable, "qc/type_gate.py"], cwd=d, expect=1)

    # sync + geometry fixture (Pillow required for frame rendering)
    try:
        from PIL import Image, ImageDraw, ImageFont  # noqa
    except Exception:
        Image = None
    if Image is not None:
        for name in ("frame_probe.py", "sync_gate.py", "geometry_gate.py"):
            shutil.copy2(ROOT / "qc" / name, d / "qc")
        (d / "audio" / "words.json").write_text(json.dumps({"vo_delay": 1.0, "segments": []}))
        (d / "qc" / "sync-cases.json").write_text(json.dumps([{"text": "ngantuk", "t_vo": 1.1}, {"text": "enam jam", "t_vo": 5.0}]))
        (d / "render.py").write_text('''from PIL import Image, ImageDraw, ImageFont
W, H, FPS, DUR = 540, 960, 30, 12
def _f(sz): return ImageFont.load_default(size=sz)
KEYS = [("ngantuk", 2.1), ("enam jam", 6.0)]
def frame_at(t):
    img = Image.new("RGB", (W, H), (245, 241, 234)); dr = ImageDraw.Draw(img); y = 300
    for s, at in KEYS:
        if at <= t < at + 3:
            dr.text((54, y), s, font=_f(40), fill=(20, 20, 20))
        y += 160
    return img
if __name__ == "__main__":
    pass
''')
        run([sys.executable, "qc/sync_gate.py"], cwd=d)
        run([sys.executable, "qc/geometry_gate.py", "--samples", "3"], cwd=d)

if FAIL:
    print("FAIL:")
    for f in FAIL:
        print(" -", f)
    sys.exit(1)
print("bits-motion smoke OK")
