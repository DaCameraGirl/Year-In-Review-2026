"""Cut the BUILT DIFFERENT showcase: the music video VibeCut exported, with two short
inserts of the real VibeCut session cut in on the beat (the build and the break).
The soundtrack is VibeCut's own song WAV, lined up with the export by cross-correlation.

Usage: python assemble.py REC_DIR RENDER_DIR OUT.mp4 POSTER.webp
"""
import bisect
import json
import math
import os
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FF = r"C:\Users\enter\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.1-full_build\bin"
FFMPEG = os.path.join(FF, "ffmpeg")
rec, rdir, out, poster = sys.argv[1:5]
mv = os.path.join(rdir, "built-different-export.webm")
song = os.path.join(rdir, "built-different-song.wav")
W, H, FPS = 540, 960, 30
BPM = 100
BAR = 4 * 60 / BPM
DUR = 19 * BAR + 1.8
FW, FH = 1920, 1200
GOLD, INK, NAVY = (227, 200, 143), (243, 245, 249), (10, 16, 32)

meta = json.load(open(os.path.join(rec, "shots.json")))
times = [f[0] for f in meta["frames"]]
names = [os.path.join(rec, "frames", f[1]) for f in meta["frames"]]
shot = {s["name"]: s for s in meta["shots"]}
font = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 15)
font_big = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 21)


def box_on(name, sel, h, fx=0.5, fy=0.5):
    r = shot[name]["rects"][sel]
    w = h * 9 / 16
    cx, cy = r[0] + r[2] * fx, r[1] + r[3] * fy
    return (min(max(0, cx - w / 2), FW - w), min(max(0, cy - h / 2), FH - h), h)


ease = lambda k: k * k * (3 - 2 * k)
B = BAR / 4  # one beat
# (output start, shot, seconds after the logged moment, start box, end box, label)
INSERTS = [
    [(2 * BAR + 0 * B * 2, "bin", 0.3, box_on("bin", ".asset-bin", 1100, 0.5, 0.35), box_on("bin", "#previewMedia", 950), "Clips into the bin"),
     (2 * BAR + 1 * B * 2, "timeline", 0.2, box_on("timeline", "#timeline", 1000, 0.1), box_on("timeline", "#timeline", 960, 0.5), "Multi-track timeline"),
     (2 * BAR + 2 * B * 2, "sound", 0.4, box_on("sound", "#sequencer", 950, 0.25), box_on("sound", "#sequencer", 800, 0.6), "The sequencer writes the beat"),
     (2 * BAR + 3 * B * 2, "brand", 0.3, box_on("brand", ".brand-kit", 820), box_on("brand", ".brand-kit", 660), "Brand colors for the grade")],
    [(12 * BAR + 0 * B * 2, "mix", 0.3, box_on("mix", "#mixer", 900, 0.15), box_on("mix", "#mixer", 760, 0.2), "Mixing the vocal up"),
     (12 * BAR + 1 * B * 2, "captions", 0.2, box_on("captions", "#captionList", 820, 0.4, 0.9), box_on("captions", "#captionList", 680, 0.5, 0.95), "Lyrics timed to the bar"),
     (12 * BAR + 2 * B * 2, "render_click", 0.25, box_on("render_click", "#renderQueueButton", 760), box_on("render_click", "#renderQueueButton", 600), "Render"),
     (12 * BAR + 3 * B * 2, "monitor", float(os.environ.get("MONITOR_OFFSET", "3.5")), box_on("monitor", ".preview-frame", 1150), box_on("monitor", "#previewMedia", 820), "Rendering live in VibeCut")],
]
SHOT_LEN = 2 * B

frames_dir = os.path.join(rec, "ui")
if os.path.isdir(frames_dir):
    shutil.rmtree(frames_dir)
os.makedirs(frames_dir)
img_cache = {}


