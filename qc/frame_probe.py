#!/usr/bin/env python3
"""
Shared loader and text-capture hook for the shipped motion QC gates
(`qc/sync_gate.py`, `qc/geometry_gate.py`).

The gates judge the film the project actually draws, so they render frames
through the project's own `render.py` — not through a copy of its timing, and
not through pre-rendered PNGs (which cannot say which text was drawn).

Entry point resolution, first match that renders a frame:

  1. `$BITS_FRAME_FN` (and `$BITS_FRAME_UNIT=time|index`) when set
  2. `frame_at(t)`                                             -> time
  3. `render_frame(t)` / `frame(t)` / `render(t)` with a time parameter
  4. `frame(i)` / `render_frame(i)`                            -> frame index
  5. `render_frame(i, total, dur)`                             -> frame index

Parameter names decide: `t`, `time`, `sec`, `seconds` mean seconds; `i`, `fi`,
`f`, `n`, `idx`, `frame` mean frame index (and `i / FPS` in the body confirms
it). New projects can keep any of those names. A project makes itself
import-safe by keeping its render loop under `if __name__ == "__main__":`; when
`main()` would otherwise build globals, expose a zero-argument `setup()`, which
is called once before the first frame.

Text capture: every `ImageDraw.ImageDraw.text` call made during a captured
frame is recorded with its string, ink box (`textbbox`), font size, cap height
(`font.getbbox("H")`) and fill. That is the same hook the RENDER.md §7 sync and
geometry recipes describe, shipped once so each gate does not reimplement it.
"""

from __future__ import annotations

import importlib.util
import inspect
import json
import os
import re
import sys
from pathlib import Path

from PIL import Image, ImageColor, ImageDraw

TIME_PARAMS = {"t", "time", "sec", "secs", "second", "seconds", "tm"}
INDEX_PARAMS = {
    "i",
    "fi",
    "f",
    "n",
    "idx",
    "index",
    "frame",
    "fi_",
    "frame_idx",
    "frame_index",
    "frame_num",
    "frame_no",
    "fr",
    "k",
}
CANDIDATES = (
    "frame_at",
    "render_frame",
    "frame",
    "render",
    "frame_img",
    "draw_frame",
    "render_rgb",
    "frame_image",
    "render_t",
    "draw",
)


class ProbeError(RuntimeError):
    """The project could not be loaded or did not produce a frame."""


def norm_text(s):
    """Collapse whitespace and casefold so a drawn string and a case entry
    compare equal (display case vs script case, double spaces)."""
    return " ".join(str(s).split()).casefold()


def resolve_root(explicit=None):
    """`--root`, or the current directory, or the folder above qc/."""
    if explicit:
        root = Path(explicit).expanduser().resolve()
        if not (root / "render.py").exists():
            raise ProbeError(f"{root} has no render.py")
        return root
    cwd = Path.cwd()
    if (cwd / "render.py").exists():
        return cwd
    here = Path(__file__).resolve().parent.parent
    if (here / "render.py").exists():
        return here
    raise ProbeError(
        "no render.py here. Run from the project root (python3 qc/sync_gate.py), "
        "or pass --root <project>."
    )


def _number(mod, names):
    for name in names:
        v = getattr(mod, name, None)
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            return float(v)
    return None


def _signature(fn):
    try:
        sig = inspect.signature(fn)
    except (TypeError, ValueError):
        return None, []
    pos = [
        p
        for p in sig.parameters.values()
        if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)
    ]
    return sig, pos


def _required_count(pos):
    return sum(1 for p in pos if p.default is inspect.Parameter.empty)


def _unit_for(name, fn, first):
    """time or index, from the name, the first parameter, then the body."""
    if name == "frame_at":
        return "time"
    if first in TIME_PARAMS:
        return "time"
    if first in INDEX_PARAMS:
        return "index"
    try:
        src = inspect.getsource(fn)
    except (OSError, TypeError):
        src = ""
    if first:
        if re.search(rf"\b{re.escape(first)}\b\s*/\s*(?:float\(\s*)?(?:FPS|fps)", src):
            return "index"
        if re.search(rf"\b{re.escape(first)}\b\s*\*\s*(?:FPS|fps)", src):
            return "time"
    if name in ("render", "render_t", "draw"):
        return "time"
    return "index"


def _looks_like_frame(value):
    if value is None:
        return False
    if hasattr(value, "size") and hasattr(value, "convert"):
        return True
    try:
        import numpy as np

        return isinstance(value, np.ndarray) and value.ndim in (2, 3)
    except ImportError:
        return False


