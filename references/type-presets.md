# Type presets — eight registers, not a locked catalogue

Eight starting points for choosing typography from the **topic**, not from habit.
No font is installed on the machine: every family is downloaded from Google Fonts
into the project's `assets/fonts/` and referenced by path (`RENDER.md` §1). The
table names proven families; a family that fits the topic better is **always
valid** — say why in one sentence.

Why a table instead of three free columns: the old scaffold shipped one pairing
(Inter + JetBrains Mono) and every topic got it, because keeping the default is
the cheapest path. A list of options does not change behaviour; a required choice
with a reason does. This data is identical to the other three BITS skills
(`qc/type-presets.json`).

## How to use it

1. Read the topic's register first (news? history? numbers? systems?).
2. Pick a row and write its key in `render.py`: `TYPE_PRESET = "editorial"`.
   A family outside the table is valid: `TYPE_PRESET = "custom"` plus
   `TYPE_CUSTOM = {"display": "...", "meta": "...", "accent": "..."}`.
3. Take three roles: **display** (headline/number), **meta** (label, unit,
   credit), **accent** (handwriting/highlight) — accent is optional.
4. Check `capRatio` before locking sizes: the font size that hits a target cap
   height differs per family (4% / 2.5% of the short side, `GUIDE.md` §2).
   `size = target_cap_px / capRatio`.
5. Run `python3 qc/type_gate.py` — it fails when `TYPE_PRESET` is empty or
   unknown, one family holds two roles, a family does not resolve (not
   referenced in `render.py` / not present in `assets/fonts/`), or the `capRatio`
   data is malformed. `custom` is checked too.
6. Name the preset and the reason in the delivery message. One video, one
   register.

## The eight registers

| Preset | Fits | Display | Meta | Accent | capRatio (D / M / A) |
|---|---|---|---|---|---|
| `playful-rounded` | a light topic: food, habits, kids, everyday science | Fredoka 600 | JetBrains Mono 500 | Caveat 700 | 0.71 / 0.73 / 0.66 |
| `playful-bold` | energetic but warm: fitness, productivity, how-to | Quicksand 700 | Nunito 700 | Patrick Hand 400 | 0.70 / 0.71 / 0.68 |
| `poster-display` | culture, music, opinion — the headline is the design | Shrikhand 400 | Poppins 600 | Caveat 700 | 0.70 / 0.70 / 0.66 |
| `editorial` | essay, history, analysis — the voice is written | Fraunces 700 | JetBrains Mono 500 | Caveat 700 | 0.70 / 0.73 / 0.66 |
| `archival` | financial, legal, documents, archives | Libre Caslon Text 700 | Space Mono 700 | Kalam 700 | 0.68 / 0.71 / 0.68 |
| `kinetic-impact` | statistics, records, hooks, sports — the number is the argument | Anton 400 | JetBrains Mono 500 | Caveat 700 | 0.73 / 0.73 / 0.66 |
| `technical` | systems, code, data, infrastructure | Space Grotesk 700 | IBM Plex Mono 500 | Kalam 700 | 0.72 / 0.72 / 0.68 |
| `handwritten` | first-person, diary, reflective | Caveat 700 | Nunito 600 | Indie Flower 400 | 0.66 / 0.71 / 0.68 |

## Limits of freedom

What may not be broken is not the family name, but three things:

- **Cap height**, not font size: 4% (primary) and 2.5% (supporting) of the short
  side of the frame.
- **Three roles may not share one family** unless designed that way (e.g. one
  grotesk in three weights) — and that is a stated decision, not an oversight.
- **Real fonts through code**, never text drawn by an image generator.