def ui_frame(t_out, plan):
    t0, name, off, b0, b1, label = plan
    since = t_out - t0
    src_t = shot[name]["t"] + off + since
    j = max(0, bisect.bisect_right(times, src_t) - 1)
    if names[j] not in img_cache:
        img_cache.clear()
        img_cache[names[j]] = Image.open(names[j]).convert("RGB")
    img = img_cache[names[j]]
    e = ease(min(1, since / SHOT_LEN))
    hi = b0[2] + (b1[2] - b0[2]) * e
    x = b0[0] + (b1[0] - b0[0]) * e
    y = b0[1] + (b1[1] - b0[1]) * e
    cx, cy = x + hi * 9 / 32, y + hi / 2
    h = hi / (1 + 0.07 * math.exp(-since / 0.1))  # beat punch on the cut
    w = h * 9 / 16
    x0, y0 = min(max(0, cx - w / 2), FW - w), min(max(0, cy - h / 2), FH - h)
    fr = img.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + w, y0 + h))
    # cool brand grade so the inserts sit inside the video
    fr = Image.blend(fr, Image.new("RGB", (W, H), NAVY), 0.12)
    d = ImageDraw.Draw(fr, "RGBA")
    d.rectangle((0, 0, W, 64), fill=(0, 0, 0, 150))
    d.text((32, 40), "VIBECUT STUDIO  ·  100 BPM  ·  A MINOR", font=font, fill=INK + (225,), anchor="lm")
    d.text((W - 32, 40), "EDITING", font=font, fill=GOLD + (255,), anchor="rm")
    tw = d.textlength(label, font=font_big)
    # The live render monitor contains the program's own lower-third captions.
    # Keep our process label above that protected caption area.
    label_y = 116 if name == "monitor" else H - 93
    d.rounded_rectangle((28, label_y - 25, 28 + tw + 40, label_y + 25), radius=14, fill=NAVY + (225,), outline=GOLD + (230,), width=2)
    d.text((48, label_y), label, font=font_big, fill=INK + (255,), anchor="lm")
    a = 0.6 * math.exp(-since / 0.07)
    if a > 0.02:
        fr = Image.blend(fr, Image.new("RGB", (W, H), (255, 248, 232)), a)
    return fr


segments = []
for k, insert in enumerate(INSERTS):
    start = insert[0][0]
    n = round(len(insert) * SHOT_LEN * FPS)
    seg_dir = os.path.join(frames_dir, str(k))
    os.makedirs(seg_dir, exist_ok=True)
    for i in range(n):
        t = start + i / FPS
        plan = [p for p in insert if p[0] <= t + 1e-6][-1]
        ui_frame(t, plan).save(os.path.join(seg_dir, f"{i:04d}.png"))
    segments.append((start, start + n / FPS, seg_dir))
print("inserts", [(round(a, 3), round(b, 3)) for a, b, _ in segments])


def pcm(path, rate=8000):
    raw = subprocess.run([FFMPEG, "-v", "error", "-i", path, "-ac", "1", "-ar", str(rate), "-t", "14", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


# where the song starts inside the export: cross-correlate onset envelopes
a, s = pcm(mv), pcm(song)
env = lambda x: np.maximum(0, np.diff(np.abs(x).reshape(-1, 8).mean(axis=1), prepend=0))
ea, es = env(a[: len(a) // 8 * 8]), env(s[: len(s) // 8 * 8])
corr = np.correlate(ea, es[: len(es) - 1000], mode="valid")
lag = int(np.argmax(corr[:1000]))
onset = lag * 8 / 8000
print(f"song starts {onset:.3f}s into the export (correlation peak {corr[lag] / corr.max():.2f})")

# picture: export, inserts, export, inserts, export; all trims in song time + onset
parts, fc, idx = [], [], 2
cuts = [0.0]
for st, en, _ in segments:
    cuts += [st, en]
cuts.append(DUR)
inputs = ["-i", mv, "-i", song]
labels = []
for i in range(0, len(cuts) - 1):
    a0, a1 = cuts[i], cuts[i + 1]
    if i % 2 == 0:
        fc.append(f"[0:v]trim=start={onset + a0:.4f}:end={onset + a1:.4f},setpts=PTS-STARTPTS,fps={FPS},scale={W}:{H}:flags=lanczos,format=yuv420p[p{i}]")
    else:
        inputs += ["-framerate", str(FPS), "-i", os.path.join(segments[i // 2][2], "%04d.png")]
        fc.append(f"[{idx}:v]format=yuv420p[p{i}]")
        idx += 1
    labels.append(f"[p{i}]")
fc.append(f"{''.join(labels)}concat=n={len(labels)}:v=1:a=0[v]")
fc.append(f"[1:a]atrim=0:{DUR:.3f},afade=t=out:st={DUR - 0.5:.2f}:d=0.5[a]")
cmd = [FFMPEG, "-v", "error", "-y", *inputs, "-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]", "-t", f"{DUR:.3f}",
       "-c:v", "libx264", "-profile:v", "high", "-preset", "slow", "-crf", "23", "-pix_fmt", "yuv420p", "-r", str(FPS),
       "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-movflags", "+faststart", out]
subprocess.run(cmd, check=True)
pt = float(os.environ.get("POSTER_T", "2.0"))
subprocess.run([FFMPEG, "-v", "error", "-y", "-ss", f"{pt:.2f}", "-i", out, "-frames:v", "1", "-c:v", "libwebp", "-quality", "82", poster], check=True)
print("wrote", out, os.path.getsize(out) // 1024, "KB;", poster, os.path.getsize(poster) // 1024, "KB")
