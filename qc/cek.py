#!/usr/bin/env python3
"""
Checks the finished MP4, not the timeline.

    python3 qc/cek.py output/<slug>.mp4

Runs three gates a visual review cannot prove:

  1. blackdetect  - real black frames (a dark design is not black; pix_th 0.02)
  2. freezedetect - a genuinely still render (n=0 is required, not the default)
  3. loudnorm     - integrated loudness and true peak of the finished mix

Exit 0 only when all three pass. Every finding carries the number that produced
it, so the fix is a measurement and not an opinion.

Sources: bits-video-produksi: references/aturan-bersama.md §3 (loudness band;
black and frozen frames read from the exported file) plus the detector arguments
measured in the sibling skills' RENDER.md.
"""

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

BLACK_SECONDS = 0.5
BLACK_PIX_TH = 0.02
FREEZE_SECONDS = 1.0
LOUD_MIN, LOUD_MAX = -17.0, -14.0
TRUE_PEAK_MAX = -1.0


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, check=False)


def open_spans(out, start_key, length_key, end_key, total):
    """Pair every detector start with its close.

    A span still open at end of file never prints its close line, so the file
    duration stands in for the missing end. Without this an all-black clip
    reports zero findings on a non-empty result.
    """
    starts = [float(x) for x in re.findall(rf"{start_key}:\s*([\d.]+)", out)]
    ends = (
        [float(x) for x in re.findall(rf"{end_key}:\s*([\d.]+)", out)]
        if end_key
        else []
    )
    lengths = [float(x) for x in re.findall(rf"{length_key}:\s*([\d.]+)", out)]
    spans = []
    for i, s in enumerate(starts):
        if i < len(ends):
            e = ends[i]
        elif i < len(lengths):
            e = s + lengths[i]
        else:
            e = total or s
        spans.append((s, e))
    return spans


def main():
    if len(sys.argv) < 2:
        sys.exit("usage: python3 qc/cek.py output/<slug>.mp4")
    mp4 = Path(sys.argv[1])
    if not mp4.exists():
        sys.exit(f"{mp4} not found - the deliverable must exist before QC")
    if not shutil.which("ffmpeg"):
        sys.exit(
            "ffmpeg not found: this gate reads the encoded file, so it needs ffmpeg"
        )

    findings = []

    probe = run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "stream=codec_name,width,height,r_frame_rate,channels:format=duration,size",
            "-of",
            "default=nw=1",
            str(mp4),
        ]
    )
    facts = probe.stdout.strip()
    m = re.search(r"^duration=([\d.]+)$", facts, re.M)
    total = float(m.group(1)) if m else 0.0

    # Decoded frames, not the timeline: the viewer sees decoded frames too.
    det = run(
        [
            "ffmpeg",
            "-hide_banner",
            "-nostats",
            "-i",
            str(mp4),
            "-vf",
            f"blackdetect=d={BLACK_SECONDS}:pix_th={BLACK_PIX_TH},"
            f"freezedetect=n=0:d={FREEZE_SECONDS}",
            "-an",
            "-f",
            "null",
            "-",
        ]
    )
    out = det.stderr

    blacks = [
        s
        for s in open_spans(out, "black_start", "black_duration", "black_end", total)
        if s[1] - s[0] >= BLACK_SECONDS
    ]
    freezes = [
        s
        for s in open_spans(out, "freeze_start", "freeze_duration", "", total)
        if s[1] - s[0] >= FREEZE_SECONDS
    ]

    if blacks:
        findings.append(
            f"black frames: {len(blacks)} span(s) >= {BLACK_SECONDS}s "
            f"(first {blacks[0][0]:.2f}-{blacks[0][1]:.2f}s)"
        )
    if freezes:
        findings.append(
            f"frozen frames: {len(freezes)} span(s) >= {FREEZE_SECONDS}s "
            f"(first {freezes[0][0]:.2f}-{freezes[0][1]:.2f}s) - add real motion, "
            f"not grain; grain dies in H.264 quantisation"
        )

    # The finished mix, never the voice track alone.
    loud = run(
        [
            "ffmpeg",
            "-hide_banner",
            "-nostats",
            "-i",
            str(mp4),
            "-af",
            "loudnorm=print_format=json",
            "-f",
            "null",
            "-",
        ]
    )
    lufs = peak = None
    if "[Parsed_loudnorm" in loud.stderr:
        blob = loud.stderr[loud.stderr.index("{") : loud.stderr.rindex("}") + 1]
        try:
            data = json.loads(blob)
            lufs = float(data["input_i"])
            peak = float(data["input_tp"])
        except (ValueError, KeyError):
            findings.append("loudness unreadable - inspect the ffmpeg output by hand")
    else:
        findings.append(
            "no audio stream: a deliverable without sound has no loudness to pass"
        )

    if lufs is not None:
        if not (LOUD_MIN <= lufs <= LOUD_MAX):
            findings.append(
                f"loudness {lufs} LUFS outside [{LOUD_MIN}, {LOUD_MAX}] - fix audio-only: "
                f"-c:v copy -af volume=<dB> -c:a aac -b:a 192k"
            )
        if peak is not None and peak > TRUE_PEAK_MAX:
            findings.append(
                f"true peak {peak} dBTP above {TRUE_PEAK_MAX} - lower the mix"
            )

    if findings:
        print(f"FAIL {mp4}")
        for f in findings:
            print(f"  - {f}")
        print(facts)
        return 1

    print(f"OK {mp4}")
    print(f"  {lufs} LUFS, true peak {peak} dBTP, no black or frozen span")
    print(facts)
    return 0


if __name__ == "__main__":
    sys.exit(main())