# --- capture hook ------------------------------------------------------------
_CAPTURE = []
_INSTALLED = False
_ORIG_TEXT = ImageDraw.ImageDraw.text


def _fill_visible(fill):
    if isinstance(fill, (tuple, list)) and len(fill) == 4:
        return fill[3] > 12  # > ~5% of 255; an alpha-0 call draws nothing
    return True


def _make_record(draw, xy, text, args, kwargs):
    s = str(text)
    if not s.strip():
        return None
    # ImageDraw.text(self, xy, text, fill=None, font=None, anchor=None, ...)
    fill = kwargs.get("fill", args[0] if len(args) >= 1 else None)
    font = kwargs.get("font", args[1] if len(args) >= 2 else None)
    anchor = kwargs.get("anchor", args[2] if len(args) >= 3 else None)
    if not _fill_visible(fill):
        return None
    bb = None
    try:
        bb_kw = {
            k: kwargs[k]
            for k in (
                "font",
                "anchor",
                "spacing",
                "align",
                "direction",
                "features",
                "language",
                "stroke_width",
            )
            if k in kwargs
        }
        if font is not None and "font" not in bb_kw:
            bb_kw["font"] = font
        if anchor is not None and "anchor" not in bb_kw:
            bb_kw["anchor"] = anchor
        b = draw.textbbox(xy, s, **bb_kw)
        bb = tuple(round(float(v), 2) for v in b)
    except Exception:
        bb = None
    cap_px = None
    fsize = None
    if font is not None:
        fsize = getattr(font, "size", None)
        try:
            cb = font.getbbox("H")
            cap_px = float(cb[3] - cb[1])
        except Exception:
            cap_px = None
    img = getattr(draw, "_image", None)
    canvas = tuple(img.size) if img is not None and hasattr(img, "size") else None
    return {
        "text": s,
        "bbox": bb,
        "font_size": float(fsize) if fsize is not None else None,
        "cap_px": cap_px,
        "fill": fill,
        "anchor": anchor,
        "canvas": canvas,
    }


def _install_capture():
    global _INSTALLED
    if _INSTALLED:
        return

    def patched(self, xy, text, *args, **kwargs):
        try:
            rec = _make_record(self, xy, text, args, kwargs)
            if rec is not None:
                _CAPTURE.append(rec)
        except Exception:
            # capture must never break the project's own render
            pass
        return _ORIG_TEXT(self, xy, text, *args, **kwargs)

    ImageDraw.ImageDraw.text = patched
    _INSTALLED = True


def make_frame_rgb(value):
    """Return an HxWx3 uint8 array from a PIL Image or numpy array, or None."""
    try:
        import numpy as np
    except ImportError:
        return None
    if hasattr(value, "convert"):
        try:
            return np.asarray(value.convert("RGB"))
        except Exception:
            return None
    if isinstance(value, np.ndarray):
        if value.ndim == 2:
            return np.stack([value] * 3, axis=-1).astype(np.uint8)
        if value.ndim == 3 and value.shape[2] >= 3:
            return value[..., :3].astype(np.uint8)
    return None


def parse_color(fill):
    """(r, g, b, a) 0..255 from a PIL fill value, or None."""
    if fill is None:
        return None
    if isinstance(fill, str):
        try:
            fill = ImageColor.getrgb(fill)
        except ValueError:
            return None
    if isinstance(fill, (tuple, list)) and len(fill) in (3, 4):
        try:
            vals = [float(v) for v in fill]
        except (TypeError, ValueError):
            return None
        if len(vals) == 3:
            vals.append(255.0)
        return tuple(max(0.0, min(255.0, v)) for v in vals)
    return None


