# Craft — curves, transitions, and the review flags (PIL + skia engine)

Read this before scene code, and again when a transition looks wrong.

Adapted from the same sources as the other BITS skills' `CRAFT.md` —
`Tarquished/motioner` (MIT, © 2026 Motioner contributors), written for 60 fps
and a music-led edit. This workflow runs at **30 fps** and is
**voiceover-led**, so frame figures are halved and every beat reference is a
spoken word from `audio/words.json`. The engine differences from the Remotion
and HyperFrames versions: no DOM, no GSAP — easing is a Python function of
`t`, and every drawn frame goes through PIL text + skia shapes
(`RENDER.md` §5).

## 1. Curves by role

Pick the curve by what the move *is*, not by how it feels in the moment. In
this engine a "curve" is a Python easing function applied to progress
`u ∈ [0, 1]`:

| Role | easing (`u` is progress) | Note |
|---|---|---|
| Something arrives | `1 - (1 - u) ** 3` | fast start, long settle — the default entrance |
| Object travels A to B, camera move | symmetric ease-in-out `u<0.5 ? 4u³ : 1-((-2u+2)³)/2` | no velocity break at the ends |
| Morph carrier, shared element | `1 + 2.7*(u-1)**3 + 1.7*(u-1)**2` softened in | decisive middle, gentle landing |
| Whip, zoom-through | `u*u*(3 - 2*u)` with a hard cut in/out | violent middle |
| Exit that leaves the frame | `u ** 2` (accelerate away) | only when it really leaves |
| Wind-up before a big move | a small opposite move first | 5–10% of the distance |
| Idle drift | `sin(2πft)` **shaped** (`sin²` near handoffs) | see §2 |

The formulas are `RENDER.md` §5's set — the same ones across projects. Never
`u` alone (constant speed) for visible motion except deliberate drifts and
rotation loops. Never scale a UI-like element from 0: start at 0.6–0.85 with
alpha, or the pop reads as a glitch.

## 2. Velocity continuity — the cause of "choppy"

The eye sees acceleration, not position. At 30 fps a velocity break is
**twice as visible** as at 60: each frame is a bigger step.

- **Passing through a key:** don't chain two eased segments (each eases to
  zero at the key). Compute the move from one window `prog(t, t0, d)` through
  the keys, and mark real stops explicitly.
- **One curve per gesture.** Never splice a fast part and a slow part.
- **Start from rest.** Check a curve by listing its per-frame distance for the
  real move length, not by eye: over a 15-frame, 700 px move,
  `easeOutCubic` travels roughly 3, 9, 17, 28, 40 px per frame — while a
  steep ease travels 16, 64, 140 px/frame and reads as a teleport.
- **Idle motion meets a handoff at zero speed.** A bob drawn with `sin` is at
  full speed crossing zero — shape it (`sin²`) or fade its amplitude out
  before another move picks the object up.
- **Do not round positions to integer pixels** during motion; PIL rounds
  coordinates itself (that is why shapes go through skia, `RENDER.md` §5), so
  a PIL-drawn slow drift can sit still for frames and the encoder reports a
  freeze.

## 3. Timing at 30 fps

Halved from the 60 fps source; starting points, then check the contact sheet.

| Action | Frames |
|---|---|
| Chip, badge pop | 5–8 |
| Card or panel entrance | 9–14 |
| Large shared-element morph | 15–20 |
| Flood, full-screen reveal | 20–25 |
| Camera push (subtle) | 30–75 |
| Stagger between siblings | 2–4 |
| Readable hold for a line | 24 + 8 per word (0.8 s + 0.25 s/word) |

Snap cuts and morph landings go on **the spoken word**, never on a music
beat: the narration leads. Take the word time from `audio/words.json` — the
one absolute-time table (`RENDER.md` §5) — not from the music and not by
counting seconds.

## 4. The carrier contract (transitions between scenes)

Every morph has a **source** (drawn by the outgoing scene), a **carrier**
(drawn only during the morph) and a **target** (drawn by the incoming
scene):

```
t   <  start        source only
start <= t < end    carrier only     (first frame = source pixels, last = target pixels)
t   >= end          target only
```

In this engine the carrier is a function of `t` you call from the scene
loop, not a DOM node — but the contract is identical:

1. **Compute the source rect from the function that draws the source**, at
   `start` — including idle wobble, camera and anticipation. A carrier that
   starts from the "design" position jumps on its first frame.
2. **The target must be pixel-identical to the carrier's last frame**: same
   rect, radius, fill, shadow and content size. Define both from one shared
   constant, never by eye.
3. **One carrier per travelling element.** A card becoming a screen while its
   title and rows move gets a carrier for the container *and* one per child;
   the container's carried content must exclude them, or the title is drawn
   twice.
4. **Stagger with a delay inside the window**, never by shifting `start`.
   A shifted start leaves the element drawn by nobody for a frame or two.
