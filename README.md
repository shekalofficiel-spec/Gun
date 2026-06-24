# 🎬 Promo Video Automation — Claude Code + Higgsfield

Give a plain-text script → get a complete, realistic promo video.

Claude Code orchestrates [Higgsfield](https://higgsfield.ai) end-to-end (cinematic
clips, hero frames, AI voiceover, music) and stitches the final cut locally with
ffmpeg. Your style and preferences live in one config file, so you never re-explain
your workflow.

## Quick start

1. **Set your defaults once** — edit
   [`.claude/skills/promo-video/config/brand-profile.yml`](.claude/skills/promo-video/config/brand-profile.yml)
   (voice, aspect ratio, look, music mood, pacing, CTA).
2. **Write a script** — see [`scripts/example-script.md`](scripts/example-script.md).
   Just narration lines; optional `[shot: ...]` notes to direct a scene.
3. **Run it** in Claude Code:
   ```
   /promo-video scripts/example-script.md
   ```
   or just: `make a promo video from scripts/example-script.md`

Claude will: break the script into a storyboard, show you the plan + credit estimate,
generate frames → clips → voiceover → music, then assemble `final.mp4` and (optionally)
score it with Higgsfield's virality predictor.

## The method — consistent characters ("Adil pro" workflow)

The key to a believable video is that the **same character looks the same in every scene**
and locations are reused like a real set. So Claude builds the cast and locations **first**,
then shoots the scenes against them — instead of rendering each scene cold (which would give
a different-looking person every time).

```
script.md
   │  ① Claude writes all prompts: character bible + location bible + storyboard
   ▼
[Soul Cast]      lock each character's identity   → cast/adam.png      ← FIRST
[Soul Location]  lock each location               → locations/loc1.png ← FIRST
   │  ② scene prompts compose the bibles: "Adam in Location 1, sipping…, push-in"
   ▼
[Seedance 2.0]   reference-driven clips (identity stays consistent)  → clips/
[ElevenLabs TTS] per-scene voiceover                                  → vo/
[Higgsfield]     music bed                                            → music.mp3
   │  ③ assemble.py (ffmpeg): normalize · caption · align VO · concat · duck music
   ▼
final.mp4   +   virality score
```

The `cast/` and `locations/` references are **reusable** — your next video with the same
character skips straight to scene generation.

## Pieces

| Path | What it is |
|------|------------|
| `.claude/skills/promo-video/SKILL.md` | The workflow Claude follows (the brain) |
| `.claude/skills/promo-video/config/brand-profile.yml` | **Your** recommendations & defaults — edit this |
| `.claude/skills/promo-video/assemble.py` | Deterministic ffmpeg final-cut engine |
| `.claude/skills/promo-video/estimate-cost.md` | Credit-cost reference for the pre-run estimate |
| `scripts/example-script.md` | Example input script |
| `output/` | Generated videos land here (git-ignored) |

## Requirements

- Claude Code with the **Higgsfield** MCP server connected (provides the generation tools).
- `python3`, `curl`, `ffmpeg` (the assembler auto-installs ffmpeg if missing).
- Higgsfield credits (the run reports how many it used).

## Tips

- **Cheaper runs:** drop hero frames or trim scenes — Claude shows a cost estimate first.
- **A/B testing:** keep the storyboard, change only scene 1 (the hook), re-assemble.
- **Premium look:** set `video.model: seedance_2_0` and `resolution: 1080p`/`4k` in the profile.
- **Different voice:** preview voices with the `list_voices` tool, paste the id into the profile.
