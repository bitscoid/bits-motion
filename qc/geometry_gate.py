#!/usr/bin/env python3
"""
The geometry gate for the motion (Python/PIL) engine — RENDER.md §7.

Reads every text the project draws (through the `ImageDraw.text` hook in
`frame_probe.py`) at a set of sample frames and checks safe area, portrait
content box, action rail, read line, cap height, and collision — the same
numbers as Remotion's `geometry-gate.mjs` and HyperFrames' `qc/boxes.py`:

  edge 4%          both orientations, every element that carries meaning
  portrait box     top 13% / bottom 20% / 5% both sides  (1080x1920 ->
                   x 54..1026, y 250..1536), skipped for decorative paint
  action rail      below 55% of the height the right edge pulls in to 88%
  read line        anything that must be read sits above 28% from the bottom
  title-safe 10%   landscape: readable text, no portrait band
  cap height       primary 4% / supporting 2.5% of the SHORT side
  collision        coverage of the smaller box > 2% flags; identical boxes
                   are a deliberate re-draw (text over its own highlight)

Normative copy: `bits-video-produksi: references/aturan-bersama.md` §11;
`qc/safe_band.py` proves the constants have not drifted.

    python3 qc/geometry_gate.py                 # run from the project root
    python3 qc/geometry_gate.py --samples 15
    python3 qc/geometry_gate.py --report        # findings never fail
    QC_SAMPLES=9 python3 qc/geometry_gate.py    # same as --samples

Contrast is NOT checked here: the drawn fill is recorded, but the background
under the glyph is a composite of paint layers the hook cannot see. Keep the
contrast check in the project (RENDER.md §7 has the recipe) or judge it on
the contact sheet.

A finding is advice: fix the scene, or keep it and write the reason beside
the beat. Exits 1 so a CI step can gate on it; `--report` always exits 0.

Roles: the motion engine has no `data-qc` attribute. Everything drawn counts
as content; `--deco` marks strings that may bleed past the portrait box (a
watermark, a grain label) while still keeping the 4% edge.
"""

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    from frame_probe import ProbeError, load_probe, parse_color
except ImportError:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from frame_probe import ProbeError, load_probe, parse_color

SAFE = {
    "edge": 0.04,
    "portrait": {
        "top": 0.13,
        "bottom": 0.20,
        "left": 0.05,
        "right": 0.05,
        "readBottom": 0.28,
    },
    "rail": {"fromY": 0.55, "insetRight": 0.12},
    "readEdge": 0.10,
}
EPS = 0.5


def band_box(W, H):
    P = SAFE["portrait"]
    return {
        "x0": round(W * P["left"]),
        "x1": round(W * (1 - P["right"])),
        "y0": round(H * P["top"]),
        "y1": round(H * (1 - P["bottom"])),
        "read_y1": round(H * (1 - P["readBottom"])),
        "rail_y": round(H * SAFE["rail"]["fromY"]),
        "rail_x1": round(W * (1 - SAFE["rail"]["insetRight"])),
    }


def cover(a, b):
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    if ix <= 0 or iy <= 0:
        return 0.0
    smaller = min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1]))
    if smaller <= 0:
        return 0.0
    return (ix * iy) / smaller


def glyph_join(records):
    """Merge per-character draws into line boxes on the same baseline band.

    Several projects draw display text one letter at a time (tracking, masks).
    Judging each letter alone would flag every one of them against the box and
    invent letter-vs-letter collisions. Records whose vertical extents
    overlap by more than half of the shorter one and whose gaps are small
    merge into one box; distinct lines stay distinct.
    """
    items = [r for r in records if r.get("bbox")]
    out = []
    used = [False] * len(items)
    for i, r in enumerate(items):
        if used[i]:
            continue
        x0, y0, x1, y1 = r["bbox"]
        size = r.get("font_size")
        used[i] = True
        for j in range(i + 1, len(items)):
            if used[j]:
                continue
            o = items[j]
            if not o.get("bbox"):
                continue
            ox0, oy0, ox1, oy1 = o["bbox"]
            oy = min(y1, oy1) - max(y0, oy0)
            if oy <= 0.5 * min(y1 - y0, oy1 - oy0):
                continue
            osz = o.get("font_size")
            # a wrapped line and a different-size label must not merge: two
            # 68 px lines at a 77 px pitch overlap vertically, and a small
            # mono tag next to a big serif word is a different subject
            if size and osz and (osz > 1.45 * size or size > 1.45 * osz):
                continue
            gap = max(ox0 - x1, x0 - ox1)
            # a word gap is a fraction of the glyph height; kerning may go a
            # little negative, a tracked label (letter-spacing) stays under
            # one glyph height, and a large negative gap means two stacked
            # plates crossing — different subjects, never one line
            min_h = min(y1 - y0, oy1 - oy0)
            if not (-0.25 * min_h <= gap <= 1.0 * min_h):
                continue
            x0, x1 = min(x0, ox0), max(x1, ox1)
            y0, y1 = min(y0, oy0), max(y1, oy1)
            used[j] = True
        out.append(
            {
                "text": r["text"],
                "bbox": (x0, y0, x1, y1),
                "font_size": size,
                "cap_px": r.get("cap_px"),
            }
        )
    return out


