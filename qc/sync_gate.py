#!/usr/bin/env python3
"""
The sync gate for the motion (Python/PIL) engine — RENDER.md §7.

Proves, for each keyword the film draws, that the string is on screen at its
spoken word and is not on screen before it. The window is deliberately
asymmetric: +0.10 s late is invisible, −0.15 s early is a visible defect —
same numbers as the other BITS engines (Remotion `sync-gate.mjs`,
HyperFrames `sync_gate.py`).

    python3 qc/sync_gate.py                     # run from the project root
    python3 qc/sync_gate.py --root <project>    # or point at the project
    python3 qc/sync_gate.py --report            # findings never fail

Cases: `qc/sync-cases.json` — one `{"text", "t_vo"}` entry per keyword the
film draws, `t_vo` in **voiceover seconds**. Shipped EMPTY: the gate refuses
an empty list rather than report a green run that checked nothing. Sample the
script for keyword candidates, then edit:

    [{"text": "ngantuk", "t_vo": 0.55}, {"text": "6 jam", "t_vo": 6.46}]

Matching is by time, not by spelling: `t_vo` comes from the ASR token while
`text` is what the scene code draws. The gate matches case text against the
drawn strings with normalized whitespace — a substring of a drawn string
counts (a word inside a sentence), and case-insensitively (display case vs
script case). ASR spelling is kept as-is, so don't type the ASR form here.

ASR times are voiceover time; the renderer draws on video time. `vo_delay`
from `audio/words.json` is added once, here — never per scene.

The frame is whatever `render.py` renders; resolution and entry point are
resolved by `frame_probe.py`. `BITS_FRAME_SETUP="init_globals,build_assets"`
runs render.py helpers first when main() builds globals the frames need.
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    from frame_probe import ProbeError, load_probe, load_words, norm_text, resolve_root
except ImportError:  # running from another cwd without qc/ on the path
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from frame_probe import ProbeError, load_probe, load_words, norm_text, resolve_root

ROOT_ARG = None
REPORT = False


def fail(msg):
    sys.exit(msg)


def visible_at(probe, t, case_norm):
    """(visible, evidence): does any drawn string at second t match the case?"""
    _, records = probe.render(t, capture=True)
    for rec in records:
        drawn = norm_text(rec["text"])
        if case_norm in drawn or drawn in case_norm:
            fill = rec.get("fill")
            # alpha < 13 (~5%) draws nothing the viewer can see
            if isinstance(fill, (tuple, list)) and len(fill) == 4 and fill[3] < 13:
                continue
            return True, drawn
    return False, None


def main():
    global ROOT_ARG, REPORT
    ap = argparse.ArgumentParser(description="motion-engine sync gate")
    ap.add_argument(
        "--root", default=None, help="project folder (default: cwd or qc/..)"
    )
    ap.add_argument(
        "--report", action="store_true", help="print findings, always exit 0"
    )
    ap.add_argument("--duration", type=float, default=None, help="override DUR")
    a = ap.parse_args()
    REPORT = a.report
    ROOT_ARG = a.root

    try:
        root = resolve_root(a.root)
    except ProbeError as e:
        fail(str(e))
    cases_path = root / "qc" / "sync-cases.json"
    if not cases_path.exists():
        fail("missing qc/sync-cases.json in the project — copy it from the skill's qc/")
    try:
        cases = json.loads(cases_path.read_text())
    except Exception as e:
        fail(f"{cases_path.name} is not valid JSON: {e}")

    if not cases:
        fail(
            "sync gate checked nothing: qc/sync-cases.json is empty. One entry per "
            "keyword the film draws:\n"
            '    [{"text": "<on-screen text>", "t_vo": <seconds into the voiceover>}]'
        )
    bad = [
        c
        for c in cases
        if not isinstance(c, dict) or "text" not in c or "t_vo" not in c
    ]
    if bad:
        fail(f"sync-cases entries need text + t_vo: {bad[:3]}")

    try:
        probe = load_probe(root, duration=a.duration)
    except ProbeError as e:
        fail(str(e))
    try:
        _, vo_delay = load_words(probe.root)
    except ProbeError as e:
        fail(str(e))

    findings = []
    for case in cases:
        t_vo = float(case["t_vo"])
        t = vo_delay + t_vo
        case_norm = norm_text(case["text"])
        late, drawn = visible_at(probe, t + 0.10, case_norm)
        if not late:
            findings.append(
                f'missing or late: "{case["text"]}" @ video {t:.2f}s '
                f"(t_vo {t_vo:.2f} + vo_delay {vo_delay:.2f})"
            )
        if (
            late
            and case_norm not in norm_text(drawn)
            and norm_text(drawn) not in case_norm
        ):
            findings.append(f"internal: matched via {drawn!r}")
        early, _ = visible_at(probe, max(0.0, t - 0.15), case_norm)
        if early:
            findings.append(f'appears too early: "{case["text"]}" @ video {t:.2f}s')

    head = f"sync gate: {len(cases)} cases, vo_delay {vo_delay:.2f}s, entry {probe.fn.__name__} ({probe.unit})"
    if findings:
        print(head)
        print("\n".join(findings))
        if not REPORT:
            sys.exit(1)
        print("(--report: findings printed, exit 0)")
    else:
        print(head)
        print("sync gate OK")


if __name__ == "__main__":
    main()
