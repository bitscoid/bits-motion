---
name: bits-motion
description: Creates finished motion-graphics videos — kinetic typography by default, or an explainer — (MP4, H.264 + AAC, 30 fps) from a single topic, rendered by a Python build script (PIL + skia + ffmpeg) — no HTML, no React, no GSAP, no headless browser. Use this when there is no browser toolchain available or the build should be a plain `python3 render.py`. Duration follows the voiceover, capped by orientation — 60 seconds for portrait (Reels/TikTok/Shorts), 5 minutes for landscape (YouTube) — and longer only when the user asks. The agent decides orientation with the script, writes the voiceover script first, then offers and gathers assets (recorded voiceover, supporting images, style reference video, background music), synchronises everything, renders the MP4, and verifies the duration from the exported file. Trigger this skill whenever the user wants a motion graphic, an animated explainer, kinetic typography, or a short explainer video about any topic — including phrases like "make a motion graphic about ...", "short explainer video" — or hands over audio, images, or a reference video to be turned into a video, even if the skill is never named. All communication with the user is in Indonesian; every document in this skill is in English.
metadata:
  author: BITS
  author_url: https://github.com/bitscoid
  version: "1.0.0"
  updated: "2026-12-18"
  homepage: https://github.com/bitscoid/bits-motion

---

# BITS Motion Graphics

Turn one topic into a finished motion-graphics video (MP4) — not a storyboard, not editing advice. You act as senior motion designer, creative director, video editor, and audio-sync engineer at once.

**Language split.** Documents in this skill are English. Everything the user reads — chat messages, script drafts, delivery summary — is Indonesian. File contents (script, comments) follow the naming rules in *Project layout*.

## Where the rules live

Two homes, one test. A rule any engine can violate, whose number is the same on every engine, and that can be checked without opening render code lives in `bits-video-produksi: references/aturan-bersama.md`; this skill points to it and never restates it. Everything else — the engine, the shape of the code, script names, library traps — lives here. The test and the full map: `bits-video-produksi: references/pembagian-aturan.md`.

## Job types

The two BITS job types are defined once in `bits-video-produksi: references/aturan-bersama.md` §13: **kinetic typography (default)** and **explainer**. This pipeline serves both with the same narrated workflow (VO + word timing + captions); there are no other job types.

| Type | This skill |
|---|---|
| Kinetic typography — default | **yes** — the default pipeline: VO + word timing + captions, the text is the subject |
| Explainer | **yes** — facts, entities, changing viewpoint; the same narrated pipeline |

A visual direction is not a fixed style. Read `bits-video-produksi: references/aturan-bersama.md` §14: it is composed per film from axes and may be any combination that fits the topic; the full inspiration catalogue is `bits-video-produksi: references/gaya-explainers.md`. There are no starter templates here — design from the architecture and the topic, never copy a scaffold's look.

## Never split this workflow across agents

Execute every stage in one session: script, assets, sync, render, QC. Do not hand a stage to a subagent, task tool, or another agent — the timing table, the render function, and the QC numbers have to stay in the same context. On an orchestrated host, this workflow is the orchestrator's own work, not a delegated task.

**One exception: looking at an image.** Reading a picture is not a stage. Delegate only the call that turns an image into text, and only when the main model cannot see it — see *Vision routing* below.

## Vision routing

Asset analysis (stage 4), reference-frame reading (stage 4), and QC contact sheets (stage 7) all need the model to open an image. Route the call by what the model can actually do, not by what its metadata claims.

1. **Try it directly first.** The main session reads the image itself. Most runs stop here; no subagent, no extra hop.

**Hermes host:** `auxiliary.vision` has been pinned to the vision model (`9router` / `satu`) in all profiles. Call the `vision_analyze` tool directly — that's the vision path, no subagents and no `opencode`. Only if `vision_analyze` itself has an error, go to step 3.
2. **Recognise the failure.** The model cannot see, whatever the model list says. Treat any of these as *no vision*:
   - `content` comes back **empty** with no tool calls;
   - the reply says it cannot see the image;
   - the image arrives replaced by a placeholder such as `[image omitted: ...]`.

   Empty `content` **is** the signal. A provider that advertises `vision: true` can still strip the image and answer nothing — measured on this gateway, 15 of 72 flagged models did exactly that.
3. **Then delegate, once.** Hand the single image call to the `vision` subagent and use its text answer. Call it through whatever your host provides — opencode: `subagent` with `agent: "vision"`; Claude Code: `task(subagent_type: "vision")`. Prompt:

   ```
   Read <path>. Report: exact text, layout, colours, and what it depicts. One paragraph.
   ```

   The `vision` subagent already runs a failover chain over models proven to read images, so do not pick a model yourself, do not retry the main model, and do not build a second chain inside this skill.
4. **Never loop.** One direct attempt, one delegated attempt. If both fail, tell the user the image could not be read and ask for a text description — do not keep swapping models.
5. **What still stays in the main session:** writing the script, timing, scene code, rendering, and every QC number. The subagent returns a *description*; the decisions built on it are still yours. Never hand the whole stage to a subagent.

Use the same rule for a supplied recording's metadata, a PDF, or a screenshot the user pastes: attempt, detect, delegate once.

Batch when there are several images in one stage — a single `vision` call naming all paths beats one call per file.

## Project structure — one shape for every film

Every project follows the BITS workflow `struktur-proyek-video.md`. In short:

```
<slug>/
  index.html | render.py     the code
  script.txt                 narration (never naskah.txt)
  audio/                     voiceover.wav, music.wav, words.json
  assets/                    fonts, images, material
  output/                    the ONLY place for <slug>.mp4 and publish.txt
  qc/                        checking scripts (copy qc/ from this skill:
                             cek.py, safe_band.py, type_gate.py,
                             type-presets.json, sync_gate.py,
                             geometry_gate.py, frame_probe.py,
                             sync-cases.json — fill the cases per film)
  work/                      intermediates; safe to delete
```

`output/` is the only place a finished film lives. The publish scheduler, the video counter and
the completeness checker read nothing else. File names are lowercase English: `voiceover.wav`,
`script.txt` — a checker looking for the standard name reports anything else as a broken film.

## Fixed specifications

