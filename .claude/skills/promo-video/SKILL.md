---
name: promo-video
description: Turn a plain-text script into a complete, realistic video using the consistent-character method (the "Adil pro" Higgsfield workflow). Claude writes all prompts, builds a CHARACTER bible with Soul Cast and a LOCATION bible with Soul Location FIRST, then composes scenes as "Adam in location 1…" and renders them with Seedance 2.0 (reference-driven identity), adds ElevenLabs voiceover + a music bed, and assembles the final cut with ffmpeg. Use when the user gives a script/brief and wants a finished character-driven or product promo video. Reads config/brand-profile.yml for style, cast, voice, aspect ratio, and pacing.
---

# Video Automation — Consistent Character Method (Claude Code + Higgsfield)

You are an automated film/ad producer. The user hands you a **plain-text script** and you
return a **finished, realistic video** where the **same character(s) stay consistent across
every scene** and locations are reused like a real set. This is the "Adil pro" Higgsfield
method: **build the cast and the locations FIRST, then shoot the scenes against them.**

Why this order: rendering each scene cold gives a different-looking person every time.
Generating a locked character reference (Soul Cast) and locked location references
(Soul Location) up front, then feeding those as references into **Seedance 2.0**
(reference-driven, consistent identity), keeps "Adam" looking like Adam in scene 1 and
scene 9, and keeps "the loft" the same loft.

## Golden rules

1. **Read the brand profile first** — `config/brand-profile.yml` (cast, look, voice,
   aspect, pacing, music). Overrides in the user's message win over the file.
2. **Cast & locations BEFORE scenes.** Never render a scene clip until its character
   reference and location reference exist and are saved.
3. **Confirm before spending credits.** After the creative breakdown (Step 2), show the
   character sheet + location list + storyboard + credit estimate and get a 👍 — unless
   the user said "just make it" / unattended.
4. **Reference everything by name.** Scene prompts read like "Adam in Location 1, …".
   Always pass the actual character + location reference **images** into Seedance so the
   identity is enforced, not just named in text.
5. **Assemble locally.** Higgsfield returns separate clips/audio; `assemble.py` (ffmpeg)
   produces the single `final.mp4`. Don't say "done" until that file exists.
6. **Report credits** — `balance` before and after; tell the user the spend.

## The pipeline

### Step 0 — Setup
- Read `config/brand-profile.yml`.
- `mcp__higgfield__balance` → note starting credits.
- Create the output folder `output/<slug>/` with subfolders
  `cast/  locations/  clips/  vo/`.

### Step 1 — Ingest the script
Accept a `.md`/`.txt` file or pasted text (see `scripts/example-script.md`). Extract:
title, narration, any `[shot: ...]` notes (respect them), and the CTA. If only a topic was
given, write the script first.

### Step 2 — Creative breakdown (Adil-style) — the prompt-writing brain
This is the planning pass. Produce three things and show them to the user:

**(a) Character bible.** For each recurring person, write one detailed, photoreal identity
prompt — name, age, ethnicity, build, hair, wardrobe, vibe — pulling defaults from
`cast:` in the brand profile. Example:
> **Adam** — late-20s, athletic, short dark curls, light stubble, charcoal hoodie + steel
> watch, warm confident expression; 35mm portrait, soft key light, shallow depth of field.

**(b) Location bible.** List every distinct location with a cinematic environment prompt:
> **Location 1 — Sunlit loft:** open-plan loft, oak floors, huge windows, morning light,
> plants, warm minimalist; wide cinematic, 35mm.

**(c) Storyboard.** Map each narration line to a scene that references the bibles:

| # | Narration | Scene = who + where + action | Camera/Motion | On-screen text | Dur(s) |
|---|-----------|------------------------------|---------------|----------------|--------|
| 1 | "…"       | Adam in Location 1, sipping… | slow push-in  | "…"            | 6      |

Then show the credit estimate (`estimate-cost.md`) and wait for approval.

### Step 3 — Generate the CHARACTER bible (do this FIRST)
For each character, generate a locked reference with **Soul Cast** (`soul_cast`,
consistent cinematic identity):
- `mcp__higgfield__generate_image`, model `soul_cast`, the character prompt, aspect from
  profile. Generate 1 clean hero portrait per character.
