#!/usr/bin/env python3
"""
assemble.py — deterministic final-cut engine for the /promo-video skill.

Reads a manifest.json (schema in SKILL.md), then with ffmpeg:
  • normalizes every clip to the target resolution / fps / SAR
  • burns the per-scene caption
  • aligns each clip's length to its voiceover (pads the shorter side)
  • sets each scene's audio to its voiceover
  • concatenates all scenes
  • mixes a ducked music bed under the whole thing
  • writes  final.mp4  next to the manifest

Usage:
    python3 assemble.py path/to/manifest.json [--out final.mp4]

It self-installs ffmpeg via apt if missing. Idempotent and verbose so a failure
points at the exact scene.
"""
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile

# ── tiny helpers ─────────────────────────────────────────────────────────────

def run(cmd, **kw):
    print("  $", " ".join(shlex.quote(c) for c in cmd))
    return subprocess.run(cmd, check=True, **kw)

def ensure_ffmpeg():
    if shutil.which("ffmpeg"):
        return
    print("ffmpeg not found — installing via apt …")
    try:
        subprocess.run(["apt-get", "update", "-qq"], check=True)
        subprocess.run(["apt-get", "install", "-y", "-qq", "ffmpeg"], check=True)
    except Exception as e:
        sys.exit(f"Could not install ffmpeg automatically ({e}). "
                 f"Install it manually: apt-get install -y ffmpeg")
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg still not on PATH after install.")

def probe_duration(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", path],
        capture_output=True, text=True)
    try:
        return float(out.stdout.strip())
    except ValueError:
        return 0.0

def res_to_wh(res):
    w, h = res.lower().split("x")
    return int(w), int(h)

def escape_drawtext(text):
    # ffmpeg drawtext needs these escaped
    return (text.replace("\\", "\\\\").replace(":", "\\:")
                .replace("'", "’").replace("%", "\\%"))

# ── core ─────────────────────────────────────────────────────────────────────

def build_scene(scene, idx, base_dir, work_dir, W, H, fps, cap_style):
    """Normalize one scene clip + caption + voiceover -> a uniform .mp4 segment."""
    clip = os.path.join(base_dir, scene["clip"])
    if not os.path.isfile(clip):
        sys.exit(f"Scene {idx+1}: clip not found: {clip}")

    vo = scene.get("voiceover")
    vo_path = os.path.join(base_dir, vo) if vo else None
    if vo_path and not os.path.isfile(vo_path):
        sys.exit(f"Scene {idx+1}: voiceover not found: {vo_path}")

    clip_dur = probe_duration(clip)
    vo_dur = probe_duration(vo_path) if vo_path else 0.0
    seg_dur = max(clip_dur, vo_dur, 1.0)

    # video filter: scale (cover) -> crop -> set fps/sar -> freeze-pad to seg_dur
    vf = (
        f"scale={W}:{H}:force_original_aspect_ratio=increase,"
        f"crop={W}:{H},setsar=1,fps={fps},"
        f"tpad=stop_mode=clone:stop_duration={max(0.0, seg_dur - clip_dur):.3f}"
    )

    caption = scene.get("caption")
    if caption and cap_style.get("enabled", True):
        fs = cap_style.get("font_size", 56)
        color = cap_style.get("color", "white")
        pos = cap_style.get("position", "bottom")
        y = {"top": "h*0.08", "center": "(h-text_h)/2",
             "bottom": "h-text_h-h*0.10"}.get(pos, "h-text_h-h*0.10")
        box = ":box=1:boxcolor=black@0.5:boxborderw=24" if cap_style.get("box", True) else ""
        vf += (f",drawtext=text='{escape_drawtext(caption)}':"
               f"fontcolor={color}:fontsize={fs}:x=(w-text_w)/2:y={y}"
               f":line_spacing=10{box}")

    seg = os.path.join(work_dir, f"seg_{idx:02d}.mp4")
    cmd = ["ffmpeg", "-y", "-i", clip]
    if vo_path:
        cmd += ["-i", vo_path]

    cmd += ["-filter_complex", vf, "-map", "0:v"]
    if vo_path:
        # use the voiceover as the segment's audio, padded to seg_dur
        cmd += ["-map", "1:a", "-af", f"apad,atrim=0:{seg_dur:.3f}"]
    else:
        # silent track so concat has consistent streams
        cmd += ["-f", "lavfi", "-t", f"{seg_dur:.3f}", "-i",
                "anullsrc=channel_layout=stereo:sample_rate=44100", "-map", "2:a"]
    cmd += ["-t", f"{seg_dur:.3f}", "-r", str(fps),
            "-c:v", "libx264", "-preset", "medium", "-crf", "18",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "44100", seg]
    run(cmd)
    return seg, seg_dur