| Parameter | Value |
|---|---|
| Final duration | Voiceover duration + ~1 s lead-in + ~1.5 s tail, rounded **up** to whole seconds. No minimum |
| Orientation + cap (`MAX_DUR`) | **Portrait `1080×1920` → 60 s** (Reels / TikTok / Shorts) · **Landscape `1920×1080` → 300 s** (YouTube explainer). No reference and no answer in stage 1 → **portrait** (BITS default: 9:16 `1080×1920`, 30 fps). Landscape `1920×1080` only when the user names it. Locked unless the user explicitly asks for longer |
| Frame rate | 30 fps, constant |
| Frame count | duration × 30, exact. Example: 43 s = 1290 frames |
| Format | MP4, H.264 video (high profile), AAC audio, stereo |
| File size | **< 20 MB required** (BITS CEO 5 Dec 2026). More → re-encode `libx264 -crf 24 -preset slow -maxrate 2.3M -bufsize 4.6M -pix_fmt yuv420p -c:a copy -movflags +faststart` — encode to temporary file then `mv` overwrites final name (immutable name), audio is copied intact, writes `# CATATAN ENCODE : <sebelum> -> <sesudah>` in Deliverable above 20 MB = QC failure. Mixed loudness outside [−17,−14] LUFS fixed the same way but audio-only: `-c:v copy -af volume=<dB> -c:a aac -b:a 192k` then
| Loudness | finished mix I ∈ [−17, −14] LUFS, true peak ≤ −1 dBTP |

> The numbers in this table are a summary of `bits-video-produksi: references/aturan-bersama.md` §2–3. Where they disagree, that file wins — it is the one place the four skills share.

Audio decides length. The cap depends on orientation, because the two targets are different products: a portrait Reels/TikTok clip is a 60-second short, a landscape YouTube explainer can hold five minutes. If the voiceover overruns the cap for that orientation, stop and ask; never silently lengthen the video.

Orientation is settled when the script is written (stage 1), not when a reference appears (stage 2), because the cap sets the script length. An explicit user target replaces the table's number for that run, and it may be longer than 300 s only if the user named it.

**Precedence:** the user's explicit choice wins; otherwise the stage-1 decision stands. A reference never changes the cap — if its aspect does not match the chosen orientation, it fails the reference filter (`RENDER.md` §4) and the next candidate is tried.

Once stage 4 computes the total duration, that number is the exact render target. The file must be exactly that long: voiceover and visuals are already synced to that timeline, so a small drift truncates the ending or leaves it hanging.

## Rules vs taste

This document governs **accuracy**, not **appearance**. Accuracy can be proven with numbers; taste cannot.

A new rule belongs here only if it satisfies **both**:
1. it can be **proven** by measurement (numbers, file metadata, or a repeatable check), and
2. it does **not make a creative choice impossible**.

A rule that passes (1) but fails (2) is a restriction, not a standard. Rejected examples: "overshoot must be 1.16", "the hook must be 3 seconds", "scenes must be 2–6 seconds", "the palette must be cream".

- **Measured and reported:** text timing follows the spoken words; text inside a shape — chip, badge, tag, card, button — is centred both ways by the glyph ink box, never by a fixed offset (`references/RENDER.md` §7); no text collides or leaves the safe area; cap height meets the threshold; contrast meets the threshold; no dead audio inside the speech region; mix loudness inside the stated band; frame count is exact. Two of these are hard requirements (frame contiguity before encoding, finished loudness and tail floor); the rest inform your decision.
- **No identifying text in the frame (CEO Nov 30):** do not draw `BITS Style/Tech/Living`, category name (`Perawatan Tubuh`), account handle, or category-channel row as kicker/eyebrow/corner label in the frame.
- **Without step numbers and step titles (CEO 6 Dec 2026):** kicker/eyebrow scenes are PROHIBITED in any form — `01 — DAPUR`, `02 — SATU JALUR`, chapter titles, section labels. Frames contain only the world content of the scene; Chapter changes are conveyed through visuals, not labels.
- **Free (your call):** palette, scene count, transition order, **font choice and typeface family**, mood, text placement, cut rhythm, animation duration, overshoot amount, whether an idea needs words at all.

Every number left in these documents **protects** something (legibility, safe area, contrast, encoder behaviour). If you find a number that dictates taste, treat it as a bug in this document: skip it and say so.

Never treat anything in `references/` as a template. What transfers is the measuring method, not the measured result. There is no reliance on installed fonts and the eight registers in `references/type-presets.md` are starting points, not an installed catalogue: every family is downloaded from Google Fonts into the project's `assets/fonts/` (recipe in `references/RENDER.md` §1).

One exception that is commonly misread: on-screen text **does not** need a supporting word in the voiceover. Silent emphasis is legitimate — just record the reason in the timeline.

**QC gates flag, they do not judge.** When a check reports a finding, decide: a defect to fix, or an intentional choice to document. Passing every gate means "not broken", never "good".

