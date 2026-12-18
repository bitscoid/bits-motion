# Premium 3D recipe — bits-motion (Python engine)

`bits-motion` has no WebGL/Three.js renderer: frames are drawn in Python with PIL
(text) and skia (shapes) and encoded with ffmpeg. You can still ship premium 3D-looking
beats in two ways. Pick by what the topic needs; both must stay deterministic and pass
the same sync/geometry/type gates.

## Path A — pre-rendered 3D plates (Blender, Three.js screenshot, any 3D tool)

The cleanest route to real 3D: render the 3D beat outside the skill as an image
sequence with alpha, then composite it in `render.py` like any other asset.

1. Build the 3D scene in Blender (or another 3D tool) and set
   `render.film_transparent = True` (PNG RGBA) with the output size matching the
   project (`1080×1920` or `1920×1080`). Render frames with the same fps as the film:
   ```bash
   blender -b scene.blend -o //work/plate_#### -F PNG -x 1 -s 0 -e 179 -a
   ```
   Use Eevee for speed or Cycles for path-traced realism; keep frames in `work/` (they
   are intermediates) or the final sequence in `assets/3d/` when it must be durable.
2. In `render.py`, load the plate for the current time (`t * fps`), resize only by
   integer-safe scale if the sizes match, and composite it onto the canvas with
   `Image.alpha_composite` before drawing PIL text; drive the plate time from the same
   absolute timeline table as everything else (`RENDER.md` §5). Never nudge timings
   inside the scene.
3. Keep text as PIL text on the final canvas (or cleared negative space in the plate)
   so the sync and geometry gates still see every string; do not burn essential text
   into the 3D plate.
4. Keep the same gate discipline: `qc/sync_gate.py` and `qc/geometry_gate.py` work on
   whatever `render.py` draws; the plate is just background/object paint.
5. If the plate is a loop, make its frame count a whole number of seconds so it loops
   without a jump; if a single camera move, match its start/end to the scene boundary.

### Look recipe for the 3D scene (Blender/Three.js/etc.)
- **Palette 60–30–10**: one deep neutral base, one material colour, one accent on the
  hero; low saturation outside the hero.
- **Materials**: PBR with restraint — brushed metal metalness 0.85–1.0 roughness
  0.22–0.38; polished/lacquer roughness 0.08–0.18 + clearcoat; glass transmission
  0.85–0.95, IOR 1.45–1.55; ceramic roughness 0.35–0.55; matte cloth roughness
  0.8–0.95. Bevel edges; avoid everything mirror-glossy.
- **Lighting**: studio HDRI/environment + large soft key, narrow rim behind, low fill;
  ACES Filmic tone mapping, exposure ≈ 0.95–1.15, sRGB output; one soft shadow.
- **Camera**: 35–50 mm feel (fov 32–48°), one slow dolly/orbit 4–8% per beat, ease
  `sine.inOut`/`power2.inOut`, land on the spoken word, hold to read.
- **Post**: bloom 0.15–0.35 (threshold 0.75–0.9), light DOF on the hero, vignette
  0.12–0.25, fine grain 0.02–0.04; skip effects that fight each other.
- **Composition**: hero ~45–60% of the short side, calm negative space for the text.

## Path B — pseudo-3D in skia/PIL (no external tool)

When a full 3D render is overkill, build a 2.5D/premium-looking beat directly:

- Draw an **isometric projection**: map `(x, y, z)` to
  `(sx = (x - y) * cos(30°), sy = (x + y) * sin(30°) - z)` and draw faces back to
  front with skia polygons/paths. Use three tones per object (top lightest, left mid,
  right darkest) plus a soft ground shadow (`GaussianBlur` of the silhouette, alpha
  40–70, offset down).
- **Extruded hero shapes**: draw the top face, then stacked side faces with a vertical
  gradient; bevel with rounded paths; add a rim highlight as a thin bright stroke on
  one edge.
- **Material cues**: linear/radial gradients for metal (light–dark–light bands),
  translucent fills for glass, a small bright specular ellipse and a soft reflection
  blob below the object. Avoid flat single-colour fills.
- **Lighting & grade in Python**: warm key from top-left, cool rim from right; draw a
  radial glow behind the hero (`skia` radial gradient or `ImageFilter.GaussianBlur`);
  add subtle bloom by blurring bright pixels and screen-blending; vignette with a
  radial dark overlay; film grain via seeded `numpy.random.default_rng(seed)` added at
  the end; light DOF by blurring background layers more than the hero.
- **Motion**: camera push/pan on the isometric world (scale 1.0→1.06 across the beat),
  slow parallax between layers, hero parallax/rotation; keep one slow move per beat and
  land on the spoken word. Everything is a pure function of `t`; seed all noise.
- **Text**: draw PIL text on top with the same contrast/safe-box/cap-height rules as
  every other scene; put it on the calm area of the composition, not over the hero's
  specular.

## Checklist for a premium 3D beat in bits-motion
- [ ] Real 3D plate (Path A) or isometric/2.5D construction (Path B) born from topic.
- [ ] PBR-style material cues / lighting / rim highlight; bevels and soft shadows.
- [ ] Slow single camera move or parallax; holds to read; deterministic from `t`.
- [ ] Subtle bloom/vignette/grain; no banding or cheap glow.
- [ ] Text drawn in PIL on top, safe box/contrast/cap height pass geometry gate.
- [ ] Plate frames/loop timing align with the timeline; frames contiguous; ffmpeg
      export still hits < 20 MB, loudness and `qc/cek.py` gates.
- [ ] If using Blender, the `.blend`/script and plate sequence are kept with the
      project (or noted in the delivery message) so the beat can be revised.
