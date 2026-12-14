"""Screen-record VibeCut Studio while BUILT DIFFERENT is set up and rendered.

Frames come from the browser's own screencast (the real rendered UI), saved as
JPEGs with timestamps. shots.json logs when each step happened and where its panel
sits in the frame, so the edit can crop and cut the inserts on the beat.

Usage: python record_ui.py VIBECUT_DIR CLIPS_DIR OUT_DIR
"""
import base64
import json
import os
import sys
import time

from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.dirname(__file__))
from make_mv import LYRICS, BRAND, VOICE_FADER, serve  # noqa: E402

vc, clips, out = sys.argv[1:4]
frames_dir = os.path.join(out, "frames")
os.makedirs(frames_dir, exist_ok=True)
for f in os.listdir(frames_dir):
    os.remove(os.path.join(frames_dir, f))
ZOOM = 1.5  # the screencast sends CSS pixels, so lay out at 1280x800 and zoom the page into a 1920x1200 viewport

CURSOR_JS = """() => {
  const c = document.createElement('div'); c.id = '__cur';
  c.style.cssText = 'position:fixed;left:0;top:0;width:22px;height:22px;margin:-11px 0 0 -11px;border-radius:50%;' +
    'border:2px solid #fff;background:rgba(227,200,143,.4);box-shadow:0 0 0 2px rgba(0,0,0,.35);z-index:99999;' +
    'pointer-events:none;transition:transform .4s cubic-bezier(.2,.8,.2,1);transform:translate(640px,420px)';
  document.body.appendChild(c);
  window.__move = (x, y) => { c.style.transform = `translate(${x}px,${y}px)` };
  window.__tap = () => { c.animate([{boxShadow:'0 0 0 0 rgba(227,200,143,.9)'},{boxShadow:'0 0 0 18px rgba(227,200,143,0)'}], {duration: 420}) };
}"""