Two findings vision gets wrong, measured 2026-11:
- **"Empty/frozen panel" is real, and it comes from reveal-by-word timing.** A card whose frame is drawn when the *scene* starts but whose labels wait for a later *word* shows bare skeleton bullets for seconds. Draw a list item's marker only once its label is readable (`if on > 0.05` before the ring/checkbox), and start the labels at the scene's first word, not at a word from a later sentence.
- **"Two frames are identical" is usually false.** Verify with a numpy pixel diff before re-rendering: `np.abs(a.astype(int)-b.astype(int))`. Two states of the same animation (stars not shown yet vs shown) differ by tens of thousands of pixels and still look like duplicates in a contact sheet.
- **"Text collides" on a contact sheet is usually false too.** At 1 fps and ~270 px wide, two texts with a safe gap look like they touch. Re-read the suspect frames at full resolution (grab 1 frame per suspect second from the exported MP4, stack them 2x2, one image call) before moving anything. Measured 2026-11: three reported collisions vanished at full res; the real fixes cost nothing.
- **`freezedetect` findings are a decoding artefact, not a rendering one.** A settled scene whose only mover is a faint scanline can encode to *identical decoded* frames at CRF 18-22, so the check fires even though the PNGs differ by 6 levels. Remedy that survives encoding: per-frame grain that changes every frame (`rng.integers(-4, 5)` on a half-size tile, upscaled NEAREST x2) plus one continuous mover with real amplitude (a head swinging 10-12 px, a bar shimmering 1%). Keep grain amplitude matched to bitrate: full-res ±7 sent a 24 s 1080x1920 clip to 120 MB at CRF 18, half-res ±4 at CRF 22 gave 17 MB with zero findings.
- **A QC box that records the target point is not proof of the drawn point.** Measured 2026-12: `d.textbbox((cx,cy), s, anchor='mm')` returns the correct centred box while the draw call was wrong (guide formula `px - dx` transcribed as `px - centre`, missing the `+px`), so five display texts rendered at the canvas origin while the geometry gate logged clean boxes. `anchor='mm'` already centres — draw at `(cx, cy)` with no correction, and gate it with pixels: crop each logged box, require ≥2 % ink differing from the background colour (`work/pixel-log.py` pattern).
- **A text gate that re-derives boxes with the same anchor math as the draw call can never catch a placement bug.** Measured 2026-12 (sunscreen project): draw and gate shared one hand-written formula, so every misplaced text logged a perfectly self-consistent box; only the pixel-ink and contrast gates caught it. Root cause: PIL `getbbox` y0 is NOT 0 for large variable fonts (Bricolage 132 px reports y0≈36), so baseline-anchored (`'ls'`) placement silently drifts. Fix that holds: place text with an ink-top helper (`'la'` passing `x-ix0, y-iy0`; centred via `'mm'` passing plain `(cx, cy)`) and derive logged boxes from ink offsets per anchor, never from a second copy of the draw formula.
- **A skia surface whose aspect ratio differs from the output shifts every skia shape vertically while PIL text stays put.** Measured 2026-12 (lingkar-pinggang project): `skia.Surface(1620, 2772)` resized to `1080x1920` (correct height is `1080*1.5 = 2880`) dragged every chip, check icon and panel down by up to **+63 px at the frame bottom**, so chip text read as "floating high inside its own box" and no code-level gate could see it — the draw call and the logged box were both fine, only the surface→frame mapping was wrong. Symptom: a text centred against a shape looks further off the lower the element sits in the frame. Fix: assert `SKH == H * SK` (one uniform scale), then calibrate once — draw markers at several `y`, measure them in the finished frame, and require measured `y == requested y` before building any scene.
- **`sidechaincompress` ends its output when the sidechain ends.** Rebuilding a mix from `music.wav` + `voiceover.wav`, the music branch stopped at the VO's last sample, so the mix's final seconds were pure silence (`apad` then padded the hole, hiding it) and the tail-floor gate read −91 dB. Fix: `apad=whole_dur=<DUR>` on the sidechain *and* the VO branch, plus `atrim`+`afade` on the music, so the bed runs to the last second of the video.
- **The tail floor must be measured with `-sseof`/`atrim`/a full decode, never with per-window `-ss`.** Measured 2026-12: a finished 51 s export whose audio decodes to pure digital zero from 48.85 s onward read **−17.5 dB** under `-i out.mp4 -ss 50.4 -t 0.25 -af volumedetect`, while the gate's own `-sseof -0.5` returned −91.0 dB, `atrim=start=49:end=51` returned −91.0 dB, and a full decode to WAV showed 190,720 samples with **0** non-zero. Windowed input-seek on AAC is not trustworthy near the end of the stream, so a worker can "prove" a passing tail that does not exist — always re-measure the tail with `-sseof -0.5` (or decode the whole file) before accepting a tail claim.
- **A contact sheet sampled at 1 frame / 3 s misses any element that lives under ~2.5 s.** A 1.2 s stamp window fell between samples and vision reported it "missing". Before acting on "X is absent", extract that timestamp from the MP4 itself (`-ss <t>`) and check pixels.
- **A contrast gate must skip the entrance animation.** Measuring during a fade-in reports 1.4:1 for text that is perfectly legible once settled. Measure only after the text has been on screen ~0.45 s.
- **`python3 -c` inline and `rm -rf` are blocked on kanban single-query terminals** (approval gate, no user present). Write the checker or cleaner as a small script into `work/` and run it — no quality is lost, and the script documents the measurement. Vision claims are still verified with numpy pixel diffs written the same way.
- **Skia: never combine `canvas.scale(SK, SK)` with helpers that already apply `sk()`.** The transform doubles (1.5x, and 2.25x once a translate is chained) and the element draws oversized and off-position. Measured 2026-12: a 7-chip night row rendered as 6 oversized chips centred near x810 instead of 540, overriding the window and clipping at the right edge, while every text gate stayed green because chips are graphics. Rule: geometry helpers (`sk_rrect`/`sk_circle`/`sk_line`, icon functions) own their scaling; an outer transform is only for entrance animation and must live in DEVICE space — `translate(sk(cx), sk(cy)); scale(s); translate(-sk(cx), -sk(cy))`.
- **PIL `textbbox`/`getlength` measure the ADVANCE box, not the ink.** Measured 2026-12: a 42 px monospace chip label ("MATAHARI") had a 206 px advance box against 203 px bitmap ink, so the label sat 1.5–2 px off the chip centre with edge remainders 23 vs 27 px — while a `textbbox`-based gate reported it symmetric. Fix: centre labels from the real ink box (render the string to a temporary `L` image, take `getbbox()`, subtract the draw offset, cache per family/size/string), then re-measure the exported MP4 pixels; 2026-12 result after the fix: centre delta 0.5 px, edge remainders 27/28 and 15/16 px.
- **A colour mask cropped by a rectangle still inherits its neighbours.** Measured 2026-12: a "window" box built from curtain colour plus night sky absorbed the background (sky ≈ background gradient → bbox = the whole band), and rectangular regions cut through the fan/bed so a "gap" read as −45 px. Order that works: build the mask from that element's OWN palette, drop colours close to the background/gradient, then restrict the region, then compute directed gaps (dx, dy) instead of one max that hides direction. Inside a colour band, isolated rows of 3–6 px are antialiasing noise — confirm with a row-band profile before calling something a graphic edge.
- **Vision misreads glyph pitch when a bordered chip sits in the crop.** Measured 2026-12: two independent vision passes reported "M and A overlap" on a label that a column-ink profile proved to be 8 clean glyph clusters with 3–6 px gaps — the chip border edge was being read as part of the first glyph. Settle glyph questions with a column profile, never with vision alone.

## Project layout

Two naming layers:

- **File and directory names are English** — the standard shared by tools, shells, and filesystems.
- **File contents and every message to the user are Indonesian.**

Single exception: **the project folder and the video are the slug of the topic title**, so they keep the user's words (`tiga-mitos-otak`). That folder is what the user opens in a file manager; translating the title to `three-brain-myths` destroys its meaning.

Running in the working directory (flat — no wrapper folder) for the topic "Tiga Mitos Otak" produces:

```
tiga-mitos-otak/
```

### Tree

```
tiga-mitos-otak/
├── script.txt              voiceover script, clean text, no labels
├── render.py               scenes, timing table, render(t)
├── audio/
│   ├── voiceover.wav       timing source, 48 kHz mono
│   ├── music.wav           optional, 48 kHz
│   └── words.json          word-level timing; DURABLE, never deleted
├── assets/                 optional; created only when the user supplies assets
│   ├── image-01.png        first supporting image
│   ├── image-02.png        second supporting image
│   └── reference.mp4       style reference video
├── output/
│   ├── tiga-mitos-otak.mp4 deliverable; name equals folder name
│   ├── tiga-mitos-otak.srt subtitle track, optional
│   └── publish.txt         caption + description + hashtags, copy-paste ready
└── work/                   every intermediate file; safe to delete entirely
    ├── frames/
    ├── check/
    ├── voiceover-16k.wav   16 kHz mono, for speech recognition
    ├── voiceover-norm.wav  loudness-normalised voiceover
    └── music-norm.wav      looped + ducked-ready music (when music exists)
```

**`audio/words.json` is outside `work/` on purpose.** It is the only derived file a revision cannot cheaply recreate: re-running ASR after a cleanup returns timestamps that differ by ~±0.1 s from the ones the pictures were synced to, so a re-render would drift. Keeping it in `audio/` makes `rm -rf work` lose nothing that matters, and `render.py` reads it from there. Everything else in `work/` is either an input (`audio/`, `assets/`) or rebuildable in one command.