def main():
    ap = argparse.ArgumentParser(description="motion-engine geometry gate")
    ap.add_argument(
        "--root", default=None, help="project folder (default: cwd or qc/..)"
    )
    ap.add_argument(
        "--samples", type=int, default=None, help="sample frames (default 9)"
    )
    ap.add_argument(
        "--report", action="store_true", help="print findings, always exit 0"
    )
    ap.add_argument("--duration", type=float, default=None, help="override DUR")
    ap.add_argument(
        "--deco",
        default=os.environ.get("BITS_DECO", ""),
        help="comma-separated strings that may bleed past the portrait box",
    )
    a = ap.parse_args()

    try:
        probe = load_probe(a.root, duration=a.duration)
    except ProbeError as e:
        sys.exit(str(e))

    W, H = probe.W, probe.H
    if not W or not H:
        sys.exit(
            "could not determine frame size — set W/H in render.py or pass --duration"
        )
    samples = a.samples or int(os.environ.get("QC_SAMPLES", 9))
    total = probe.duration or 0
    if not total:
        sys.exit("duration unknown — set DUR in render.py or pass --duration")
    deco = {s.strip().casefold() for s in a.deco.split(",") if s.strip()}
    PORTRAIT = H > W
    short = min(W, H)
    box = band_box(W, H)

    findings = []
    for i in range(1, samples + 1):
        t = (i / (samples + 1)) * total
        try:
            _, records = probe.render(t, capture=True)
        except ProbeError as e:
            findings.append(f"t={t:.1f}s render failed: {e}")
            continue
        boxes = glyph_join(records)
        for b in boxes:
            x0, y0, x1, y1 = b["bbox"]
            label = b["text"]
            norm = label.casefold()
            is_deco = any(d in norm for d in deco)
            # 1) 4% edge — everything, deco included
            if (
                x0 < W * SAFE["edge"]
                or x1 > W * (1 - SAFE["edge"])
                or y0 < H * SAFE["edge"]
                or y1 > H * (1 - SAFE["edge"])
            ):
                findings.append(
                    f't={t:.1f}s safe-area: "{label}" box ({x0:.0f},{y0:.0f})..({x1:.0f},{y1:.0f})'
                )
            if is_deco:
                continue
            # 2) portrait content box + rail + read line
            if PORTRAIT:
                over = []
                if y0 < box["y0"] - EPS:
                    over.append(f"top 13% (y {box['y0']})")
                if y1 > box["y1"] + EPS:
                    over.append(f"bottom 20% (y {box['y1']})")
                if x0 < box["x0"] - EPS:
                    over.append(f"left 5% (x {box['x0']})")
                if x1 > box["x1"] + EPS:
                    over.append(f"right 5% (x {box['x1']})")
                if over:
                    findings.append(
                        f't={t:.1f}s safe-box: "{label}" crosses {", ".join(over)} of the portrait box'
                    )
                if y1 > box["rail_y"] and x1 > box["rail_x1"] + EPS:
                    findings.append(
                        f't={t:.1f}s action-rail: "{label}" right edge {x1:.0f} passes x {box["rail_x1"]} '
                        f"below y {box['rail_y']} (like/comment/share sit there)"
                    )
                # per-line: a string drawn as its own call must respect the read line
                if y1 > box["read_y1"] + EPS and (y1 - y0) <= 0.06 * H:
                    findings.append(
                        f't={t:.1f}s read-band: "{label}" bottom {y1:.0f} is below the '
                        f"28% read line ({box['read_y1']})"
                    )
            else:
                if (
                    y0 < H * SAFE["readEdge"]
                    or y1 > H * (1 - SAFE["readEdge"])
                    or x0 < W * SAFE["readEdge"]
                    or x1 > W * (1 - SAFE["readEdge"])
                ):
                    findings.append(
                        f't={t:.1f}s title-safe: "{label}" is outside the '
                        f"{int(SAFE['readEdge'] * 100)}% title-safe box"
                    )
            # 3) cap height — measured from the face, not assumed 0.72
            # hairline labels (<= 2% of the short side) are metadata: a plate
            # tag, a source line. The read-band check guards sentences.
            cap_px = b.get("cap_px")
            fsize = b.get("font_size")
            if cap_px and fsize and fsize >= short * 0.02:
                need = 0.025
                if fsize >= 1.6 * short * 0.04 / 0.72:
                    need = 0.04
                if cap_px < short * need:
                    findings.append(
                        f't={t:.1f}s cap-height: "{label}" cap {cap_px:.0f}px < '
                        f"{short * need:.0f}px ({need * 100:.1f}% of {short})"
                    )

        # 4) collision, excluding identical boxes (a deliberate re-draw)
        for i2 in range(len(boxes)):
            for j in range(i2 + 1, len(boxes)):
                A, B = boxes[i2], boxes[j]
                if A["bbox"] == B["bbox"]:
                    continue
                c = cover(A["bbox"], B["bbox"])
                if c > 0.02:
                    findings.append(
                        f't={t:.1f}s collision: "{A["text"]}" / "{B["text"]}" cover {c * 100:.0f}%'
                    )

    uniq = list(dict.fromkeys(findings))
    head = (
        f"geometry gate: {samples} samples, entry {probe.fn.__name__} ({probe.unit}), "
        f"{W:.0f}x{H:.0f} ({'portrait' if PORTRAIT else 'landscape'}), edge {SAFE['edge']}"
        + (
            f", portrait box x {box['x0']}..{box['x1']} y {box['y0']}..{box['y1']}, "
            f"read line {box['read_y1']}, rail x {box['rail_x1']} below y {box['rail_y']}"
            if PORTRAIT
            else f", title-safe {SAFE['readEdge']}"
        )
    )
    print(head)
    if uniq:
        print("\n".join(uniq))
        if not a.report:
            sys.exit(1)
        print("(--report: findings printed, exit 0)")
    else:
        print("geometry gate OK")


if __name__ == "__main__":
    main()