5. **Content swaps sequentially**: outgoing content ends before incoming
   begins.
6. **Geometry, not scale.** Animate rect, radius, position. Scaling a raster
   distorts corners and borders and softens text — draw the carrier at its
   real size each frame.
7. **One curve for the whole group**, so the handoff reads as a single move.
8. **The rest of the incoming scene arrives around or after the carrier**,
   staggered outward. Never already sitting behind it.
9. **Only the carrier moves at full speed.** Everything else has left or
   converged.
10. **Carried content stays live.** Render it with the *current* `t`, not
    `start`. A frozen snapshot stops moving for the whole morph and then
    teleports on the last frame.
11. **Match every property at both handoff frames**: rect, radius, fill,
    border, shadow, glow, decorations, and motion.
12. **Things outside the carrier leave with an animation**, faded over 4–6
    frames around the start. They never vanish on the handoff frame.

## 5. Choosing the recipe

Pick from what the two scenes share, and vary recipes across the film.

| Scenes share… | Recipe |
|---|---|
| a container that grows, shrinks or moves | shared-element morph (one carrier, plus one per child) |
| many small objects that become one | converge: satellites fly on arcs under a hero carrier |
| a coloured element whose colour can become the next background | flood or iris from that element, same colour |
| two different shapes | path morph (interpolated polygons through skia) |
| a word and a word with a common chunk | letter morph, travel mode |
| two lines with nothing in common | text roll — out, then in |
| a point of interest inside the scene | zoom-through until its fill is the next scene |
| a continuous world | whip-pan along one strip with directional blur |
| an action (tap, drop, burst) | action-driven reveal |
| nothing | an intentional **cut on the word**, with a sound — better than a fake morph |

Default windows at 30 fps: container morph 15–20 frames, converge 18–24,
flood 20–25, path morph 15–20, letter roll 18–23, whip 7–9, zoom-through
10–15.

## 6. Review flags

Render a draft, cut a contact sheet (`RENDER.md` §7), and look for these. The
names are shared with the other BITS skills; detection here is manual, from
consecutive frames — plus two shipped detectors.

| Flag | Means | Usual cause |
|---|---|---|
| **POP** | one frame changes far more than its neighbours | a snap, a mismatched layer swap, an off-by-one frame index, a spliced curve |
| **STUTTER** | a frame repeats while its neighbours move | a hold mid-travel, PIL-rounded positions, `work/frames` missing a frame |
| **HITCH** | speed collapses for 1–2 frames then resumes | chained eases passing through a key |
| **FLASH** | brightness spikes and returns | an unintended white or black frame, a layer missing for one frame |
| **BLANK** | a nearly uniform frame | nothing on screen: a gap between two scenes |
| **COLORJUMP** | mean colour jumps in one frame | an unmotivated hue switch |
| **GHOST** | a region loses detail while barely moving | double exposure, a crossfade, ghost text |
| **MUDDY** | contrast sags mid-window below both ends | carrier colour close to the background |
| **SOFT** | settled frames after are less sharp than before | an upscaled raster, leftover blur |
| **HANDOFF-JUMP** | a small region jumps on the morph's first or last frame | frozen carrier content, a shadow that differs, an element that vanished |
| **TELEPORT** | a small region changes in one frame | an object jump; also legitimate glyph pops — zoom in and decide |
| **JERK** | a still region goes to full speed in one frame | a move without ease-in on something already visible |

Expected, not defects: COLORJUMP on the middle frames of a deliberate flood;
one POP at a push-through swap whose colour already matches; BLANK on the
first frames of a film that opens before its seed appears.

Shipped detectors: `qc/cek.py output/<slug>.mp4` catches **FLASH**/BLANK
(`blackdetect d=0.5 pix_th=0.02`) and **STUTTER** (`freezedetect n=0 d=1.0`)
from the finished file; `qc/frame_probe.py --root .` renders any second back
through the project's own code when you need a zoomed crop of a suspect
handoff. **COLORJUMP, GHOST, HANDOFF-JUMP, TELEPORT, JERK, MUDDY, SOFT** need
a strip of consecutive frames at each cut — `ffmpeg -ss <t> -frames:v 30` —
and zoomed crops of the object, not the full frame. Say in the delivery
message which you checked and which you did not; a gate that silently reports
"clean" without looking is worse than no gate.

## 7. Where this fits the workflow

- Stage 5 (timeline): decide the handoffs and their windows here; a morph is a
  timeline decision, not a scene detail.
- Stage 6 (build): the carrier contract governs the scene code.
- Stage 7 (QC): the flags are advisory. Read them, write a verdict per
  boundary (`name (frames): GOOD/WEAK/BROKEN — what you saw, cause, fix`),
  and fix what is BROKEN.

Nothing here overrides the hard requirements in `RENDER.md` §7.