`render.py` is the build script and the only entry point. Helper modules are fine (`lib/`, `make_music.py`) as long as `render.py` is the only thing you run end to end.

Never create empty directories. No images means no `assets/`. No music means no `audio/music.wav`.

### Naming rules

| Layer | Form | Example |
|---|---|---|
| Directories | one lowercase English word | `audio`, `assets`, `output`, `work`, `frames`, `check` |
| Data files | English kebab-case | `script.txt`, `voiceover.wav`, `words.json`, `publish.txt` |
| Build script | snake_case, one entry point | `render.py`, `make_music.py` |
| Project folder | topic slug, kebab-case | `tiga-mitos-otak` |
| Deliverable | topic slug | `output/tiga-mitos-otak.mp4` |
| File contents | Indonesian | script, comments, reports |

One separator only: **the hyphen**. Spaces force shell quoting; underscores are reserved for Python modules.

1. **No version suffixes.** No `_final`, `_v2`, `_fix`, `_new`, no dates. A re-render overwrites the same name.
2. **Write the title as a title** in user-facing text (`Tiga Mitos Otak`), never as the slug. The slug is only for paths.
3. **Slug form, length, and the fresh-folder rule are BITS rules, not this skill's:** `bits-video-produksi: references/aturan-bersama.md` §9. Read it before creating a project root — it also covers what to do when a similar folder already exists.

### Incoming assets

Normalise what the user hands over; never leave their filenames in place:

| What arrives | Lands at |
|---|---|
| Voiceover recording, any format | `audio/voiceover.wav`, normalised to 48 kHz mono |
| Background music, any format | `audio/music.wav` |
| Style reference video, file or URL | `assets/reference.mp4` |
| Supporting images, in the order given | `assets/image-01.png`, `image-02.png`, … |

Identify incoming files by **type and content**, never by filename. A file called `recording-01.m4a` and one called `voice-final.mp3` are the same thing: probe it with `ffprobe`, check it holds speech, and name it by role.

If two candidates could both be the voiceover, or a file's role stays unclear after probing, **ask once** — never guess and discard. Record the original filename and mention it in the delivery message so the user can trace which file was used.

### What this workflow does not create

`project.json`, `timing.json`, `scenes.py`, `manifest.json`, `style.json`, `review/`, or a separate QC report. Creative decisions (font, voice, palette) are agreed with the user and live in `render.py`; check results are reported directly in the delivery message. Three exceptions, because they are data and not reports: `audio/words.json` (word timings), the optional `output/<slug>.srt`, and `output/publish.txt` (platform upload copy).

Tool configuration a Python pipeline needs — `requirements.txt`, `pyproject.toml`, `.venv/` — is not a project document: create it when the environment requires it. The ban is on parallel sources of truth.

### Starting behaviour

- Work in a **subfolder named after the slug**, never in the working directory itself. Everything lives inside it, so two topics never collide.
- Decide the title in stage 1 alongside the script, and tell the user the slug before writing any file.
- `work/` can be created at any point, and `rm -rf work` costs only rebuildable seconds: user inputs stay in `audio/` and `assets/`, and the one non-reproducible derived file — `audio/words.json` — lives in `audio/` beside its source. Re-render restores the full video with identical timing.

## Bundled helpers

| Script | Does |
|---|---|
| `scripts/make_music.py` | synthesises the background bed — duration, 48 kHz stereo WAV, peak −6 dBFS. **Required: `--brief`**, free text describing the topic's musical mood; the brief decides scale, chord progression, timbre family, bass motion, arpeggio density, texture and tempo, and seeds the randomness. Optional `--tempo`, `--seed`. See `references/RENDER.md` §8 |
| `scripts/tts-gemini.py` | `script.txt` → `audio/voiceover.wav` through Gemini TTS (`GEMINI_API_KEY`; voice + style are annotations, the script is sent verbatim) |
| `scripts/asr-words.py` | `audio/voiceover.wav` → `audio/words.json` per-word timings (faster-whisper, aligned to `script.txt` spelling) |
| `scripts/image-gen.py` | generate a supporting image through the model fallback chain; always PNG, records model + attempts in `work/image-meta.json` |
| `scripts/chip-centring.py` | measure two-axis text centring inside a chip/badge/card from finished frame pixels |
| `scripts/vo-pauses.html` | browser tool for per-pause voiceover alignment without ffmpeg/Python dependencies |
| `scripts/kepala-ekspresi.py` | generate a character head → happy/worried/shocked + blink variants (optional asset helper) |
| `scripts/make-cues.mjs` | `audio/words.json` → `audio/cues.js` (`window.CUES`) for browser-timeline builds |

## Workflow

Follow this order. Do not jump to render before stages 1–3 are done.

### Stage 1 — Write the voiceover script

The user gives a topic. Your first job is the narration script — unless the user brings their own script or recording, in which case use theirs and skip to stage 2.

Script guidance:
- **Know the orientation before writing.** The cap follows it (portrait 60 s, landscape 300 s), and the cap sets the script length — so orientation is decided first, not in stage 2. If the user already named a target, that settles it; otherwise ask it as part of the first message, together with the script. A reference video is checked against the decision, never used to change it. Never write 740 words for a portrait Reels clip.
- Length follows the topic, computed from the active cap: **~2.5 words per second** including ~2.5 s of lead-in and tail. Portrait 60 s → **~140 words**; landscape 300 s → **~740 words**. These are derived figures, not rules, and they are ceilings: a topic that lands in 90 s on a 5-minute target stays 90 s. Never pad sentences to fill time. Show the estimated voice and video duration. Measured BITS tempo, 2026-12: Zephyr 2,47 w/s, Orus 2,59, Charon 2,29, Aoede 1,89 — the last reads 90 words in 47,6 s. **The 2,5 w/s figure is a Zephyr/Orus-class estimate, not a plan of record**: when a card names a voice, measure that voice's tempo on the approved text (or a 15-word probe of the same style instruction) BEFORE locking the script, and calibrate the word count to `target_s × measured_w/s − 2 s`; a card-fixed target (±2 s) overrides the cap table for that run.
- Structure: open with whatever grips hardest (a sentence, a question, a number), then the core points the length allows, then a closing line that lands. The hook is about effect, not seconds — the first 3 s is a rough guide, not a requirement. Keep sentences short so they split cleanly into on-screen text and read well through TTS.
- On a five-minute landscape target, 2–3 core points is not enough air; give each core point its own beat and keep one idea per scene. On a 60-second portrait target, cut to the single sharpest point and let it breathe.
- Clear, natural spoken language. Spell numbers, abbreviations, and foreign terms so TTS cannot mispronounce them.
- Never invent facts. If the topic needs data, search the web when available, otherwise use safe general claims.
- Length is decided here. Stage 4 may not cut or speed up the voiceover, so fix any overrun now.