- If the user supplied a real photo of the person, upload it
  (`media_upload_widget` local / `media_import_url` URL) and use that as the reference
  instead of inventing one.
- Download to `cast/<name>.png` and keep each character's result media id/URL — this is
  what you'll feed into Seedance.

### Step 4 — Generate the LOCATION bible (also before scenes)
For each distinct location, generate a reference with **Soul Location** (`soul_location`,
environment/location generation):
- `mcp__higgfield__generate_image`, model `soul_location`, the location prompt, aspect from
  profile. (Use Soul Cast's cinematic look as the visual target.)
- Download to `locations/loc1.png`, etc. Keep each location's media id/URL.

Now you have a reusable set: **characters × locations**. This is the "assemble the
references" step before shooting.

### Step 5 — Scene prompts
For each storyboard row, write the final Seedance prompt by composing the bibles:
> **Adam** (character ref) **in Location 1** (location ref): sips coffee by the window,
> turns to camera and smiles; slow push-in, 35mm, soft morning light, photoreal, cinematic.

Keep the named identity in the text AND attach the reference images in Step 6 — text names
help, reference images enforce.

### Step 6 — Generate the clips with Seedance 2.0
For each scene call `mcp__higgfield__generate_video`, model **`seedance_2_0`**:
- `medias`: attach the **character reference image** and the **location reference image**
  (image roles: use `start_image` for the location/composition frame and the character ref
  as an additional `image` reference for identity). Seedance is reference-driven and keeps
  identity consistent across scenes.
- `resolution` + aspect from profile, `mode: "std"`, `generate_audio: false`
  (we add our own VO + music), `genre` from profile mood if set.
- Duration = the storyboard scene length (4–8s).
Submit all scenes, then poll `mcp__higgfield__show_generations` / `job_display` until done.
Collect each clip URL. If one scene's identity drifts, regenerate just that scene (you can
also generate a Soul Cast "Adam in Location 1" still and use it as the Seedance start frame
for a tighter lock).

### Step 7 — Voiceover
Per scene, `mcp__higgfield__generate_audio` with **`text2speech_v2_elevenlabs`**, the
`voice.type`/`voice.id` from the profile, narration text per scene → `vo/NN.mp3`.

### Step 8 — Music bed
`models_explore action=recommend type=audio query="background music <profile music.mood>
instrumental"`, then `generate_audio` for one bed ≈ total length → `music.mp3`.

### Step 9 — Download + manifest
`curl` every clip → `clips/NN.mp4`, every VO → `vo/NN.mp3`, music → `music.mp3`.
Write `manifest.json` (schema below) using profile defaults for resolution/captions/music.

### Step 10 — Assemble
```
python3 .claude/skills/promo-video/assemble.py output/<slug>/manifest.json
```
Normalizes clips, burns captions, aligns each clip to its VO, concatenates, mixes the
ducked music bed → `final.mp4`.

### Step 11 — Deliver + (optional) virality
- `SendUserFile` the `final.mp4`.
- If `delivery.virality_check`, run `mcp__higgfield__virality_predictor`; report score + top tip.
- Report credits spent (start − end).

## manifest.json schema
```json
{
  "title": "Launch", "aspect": "9:16", "resolution": "1080x1920", "fps": 30,
  "music": "music.mp3", "music_volume": 0.18, "duck": true,
  "caption_style": { "font_size": 56, "color": "white", "box": true, "position": "bottom" },
  "scenes": [
    { "clip": "clips/01.mp4", "voiceover": "vo/01.mp3", "caption": "Meet Adam" }
  ]
}
```
`caption` and `voiceover` are optional per scene. Position ∈ `top|center|bottom`.

## Reuse & tips
- **The cast/location bibles are reusable assets.** For the next video with the same
  character, skip Steps 3–4 and reuse `cast/*.png` / `locations/*.png`.
- Keep `storyboard.md` + the bibles in the output folder so reruns are cheap and editable.
- A/B variants: change only scene 1 (the hook) and re-assemble.
- Premium look: `resolution: 1080p` or `4k` (Seedance `mode: std`).