srv, base = serve(vc)
frames, shots = [], []
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", args=["--autoplay-policy=no-user-gesture-required"])
    ctx = b.new_context(viewport={"width": 1920, "height": 1200}, accept_downloads=True)
    pg = ctx.new_page()
    pg.goto(base, wait_until="load")
    pg.evaluate("localStorage.clear()")
    pg.reload(wait_until="load")
    pg.evaluate(f"document.documentElement.style.zoom = {ZOOM}")
    pg.evaluate(CURSOR_JS)
    cdp = ctx.new_cdp_session(pg)
    first = []

    def on_frame(ev):
        ts = ev["metadata"]["timestamp"]
        if not first:
            first.append(ts)
        name = os.path.join(frames_dir, f"{len(frames):05d}.jpg")
        with open(name, "wb") as fh:
            fh.write(base64.b64decode(ev["data"]))
        frames.append((ts - first[0], name))
        try:
            cdp.send("Page.screencastFrameAck", {"sessionId": ev["sessionId"]})
        except Exception:
            pass

    cdp.on("Page.screencastFrame", on_frame)
    cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 92, "maxWidth": 1920, "maxHeight": 1200, "everyNthFrame": 1})
    wall0 = time.time()

    def rect(sel):
        r = pg.locator(sel).first.bounding_box()
        return [round(v) for v in (r["x"], r["y"], r["width"], r["height"])]

    def log(name, *sels):
        shots.append({"name": name, "t": round(time.time() - wall0, 3), "rects": {s: rect(s) for s in sels}})

    def point(sel):
        bb = pg.locator(sel).first.bounding_box()
        pg.evaluate(f"__move({(bb['x'] + bb['width'] / 2) / ZOOM}, {(bb['y'] + bb['height'] / 2) / ZOOM})")
        pg.wait_for_timeout(420)

    def click(sel, wait=0.4):
        point(sel)
        pg.evaluate("__tap()")
        pg.locator(sel).first.click()
        pg.wait_for_timeout(int(wait * 1000))

    pg.wait_for_timeout(800)
    # clips into the bin
    click('.template-button:has-text("Music video")', 0.6)
    pg.set_input_files("#fileInput", [os.path.join(clips, f) for f in sorted(os.listdir(clips))])
    pg.evaluate("() => { state.projectTitle = 'BUILT DIFFERENT'; state.previewTitle = 'Built different'; renderAll(); }")
    pg.evaluate("__move(330, 300)")
    log("bin", ".asset-bin", "#previewMedia")
    pg.wait_for_timeout(2400)
    # lyrics go in off camera, all but the last, which is typed on camera
    pg.locator('.deck-tab[data-panel="captionsPanel"]').click()
    while pg.locator("#captionList .caption-item").count() < len(LYRICS):
        pg.evaluate("() => { state.captions.push({time: '00:00', text: ''}); renderCaptions(); }")
    for i, (tc, text) in enumerate(LYRICS):
        row = pg.locator("#captionList .caption-item").nth(i)
        row.locator("input").nth(0).fill(tc)
        row.locator("input").nth(1).fill(text if i < len(LYRICS) - 1 else "")
    pg.evaluate("() => { state.clips = VibeCutMV.timelineClips(state); renderTimeline(); }")
    # the multi-track timeline
    pg.locator('.deck-tab[data-panel="timelinePanel"]').click()
    pg.evaluate("document.querySelector('.lower-deck').scrollIntoView({block: 'start'})")
    pg.wait_for_timeout(400)
    pg.evaluate("__move(520, 560)")
    log("timeline", "#timeline", "#ruler")
    pg.wait_for_timeout(2400)
    # the sequencer playing the groove
    click('.deck-tab[data-panel="soundPanel"]', 0.3)
    click("#playBeatButton", 0.1)
    log("sound", "#sequencer", "#waveCanvas")
    pg.wait_for_timeout(2600)
    click("#playBeatButton", 0.1)
    # type the last lyric
    click('.deck-tab[data-panel="captionsPanel"]', 0.3)
    last = f"#captionList .caption-item:nth-child({len(LYRICS)}) input:nth-child(2)"
    click(last, 0.1)
    log("captions", "#captionList")
    pg.locator(last).type(LYRICS[-1][1], delay=90)
    pg.wait_for_timeout(700)
    # mix: ride the vocal fader up
    click('.deck-tab[data-panel="mixPanel"]', 0.3)
    fader = "#mixer input[data-mix='0'][data-field='volume']"
    point(fader)
    log("mix", "#mixer")
    for v in range(76, int(VOICE_FADER) + 1):
        pg.locator(fader).fill(str(v))
        pg.wait_for_timeout(110)
    pg.wait_for_timeout(500)
    # brand colors, one swatch at a time
    click('.deck-tab[data-panel="exportPanel"]', 0.3)
    pg.select_option("#renderQualitySelect", "fast")
    pg.dispatch_event("#renderQualitySelect", "input")
    log("brand", ".delivery-inspector", ".brand-kit")
    for sel, val in BRAND.items():
        point(sel)
        pg.evaluate("__tap()")
        pg.locator(sel).fill(val)
        pg.wait_for_timeout(350)
    pg.wait_for_timeout(400)
    log("render_click", "#renderQueueButton", ".delivery-inspector")
    click("#renderQueueButton", 0.2)
    pg.wait_for_timeout(1000)
    # the program monitor shows the render as it records
    pg.evaluate("window.scrollTo(0, 0)")
    pg.wait_for_selector("#previewMedia canvas.mv-monitor", timeout=180000)
    pg.evaluate("__move(-50, -50)")
    log("monitor", "#previewMedia", ".preview-frame")
    pg.wait_for_timeout(16000)
    cdp.send("Page.stopScreencast")
    b.close()
srv.shutdown()

with open(os.path.join(out, "shots.json"), "w") as fh:
    json.dump({"scale": 1, "frames": [[round(t, 4), os.path.basename(n)] for t, n in frames], "shots": shots}, fh, indent=1)
print(len(frames), "frames;", [(s["name"], s["t"]) for s in shots])