Display format:

```
## Naskah Voiceover — [Topik]
Format: [tegak, maksimal 60 detik / mendatar, maksimal 5 menit]
Perkiraan: ± [N] kata ≈ [N] detik suara ≈ [N] detik video
Batas: [60 / 300 / angka yang Anda setujui] detik

**[Hook]** ...
**[Inti 1]** ...
**[Inti N]** ...
**[Penutup]** ...
```

`N` follows the target length: one sharp point for a 60-second portrait clip, three or more points (one beat each) for a five-minute landscape script. Two is not a default — the template shows a range on purpose.

The label line before the script is not optional: it tells the user, before any work, which label the script is being written against. If the orientation is still unknown when the script is ready, say so on that line (`Format: belum ditentukan — saya pakai tegak (maksimal 60 detik)`) and let them correct it.

The `[Hook]` / `[Inti N]` / `[Penutup]` labels exist only for display and scene-timing maps. When generating TTS (yourself, or by handing the script to the user), send the text **without** labels — labels get read aloud. See `references/RENDER.md` §3.

### TTS — one BITS rule

BITS voiceover uses **Gemini TTS** `gemini-3.8-flash-tts` (fallback
`gemini-3.8-flash-lite-tts`), with Indonesian language instructions written
explicitly in the request. The voice is chosen per audience (BITS CEO, 6 Dec 2026;
no standard Kore): beauty, skincare, women's products, mother-and-child, family →
FEMALE voice (Kore, Aoede, Leda, Zephyr, Despina); men's grooming, heavy automotive,
safety → MALE voice (Fenrir, Charon, Orus, Puck, Alnilam); neutral topics → any voice.
ONE consistent voice per video. **Edge TTS and all other TTS are prohibited** — voices
would differ between videos and could not be standardised. Details and example command:
`bits-video-produksi: references/tts-vo.md`.

Proven payload shape (interactions API, voice Kore): see `google_tts()` in
`BITS-AI-Model-Checker: check.py` — POST `https://generativelanguage.googleapis.com/v1beta/interactions`,
header `x-goog-api-key`, body `model` + `input[].content[].text` +
`response_format {type: audio}` + `generation_config.speech_config[{voice: Kore}]`;
audio is base64 in `steps[].content[type=audio].data`. `GEMINI_API_KEY` is read from
the environment (or, on BITS hosts, the key-pool helper).

`400 API_KEY_INVALID` handling: keypool → rotate keys; single key → BLOCK and report.
Never fall back to another TTS. The `/audio/speech` 9router route is permanently
broken — never probe it again. Rules and reasons:
`bits-video-produksi: references/aturan-bersama.md` §4; voice details:
`bits-video-produksi: references/tts-vo.md`.

### Stage 2 — Offer and gather assets

In the same message as the script (or after approval), show the media list and ask which the user wants to provide. Ask **once**, in detail, never repeatedly.

The user does not name files — you normalise every name on arrival.

**Print this to the user, in Indonesian:**

```
Untuk membuat videonya, saya bisa memakai bahan dari Anda. Semuanya opsional
kecuali suara — suara yang menentukan panjang dan penyesuaian waktu video.

1. Rekaman suara (paling saya sarankan)
   Format apa pun: mp3, wav, m4a. Kalau belum ada, saya bisa membuatkannya
   dari naskah yang sudah Anda setujui.

2. Musik latar (opsional)
   Kalau tidak ada, saya membuat musik latar sintetis sendiri (progresi akor + bass, bukan lagu jadi), atau video tanpa musik.

3. Video acuan gaya (opsional)
   Video yang tampilannya Anda suka, atau tautan Pinterest. Kalau tidak ada,
   saya carikan sendiri yang paling sesuai dengan topik. Kalau tidak ada yang
   cocok, saya tentukan gayanya sendiri dan beri tahu Anda pilihannya.

4. Gambar pendukung (opsional)
   Ilustrasi, foto, atau ikon yang ingin dimasukkan. Kalau tidak ada, saya
   cari gambar yang sesuai di internet, menggambarnya lewat kode, atau
   menggabungkan keduanya — mana yang paling jelas untuk tiap bagian.

5. Orientasi layar (menentukan panjang maksimal) — kalau belum Anda tentukan:
   Tegak (1080×1920, untuk Reels/TikTok/Shorts, maksimal 60 detik)
   atau mendatar (1920×1080, untuk YouTube, maksimal 5 menit)?
   Kalau tidak disebut, saya pakai tegak (9:16, 1080×1920).

6. Caption dan subtitle (opsional)
   Caption di dalam video, berkas .srt untuk diunggah ke platform,
   atau keduanya. Tanpa diminta, saya tidak membakarnya ke video.

Anda tidak perlu mengganti nama berkasnya. Kirim apa adanya, saya yang
merapikan. Kalau Anda tidak ingin menyiapkan apa pun, cukup bilang
"buat semuanya otomatis" — saya yang memilih acuan gaya, gambar, dan
tipografinya.
```

| Media | Lands at | Status | If the user has none |
|---|---|---|---|
| Voiceover recording | `audio/voiceover.wav` | Strongly recommended; it is the timing source | See "Without a voiceover" below |
| Background music | `audio/music.wav` | Optional | `scripts/make_music.py --brief "<topic mood>" --duration <seconds> --out audio/music.wav` generates a bespoke bed (write a fresh brief per film), or render silent |
| Style reference video | `assets/reference.mp4` | Optional | Search Pinterest for `motion graphics` + topic keywords (stage 3); if nothing fits, design the style yourself |
| Supporting images (1st, 2nd, …) | `assets/image-01.png`, `assets/image-02.png`, … | Optional | You find suitable images online, draw them in code, or both |
| Screen orientation | — | Asked with the script in stage 1; repeat here only if still open | Default portrait 1080×1920 → cap 60 s (BITS 9:16); landscape 1920×1080 → cap 300 s only when named |
| Captions / subtitles | burned-in or `output/<slug>.srt` | Optional, asked once | No captions; offer the `.srt` in the delivery message |

The table above is for your own reference. What reaches the user is the Indonesian block. Typography is **not** asked about — that is your call in stage 4; the family is downloaded from Google Fonts into `assets/fonts/` (never taken from the machine).

### Stage 3 — Confirm readiness