class FrameProbe:
    def __init__(self, root, duration=None, fn_name=None, unit=None):
        self.root = Path(root).resolve()
        self.duration = float(duration) if duration else None
        self.fn_name = fn_name or os.environ.get("BITS_FRAME_FN") or None
        self.unit_override = unit or os.environ.get("BITS_FRAME_UNIT") or None
        if self.unit_override and self.unit_override not in ("time", "index"):
            raise ProbeError("BITS_FRAME_UNIT must be 'time' or 'index'")
        self.module = None
        self.fn = None
        self.unit = None
        self.fps = 30.0
        self.total_frames = None
        self.W = None
        self.H = None
        self._errors = []
        self._load()

    def _load(self):
        render_py = self.root / "render.py"
        if not render_py.exists():
            raise ProbeError(f"missing {render_py}")
        source = render_py.read_text(errors="replace")
        if not re.search(r"if\s+__name__\s*==\s*['\"]__main__['\"]", source):
            raise ProbeError(
                "render.py has no `if __name__ == '__main__':` guard, so importing it "
                "would run the render. Wrap the render loop and expose frame_at(t) "
                "or render_frame(t)."
            )

        os.chdir(self.root)
        if str(self.root) not in sys.path:
            sys.path.insert(0, str(self.root))
        name = f"_bits_render_project_{os.getpid()}"
        spec = importlib.util.spec_from_file_location(name, str(render_py))
        if spec is None or spec.loader is None:
            raise ProbeError("could not load render.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        try:
            spec.loader.exec_module(mod)
        except Exception as e:
            raise ProbeError(
                f"importing render.py failed: {type(e).__name__}: {e}"
            ) from e
        self.module = mod

        # Setup chain: render.py's own setup(), then anything the operator lists
        # in BITS_FRAME_SETUP (comma-separated zero-argument callables, in
        # order) — for projects whose main() builds globals the frames need.
        # `setup` is optional; a name listed in BITS_FRAME_SETUP is required.
        # ordered, not a set: setup helpers run in the order the operator lists
        env_list = [
            s.strip()
            for s in os.environ.get("BITS_FRAME_SETUP", "").split(",")
            if s.strip()
        ]
        setups = ["setup"] + [s for s in env_list if s != "setup"]
        for fname in setups:
            fn = getattr(mod, fname, None)
            if not callable(fn):
                if fname in env_list:
                    raise ProbeError(
                        f"{fname} is not a callable in render.py (from BITS_FRAME_SETUP)"
                    )
                continue
            sig, pos = _signature(fn)
            if sig is not None and _required_count(pos) > 0:
                raise ProbeError(
                    f"{fname} takes arguments; setup functions must be zero-argument"
                )
            try:
                fn()
            except Exception as e:
                raise ProbeError(
                    f"render.py {fname}() failed: {type(e).__name__}: {e}"
                ) from e

        self.fps = _number(mod, ("FPS", "fps")) or 30.0
        self.duration = self.duration or _number(
            mod, ("DUR", "DURATION", "TOTAL_DURATION", "DURATION_SEC", "LENGTH")
        )
        frames = _number(mod, ("NFRAMES", "N_FRAMES", "TOTAL_FRAMES", "FRAMES", "NF"))
        if self.duration is None and frames:
            self.duration = frames / self.fps
        if frames is None and self.duration is not None:
            frames = round(self.duration * self.fps)

        # Resolve the entry point by rendering one early frame.
        names = [self.fn_name] if self.fn_name else list(CANDIDATES)
        test_t = 0.5
        if self.duration is not None:
            test_t = min(test_t, max(0.0, self.duration - 0.05))
        for cand in names:
            fn = getattr(mod, cand, None)
            if not callable(fn) or cand.startswith("_"):
                if self.fn_name:
                    self._errors.append(f"{cand}: not a callable in render.py")
                continue
            sig, pos = _signature(fn)
            if sig is None or not pos:
                continue
            req = _required_count(pos)
            if req > 3:
                self._errors.append(
                    f"{cand}: needs {req} arguments; expected 1–3 (time or frame index)"
                )
                continue
            first = pos[0].name
            unit = self.unit_override or _unit_for(cand, fn, first)
            inv = _Invoker(self, fn, sig, pos, unit)
            try:
                value = inv.call(test_t)
            except Exception as e:
                self._errors.append(f"{cand}: {type(e).__name__}: {e}")
                continue
            if not _looks_like_frame(value):
                self._errors.append(
                    f"{cand}: returned {type(value).__name__}, not a frame image"
                )
                continue
            self.fn = fn
            self._sig = sig
            self._pos = pos
            self.unit = unit
            # Width/height: module constants first, then the test frame.
            self.W = _number(mod, ("W", "WIDTH"))
            self.H = _number(mod, ("H", "HEIGHT"))
            if self.W is None or self.H is None:
                if hasattr(value, "size") and isinstance(value.size, tuple):
                    self.W, self.H = value.size
                else:
                    try:
                        self.H, self.W = value.shape[0], value.shape[1]
                    except Exception:
                        pass
            self.total_frames = (
                int(round(frames))
                if frames
                else (int(round(self.duration * self.fps)) if self.duration else None)
            )
            if self.duration is None and self.total_frames:
                self.duration = self.total_frames / self.fps
            return

        detail = "\n    ".join(self._errors) if self._errors else "no candidate found"
        helpers = sorted(
            n
            for n, v in vars(mod).items()
            if callable(v)
            and not n.startswith("_")
            and n not in CANDIDATES
            and getattr(v, "__module__", None) == mod.__name__
            and (_signature(v)[0] is None or _required_count(_signature(v)[1]) == 0)
        )
        raise ProbeError(
            "no frame entry point resolved in render.py.\n    Tried: "
            + ", ".join(names)
            + "\n    "
            + detail
            + "\n    Expose frame_at(t) or render_frame(t) returning a PIL.Image, and put"
            "\n    globals that main() builds in a zero-argument setup()."
            + (
                "\n    Zero-argument helpers in this render.py that may build them: "
                + ", ".join(helpers[:12])
                + '\n    (run them in order with BITS_FRAME_SETUP="<name>,<name>"; a helper that'
                "\n    only assigns a module global needs a setup() wrapper in render.py)"
                if helpers
                else ""
            )
        )

    def render(self, t, capture=False):
        """Render one video second. Returns (frame, captured_records)."""
        if self.fn is None:
            raise ProbeError("probe has no entry point")
        if capture:
            _CAPTURE.clear()
            _install_capture()
        inv = _Invoker(self, self.fn, self._sig, self._pos, self.unit)
        try:
            value = inv.call(t)
        except Exception as e:
            raise ProbeError(
                f"render at t={t:.3f}s failed: {type(e).__name__}: {e}\n"
                "    If main() builds globals the frame needs, expose setup() in render.py."
            ) from e
        records = list(_CAPTURE) if capture else []
        return value, records


class _Invoker:
    def __init__(self, probe, fn, sig, pos, unit):
        self.probe = probe
        self.fn = fn
        self.sig = sig
        self.pos = pos
        self.unit = unit

    def call(self, t):
        p = self.probe
        if self.unit == "time":
            val = float(t)
        else:
            val = int(round(float(t) * p.fps))
        req = _required_count(self.pos)
        if req <= 1 and self.pos:
            return self.fn(val)
        # render_frame(i, total, dur) and friends
        args = [val]

        def second_for(param):
            nm = param.name.lower()
            if any(w in nm for w in ("dur", "sec", "len")) or nm in ("d",):
                if p.duration is None:
                    raise ProbeError(
                        "duration unknown: set DUR in render.py or pass --duration"
                    )
                return p.duration
            if p.total_frames is None:
                raise ProbeError(
                    "frame count unknown: set NFRAMES/FRAMES in render.py or pass --duration"
                )
            return p.total_frames

        for param in self.pos[1:req]:
            args.append(second_for(param))
        return self.fn(*args)


def load_probe(root=None, duration=None, fn_name=None, unit=None):
    root = resolve_root(root)
    return FrameProbe(root, duration=duration, fn_name=fn_name, unit=unit)


def load_words(root):
    """Read audio/words.json from the project; raises with the expected path."""
    p = Path(root) / "audio" / "words.json"
    if not p.exists():
        raise ProbeError(f"missing {p.relative_to(Path(root))}")
    try:
        data = json.loads(p.read_text())
    except Exception as e:
        raise ProbeError(f"audio/words.json is not valid JSON: {e}") from e
    if "vo_delay" not in data:
        raise ProbeError("audio/words.json has no vo_delay")
    try:
        return data, float(data["vo_delay"])
    except (TypeError, ValueError):
        raise ProbeError("audio/words.json vo_delay is not a number")


if __name__ == "__main__":
    # quick self-check: python3 qc/frame_probe.py [--root DIR]
    import argparse

    ap = argparse.ArgumentParser(
        description="resolve and describe a render.py entry point"
    )
    ap.add_argument("--root", default=None)
    ap.add_argument("--duration", type=float, default=None)
    ap.add_argument("--fn", default=None)
    ap.add_argument("--unit", choices=("time", "index"), default=None)
    a = ap.parse_args()
    try:
        pr = load_probe(a.root, duration=a.duration, fn_name=a.fn, unit=a.unit)
    except ProbeError as e:
        sys.exit(str(e))
    print(
        f"probe OK: {pr.fn.__name__} ({pr.unit}), {pr.W}x{pr.H}, {pr.fps:g} fps, "
        f"{pr.duration}s ({pr.total_frames} frames)"
    )
    _, recs = pr.render(0.5, capture=True)
    print(f"capture at 0.5s: {len(recs)} text call(s)")
    for r in recs[:8]:
        print("  ", repr(r["text"]), r["bbox"], "cap", r["cap_px"], "fill", r["fill"])
