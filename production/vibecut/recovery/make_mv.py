"""Make BUILT DIFFERENT in VibeCut Studio: load the Music video template, add the clips,
type the lyrics into the caption editor, set the brand colors and the vocal fader, save
the project JSON, then press Render and keep the WebM VibeCut exports.

Usage: python make_mv.py VIBECUT_DIR CLIPS_DIR OUT_DIR [quality]
"""
import functools
import http.server
import json
import os
import sys
import threading
import time

from playwright.sync_api import sync_playwright

vc, clips, out = sys.argv[1:4]
quality = sys.argv[4] if len(sys.argv) > 4 else "balanced"
os.makedirs(out, exist_ok=True)

LYRICS = [("00:10", "I built this world"), ("00:14", "from a blank screen"), ("00:19", "every frame is mine"),
          ("00:24", "no templates"), ("00:34", "built different"), ("00:38", "this is 2026"), ("00:43", "watch me build")]
BRAND = {"#brandBaseInput": "#0a1020", "#brandPrimaryInput": "#4a78ff", "#brandAccentInput": "#e3c88f"}
VOICE_FADER = "84"


def serve(root):
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=root))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_port}/"


def setup(pg):
    """Everything below goes through VibeCut's own controls, except the project title, which has no field."""
    pg.locator(".template-button", has_text="Music video").click()
    pg.set_input_files("#fileInput", [os.path.join(clips, f) for f in sorted(os.listdir(clips))])
    pg.evaluate("() => { state.projectTitle = 'BUILT DIFFERENT'; state.previewTitle = 'Built different'; renderAll(); }")
    # lyrics: add rows until there are enough, then type time and text into each
    pg.locator('.deck-tab[data-panel="captionsPanel"]').click()
    while pg.locator("#captionList .caption-item").count() < len(LYRICS):
        pg.evaluate("() => { state.captions.push({time: '00:00', text: ''}); renderCaptions(); }")
    for i, (tc, text) in enumerate(LYRICS):
        row = pg.locator("#captionList .caption-item").nth(i)
        row.locator("input").nth(0).fill(tc)
        row.locator("input").nth(1).fill(text)
    pg.evaluate("() => { state.clips = VibeCutMV.timelineClips(state); renderTimeline(); }")
    # mix: lift the vocal
    pg.locator('.deck-tab[data-panel="mixPanel"]').click()
    pg.locator("#mixer input[data-mix='0'][data-field='volume']").fill(VOICE_FADER)
    # delivery: brand colors and preset
    pg.locator('.deck-tab[data-panel="exportPanel"]').click()
    for sel, val in BRAND.items():
        pg.locator(sel).fill(val)
    pg.select_option("#renderQualitySelect", quality)
    pg.dispatch_event("#renderQualitySelect", "input")


if __name__ == "__main__":
    srv, base = serve(vc)
    with sync_playwright() as p:
        b = p.chromium.launch(channel="msedge", args=["--autoplay-policy=no-user-gesture-required"])
        ctx = b.new_context(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(base, wait_until="load")
        pg.evaluate("localStorage.clear()")
        pg.reload(wait_until="load")
        setup(pg)
        st = pg.evaluate("() => ({captions: state.captions, brand: state.brandKit, voice: state.mixer[0].volume, bpm: state.bpm, mode: state.renderSettings.mode})")
        print("project:", json.dumps(st))
        with pg.expect_download() as dl:
            pg.locator("#downloadProjectButton").click()
        dl.value.save_as(os.path.join(out, "built-different.vibecut.json"))
        with pg.expect_download(timeout=120000) as dl:
            pg.locator("#exportSongButton").click()
        dl.value.save_as(os.path.join(out, "built-different-song.wav"))
        t0 = time.time()
        with pg.expect_download(timeout=300000) as dl:
            pg.locator("#renderQueueButton").click()
        name = os.path.join(out, "built-different-export.webm")
        dl.value.save_as(name)
        print(f"rendered in {time.time() - t0:.1f}s -> {name} ({os.path.getsize(name) // 1024} KB)")
        print("encoder:", pg.evaluate("() => VibeCutMV.render.lastStats || 'realtime'"))
        print("page errors:", errs or "none")
        b.close()
    srv.shutdown()