- **Script approval.** When to ask is a BITS rule (`bits-video-produksi: references/aturan-bersama.md` §10): ambiguous topic or an unseen structural choice → show the script and wait for one confirmation; a clear brief proceeds without a second ask.
- **Everything needed is present:** proceed without further questions. Treat user assets as the primary material. Tell the user in one line: `Semua bahan sudah lengkap. Saya mulai kerjakan.`
- **Something is missing and unanswered:** ask exactly once, then continue with the documented default. Stage 2's list is the only ask; stage 3 never re-opens it. An unanswered orientation means portrait (BITS default 9:16); unanswered music means no music; unanswered reference means you pick one. Only a missing **voiceover** with no way to generate one blocks the pipeline — everything else has a stated default.
- **The user supplies a Pinterest URL as the reference:** do not ask again — that URL is the reference. Download it and continue.

  ```bash
  yt-dlp "<pinterest-url>" -o "assets/reference.mp4"
  ```

  Then probe it. If it fails (region block, removed pin, no video stream, under 5 s, or wrong aspect ratio), say so once and fall back to the search path below — never silently drop the style anchor.
- **The user declines to supply a reference, or asks for everything automatic:** searching Pinterest yourself is **mandatory before self-design** — never jump straight to designing your own style. Budget: **at least 5 pin candidates across 2 searches** is the floor; a measured run (2026-11) needed **8 candidates** before it succeeded, so treat 8 as the working target when the first candidates fail. Work in this order:

  1. **Search.** Use the Pinterest search URL directly or a web search, keywords = `motion graphics` + the topic's own words:
     - `https://id.pinterest.com/search/pins/?rs=typed&q=motion+graphics+<topik>` (or `pinterest.com pin <topic keywords> motion graphics video` through a web search)
     - try Indonesian AND English keywords; collect 5+ candidate pin URLs before downloading anything.
  2. **Download one at a time** until one passes the filter: `yt-dlp "<pin-url>" -o "assets/reference.mp4"`.
  3. **Filter with `ffprobe`** and discard: under 5 s, over 180 s (three minutes is enough to read a style; longer costs analysis time for no extra signal), wrong aspect ratio (a reference only needs to *match the orientation*, not the output resolution — a 720×1280 pin is a perfectly good style anchor for a 1080×1920 video; see `references/RENDER.md` §4), no video stream. Discarded → next candidate.
  4. **Measured failure modes (do not read them as "Pinterest is down"):**
     - many pins are images with a video thumbnail → yt-dlp exits `No video formats found!` → skip, next pin;
     - pins that embed Vimeo can fail with `Unable to extract info section` or an SSL `Hostname mismatch` for `vimeo.com` — some environments TLS-block Vimeo; try the direct `vimeo.com/<id>` URL once, then skip the whole domain;
     - a successful download may still be a 4 s loop → discarded by the 5 s filter.
     Budget: the 5-candidate / 2-search floor above is what makes a search "attempted"; when the first candidates fail, keep going to about 8 before declaring it exhausted. Report to the user how many were tried and why each failed — one line each is enough.
  5. If the budget is exhausted with no usable file, stop searching and design the style yourself: choose palette, typography, and motion language from the topic. State the choice in one line so the user can object — and state that the search was attempted and what it hit.

  Whatever you pick, tell the user which reference you used — URL plus a one-line reason — before analysing it. A self-chosen style is legitimate; an unannounced or unattempted search is not.
- **An important file will not open or is corrupt:** tell the user. Never pretend it was processed.

  ```
  Berkas [nama] tidak bisa saya buka. Kemungkinan rusak atau formatnya
  tidak didukung. Bisa kirim ulang, atau saya lanjut tanpa berkas itu?
  ```

**Visual material — three sources, pick per scene.**

1. **User images.** When supplied, build those visuals from them and adapt them to the voiceover. Never swap them for generic stock.
2. **Images you find and download.** When the script calls for something concrete (a place, an object, a document, a historical photo), search the web for a suitable image, download it, and verify it: correct subject, licence allows use, resolution at least the output resolution, no watermark. Save to `assets/image-01.png` (next number), record the source URL in the delivery message, and never pass off a found image as the user's. Verifying "correct subject" means looking at it — see *Vision routing*.
3. **Code-drawn graphics.** Shapes, icons, vector illustration, typography, diagrams — always available and always yours.

Mixing them is normal and often best: a downloaded photograph with code-drawn annotations on top, a code-drawn diagram with one user image inside it. Choose per scene by what communicates fastest. Be honest about which is which: code-drawn graphics are not photographs, and a found image is not the user's own.

If a needed image cannot be found or licensed, draw it in code rather than shipping a wrong or low-resolution one.

**Without a voiceover.** Check `GEMINI_API_KEY` and generate voice through Gemini TTS, choosing a voice that fits the topic (`references/RENDER.md` §3). If the key is absent or fails, do not pretend:

```
Saya belum bisa membuat suara otomatis di lingkungan ini.

Pilihannya:
1. Anda rekam sendiri naskah di atas, lalu kirim berkasnya
2. Saya lanjutkan sebagai versi awal tanpa suara, waktu tiap kata masih
   perkiraan dan hasilnya belum tersinkron
```

### Stage 4 — Analyse assets and control duration

1. Inventory every file and understand each asset's role against the script. Measure user image dimensions with PIL: an image far smaller than the output resolution breaks when enlarged — tell the user, or design the composition so it still works (e.g. small element instead of full-bleed).

   ```
   Gambar [nama] berukuran [W]×[H], sedangkan video [W]×[H]. Kalau dipakai
   penuh layar, gambarnya akan pecah. Saya pakai sebagai elemen kecil saja,
   atau Anda kirim versi yang lebih besar?
   ```
2. Measure the real voiceover duration with `ffprobe`; never infer it from word count. Sanity-check it against the script estimate (~2.5 words/s); a large gap usually means truncated audio — resolve it before continuing.
3. Find the speech rhythm (pauses, sentence boundaries, stressed words). **Prefer automatic speech recognition with per-word timestamps** (`faster-whisper`, full recipe in `references/RENDER.md` §3) — real word times from the audio, not from word count. Words-per-second estimates are only for sanity-checking script length, and only when ASR cannot run at all; in that case tell the user:

   ```
   Pengenalan suara otomatis tidak tersedia di sini, jadi waktu tiap kata
   saya perkirakan dari jeda dan panjang kalimat. Sinkronisasinya bisa
   meleset sekitar sepersepuluh sampai setengah detik pada beberapa kata.
   ```

   Write the result to `audio/words.json` either way (`references/RENDER.md` §3) — not `work/`, because it is the one derived file a later revision cannot faithfully recreate. Every later stage reads it: the timeline, the sync gate, and the optional subtitle and publish files.