def main():
    if len(sys.argv) < 2:
        sys.exit("usage: assemble.py manifest.json [--out final.mp4]")
    manifest_path = sys.argv[1]
    out_name = "final.mp4"
    if "--out" in sys.argv:
        out_name = sys.argv[sys.argv.index("--out") + 1]

    ensure_ffmpeg()

    with open(manifest_path) as f:
        m = json.load(f)
    base_dir = os.path.dirname(os.path.abspath(manifest_path))

    W, H = res_to_wh(m.get("resolution", "1080x1920"))
    fps = int(m.get("fps", 30))
    scenes = m.get("scenes", [])
    if not scenes:
        sys.exit("manifest has no scenes")
    cap_style = m.get("caption_style", {})
    cap_style.setdefault("enabled", True)

    work_dir = tempfile.mkdtemp(prefix="promo_assemble_")
    print(f"Working dir: {work_dir}\nTarget: {W}x{H} @ {fps}fps, {len(scenes)} scenes")

    segments, total = [], 0.0
    for i, sc in enumerate(scenes):
        print(f"\n── Scene {i+1}/{len(scenes)} ──")
        seg, dur = build_scene(sc, i, base_dir, work_dir, W, H, fps, cap_style)
        segments.append(seg)
        total += dur

    # concat
    concat_list = os.path.join(work_dir, "concat.txt")
    with open(concat_list, "w") as f:
        for s in segments:
            f.write(f"file '{s}'\n")
    concat_out = os.path.join(work_dir, "concat.mp4")
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_list,
         "-c", "copy", concat_out])

    final_path = os.path.join(base_dir, out_name)
    music = m.get("music")
    music_path = os.path.join(base_dir, music) if music else None
    if music_path and not os.path.isfile(music_path):
        print(f"  (music file {music_path} missing — skipping bed)")
        music_path = None

    if music_path:
        vol = float(m.get("music_volume", 0.18))
        duck = m.get("duck", True)
        # loop music to cover total, lower volume; optionally sidechain-duck under VO
        if duck:
            fc = (f"[1:a]volume={vol},aloop=loop=-1:size=2e9,atrim=0:{total:.3f}[m];"
                  f"[m][0:a]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=300[mq];"
                  f"[0:a][mq]amix=inputs=2:duration=first:dropout_transition=0[a]")
        else:
            fc = (f"[1:a]volume={vol},aloop=loop=-1:size=2e9,atrim=0:{total:.3f}[m];"
                  f"[0:a][m]amix=inputs=2:duration=first:dropout_transition=0[a]")
        run(["ffmpeg", "-y", "-i", concat_out, "-i", music_path,
             "-filter_complex", fc, "-map", "0:v", "-map", "[a]",
             "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", final_path])
    else:
        run(["ffmpeg", "-y", "-i", concat_out, "-c", "copy", final_path])

    shutil.rmtree(work_dir, ignore_errors=True)
    print(f"\n✅ Done: {final_path}  (~{total:.1f}s, {W}x{H})")

if __name__ == "__main__":
    main()