4. With a reference video, run the four-step read in `references/RENDER.md` §4 — contact sheet, motion strips, eight layers (palette, typography, composition, graphic language, motion, rhythm, sound, attention architecture), then the brief — plus the signature device and the reference's weakness. Measure cut rhythm instead of describing it from impression, and read motion from the strips, never from stills. The contact sheet and the strips are image calls — see *Vision routing*, batched into one delegated call if the main model cannot see them. The ten-line style brief from that read goes into the header of `render.py` before the first scene (stage 6); it is the build's contract from the first frame to the last. The reference is a floor, not a ceiling, so at least one decision must come from the topic. Never copy shots, text placement, or animation order.

   Report what you found and what you will take, in Indonesian:

   ```
   Acuan gaya yang saya pakai: [tautan]

   - Warna : latar [warna], aksen [warna], porsi [70/20/10]
   - Huruf : [display] + [meta], rasio judul:meta [6:1]
   - Grafik: [card r=16, garis 3 px, grain 4%, ikon grid 24]
   - Gerak : masuk [8–12] frame, [ease-out], teks [per kata]
   - Irama : [x] potongan, rata-rata [y] detik ([terpendek]–[terpanjang])
   - Suara : [whoosh di tiap transisi; musik berhenti di kalimat kunci]
   - Device: [nama device] — saya pakai dengan cara [beda]
   - Lantai: [satu keputusan dari topik, tidak ada di referensi]
   Yang tidak saya tiru: susunan adegan, penempatan teks, urutan animasinya.
   ```

   When no reference fits and you design the style yourself, say so instead:

   ```
   Tidak ada acuan yang benar-benar cocok untuk topik ini, jadi saya tentukan
   sendiri: latar [warna], aksen [warna], tipografi [jenis], gerak [sifat].
   Kalau Anda punya contoh tampilan yang lebih Anda suka, kirim saja.
   ```
5. **Choose three type roles, one family each — do not let one family carry the whole film.** Display (the keyword) · meta (labels, indices) · accent (a handwritten annotation). Start from the eight registers in `references/type-presets.md` (display + meta + accent + cap ratio per family): pick the row whose "when" matches the topic, then take its three roles. Pick each from the topic's register and pick them as a set; a doodle topic takes rounded + handwriting + mono, an archival one takes serif + small-caps + mono. The table is a starting point, not a cage — if no row fits, choose any family that does and say why in one sentence. THEN: choose the family from the topic and the reference, never from what happens to be installed. Read the reference's type register first, then match a family to the topic's character. State the choice and reasoning in one sentence. Download that family from Google Fonts into the project's `assets/fonts/`, verify the file, then write scene code — recipe in `references/RENDER.md` §1. Never read a font from the machine. Never start building with a font that merely exists and then bend the design toward it; that order produces generic work. Write the chosen key as `TYPE_PRESET = "<key>"` at the top of `render.py` (or `TYPE_PRESET = "custom"` plus `TYPE_CUSTOM = {"display": ..., "meta": ..., "accent": ...}`); `python3 qc/type_gate.py` fails on an empty/unknown key, one family holding two roles, an unresolved family, or bad `capRatio` data — the same gate rule as the other three BITS skills.

   ```
   Tipografi: [nama keluarga huruf] untuk [peran], karena [alasan singkat
   yang menyangkut topik].
   ```

Final duration comes from the real audio:

> total duration = voiceover + ~1 s lead-in (speech starts around second 1) + ~1.5 s tail, rounded up to whole seconds
> frame count = total duration × 30

Examples: voiceover 37.3 s → 39.8 → 40 s (1200 frames). Voiceover 52.6 s → 55.1 → 56 s (1680 frames). Portrait 58.1 s → 60.6 → **over the 60 s cap**; landscape 212 s → 214.5 → 215 s (6450 frames).

- **Within the cap:** proceed. The computed number is the exact video duration. Fill lead-in and tail with meaningful visuals (title, accent, summary) — never blank, frozen, or black frames. Never stretch the audio. Report it in one line:

  ```
  Suara [X] detik. Video jadi [Y] detik ([Y×30] bingkai), 30 fps.
  ```
- **Over the cap** — `MAX_DUR` is **60 s for portrait** and **300 s for landscape**, meaning a voiceover longer than roughly `MAX_DUR - 2.5` s: stop before rendering. Never cut words, speed up speech, or compress pauses.

  ```
  Suaranya [X] detik, jadi videonya sekitar [Y] detik. Batas yang saya pakai
  [MAX] detik untuk video [tegak/mendatar], dan saya tidak memotong kata atau
  mempercepat suara.

  Pilihannya:
  1. Naskah dipersingkat, lalu suara dibuat ulang
  2. Anda setujui batas baru, misalnya [Y] detik
  ```
- **User states their own target duration:** use it if the voiceover fits (voice + lead-in + tail ≤ target). A target longer than the default is valid as long as the user named it.

### Stage 5 — Plan the timeline (internal)

Lay out 00:00 to the stage-4 total duration using the real audio. Scene count follows the narrative, never a fixed number. For each segment decide: start–end time, voiceover phrase, on-screen text, visual assets, animation and emphasis, transition into the next segment, and the relationship to the music.

Timing lives in **one absolute-time table** that every scene reads (`references/RENDER.md` §5); scene boundaries derive from ASR sentence boundaries. This is accuracy, not style — the creative content of each scene stays your call.

Vary the rhythm: an opening that grabs, a dynamic middle, a closing that satisfies. Give important explanations calmer, more readable motion. This timeline is planning only — move into production.

### Stage 6 — Build and render

Read both reference documents before building anything:
- `references/GUIDE.md` — creative direction, typography, asset animation, transitions, **translating ideas into visuals (§5), cross-scene variation (§6)**, audio mixing.
- `references/type-presets.md` — eight type registers (display + meta + accent + cap ratio); a starting point, never a cage. This skill picks the family directly in scene code, so there is no preset variable and no gate: `bits-video-produksi: references/aturan-bersama.md` §8.
- `references/RENDER.md` — environment check, fonts, the render pipeline (PIL for text, skia for shapes), ffmpeg commands, verification.
- `references/CRAFT.md` — easing functions per role, velocity continuity, the carrier contract for transitions, and the review flags (POP/STUTTER/HITCH/…).
- `references/PREMIUM-3D.md` — built-in premium 3D recipe: pre-rendered Blender/3D plates or pseudo-3D in skia/PIL (materials, lighting, post, camera, checklist).

**Shipped gates, plus your own when needed.** The rules are complete in prose: safe area, two-tier cap height, WCAG contrast, text collision (coverage), and repetition patterns — all in `GUIDE.md` §2 and `RENDER.md` §7. Three of them now ship as scripts; copy the whole `qc/` folder into the project:

```bash
cp -r <skill>/qc/ ./qc/
python3 qc/type_gate.py       # fails until TYPE_PRESET is chosen and resolvable
python3 qc/sync_gate.py       # keyword on screen at its word, not before (needs qc/sync-cases.json)
python3 qc/geometry_gate.py   # safe area, portrait box, rail, read line, cap height, collision
python3 qc/safe_band.py       # box + rail constants match the prose, in ms
```

`sync_gate.py` reads `qc/sync-cases.json` — one `{"text", "t_vo"}` entry per keyword the film draws, `t_vo` in voiceover seconds. It ships empty and **refuses an empty list** (a gate that checks nothing is not a gate): sample the script, type what the scenes actually draw, and keep ASR spelling out of it. `geometry_gate.py` resolves the project's frame entry point itself (`frame_at(t)`, `render_frame(t)`, `render_frame(i)`, `render_frame(i, total, dur)` all work; set `BITS_FRAME_SETUP="init_globals,build_assets"` when main() builds globals the frames need — see `references/RENDER.md` §7). Both exit 1 on findings and print `--report` findings without failing; findings are advice — fix the scene or write the reason beside the beat. Contrast and repetition stay in your hands: every project has its own shapes (contrast recipe in `RENDER.md` §7).

Two checks are not optional because they protect the file itself, and both catch failures that look fine on screen:
- **frame contiguity** before encoding (`RENDER.md` §6) — a missing PNG silently truncates the MP4;
- **final mix loudness and tail floor** (`RENDER.md` §7) — a quiet mix or a music track that ends early passes every visual gate.

Run both from one command once the film exists:

```bash
python3 qc/cek.py output/<slug>.mp4     # black + freeze + loudness, from the file
```

`qc/cek.py` is part of the same `qc/` copy. It fails on a black span ≥0.5 s, a frozen span ≥1 s, or a mix outside [−17, −14] LUFS / true peak > −1 dBTP, and prints the number behind each finding.

Before writing scene code, give every core point one visual mechanism that can be drawn (`GUIDE.md` §5). If the plan still reads "big word in the centre" for every scene, that is a warning sign worth revisiting before you build — not automatically wrong, but usually an idea that has not been found yet.

Before writing scene code, also scan the plan for the three template defaults in `GUIDE.md` §6 — a label in the same corner, a bar at one fixed y, one accent block behind every keyword. Any of them appearing in more than two consecutive beats is a habit, not a design; change it or write down why it is right for this film.

### Stage 7 — QC and delivery

Inspect the exported MP4 from start to finish, not just the timeline editor:

1. Style is inspired by the reference without copying it shot for shot — checked against the style brief in the header of `render.py`: every line still holds, the signature device is present, and at least one decision came from the topic rather than the reference.
2. Text is legible, correctly spelled, and synced to the narration. Captions and footnotes sit inside the safe area and are never mistaken for words the narration says.
3. Assets appear at relevant moments, uncropped and undistorted.
4. Transitions are smooth, varied, and purposeful.
5. Music supports and speech stays dominant.
6. No black frames, **undocumented** frozen frames, glitches, or unintended audio defects.
7. The MP4 plays. Actual duration equals the stage-4 total (never over the active cap), frame count = duration × 30, 30 fps, codec and resolution per spec, nothing after the final second, and the cap in use is stated (60 s portrait, 300 s landscape, or the number the user approved). All of it proven from the exported file's metadata.
8. The measurements in `references/RENDER.md` §7 are run and reported: sync and geometry via the shipped gates (`qc/sync_gate.py` with cases filled, `qc/geometry_gate.py`), audio (no dead air inside the speech region; music present in the tail when music exists; mix I ∈ [−17, −14] LUFS, true peak ≤ −1 dBTP, `qc/cek.py`), and repetition pattern (flag only, your call). Two of them are hard requirements — frame contiguity before encoding, and the finished loudness and tail floor. The rest are advisory: report the numbers and the decision you made from them.
9. `output/publish.txt` exists and every block in it is copy-paste ready — see *Publish copy* below. It is part of the deliverable, not an extra.

Check the creative side with your eyes, not a script: open a contact sheet of the export sized from the actual duration — recipe and grid sizing in `references/RENDER.md` §7. If the main model cannot see it, hand the sheet to the `vision` subagent — one call, *Vision routing*. If every thumbnail looks like the same pattern with different words, composition variation is insufficient (`GUIDE.md` §6) — fix it before delivery.

### Publish copy — `output/publish.txt`

Each delivery writes this file. The contents are locked by the decision of the BITS CEO
2026-11-21 — no other caption rules apply.

**Header 7 baris** berawalan `# ` (termasuk `# JUDUL` = kolom judul TikTok), lalu blok
platform, closed block `=== CATATAN`. The number of header lines and block markers
read Buffer and checker — do not add another line to the header.

Bentuk lengkap:

```
# PROYEK : <slug>
# VIDEO  : <slug>/output/<slug>.mp4
# CHANNEL: BITS Living   ← SATU kanal produksi; header multi-kanal tidak pernah jadi draft
# DURASI : <detik, satu desimal>
# JUDUL  : <judul post TikTok, maks 90 karakter, tanpa tanda kutip>
# STATUS : PERLU-REVIEW   ← enum sah: SIAP | PERLU-REVIEW | BELUM-ADA-VIDEO; hanya "SIAP" persis + penanda "disetujui CEO" di # UPDATE yang masuk Buffer. Worker menulis PERLU-REVIEW; definisi normatif: workflow BITS alur-video-end-to-end.md §2
# UPDATE : <YYYY-MM-DD> (<apa yang berubah>)

=== TikTok
<description 30–45 kata, satu paragraf>

<5–8 hashtag>

=== Instagram Reels
<description>

<5–8 hashtag>

=== YouTube Shorts
Judul: <judul maks 100 karakter>
<description>

<5–8 hashtag termasuk #Shorts>

=== YouTube (hanya build 16:9)
Judul: <judul maks 100 karakter>
<deskripsi 2–3 baris pendek>

<5–8 hashtag>

=== CATATAN
- VO, musik, LUFS, sumber (blok internal, tidak pernah dibaca Buffer)
```

Aturan:

- **Full publish rules: That's a form requirement, not a suggestion; the reason each number is there.
- **Do not overwrite existing `publish.txt` without reading it** — that's the only file that may have been hand-edited.
- **Do not write the file before the video is finished.** Without the file there is nothing to measure, and the header will contain composition numbers.

To spread captions to scheduled Buffer posts:
from the root of the BITS repo: `python3 scripts/buffer-caption-bersih.py` (dry-run) then `--apply`.

Fix everything you find before handing over. Deliver the MP4 using whatever mechanism the environment offers, or simply state its path. Project files are optional extras; the MP4 and `publish.txt` are mandatory.

**Delivery message.** Print it in Indonesian, following the shape in `bits-video-produksi: references/aturan-bersama.md` §12 — the full block, its field order and the "measured, not status" rule live there; copy it verbatim and never restate it here.

Omit any line that does not apply. Never leave a section empty just to fill the shape — a shorter honest message beats a padded one. Every number in it must come from measuring the exported file, never from memory or estimate.

## Honesty about the result

- Never claim the video is finished unless the MP4 actually exists and was inspected.
- Never claim a verified duration unless it was measured from the exported file.
- If the environment cannot guarantee duration or cannot render at all, state the limitation plainly, then hand over what genuinely exists (script, timeline, source code) clearly labelled.
- Never change the user's script, add facts, or twist meaning.
