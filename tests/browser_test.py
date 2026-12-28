"""Automated browser tests for the 2026 Year in Review.

Runs the page in Microsoft Edge through Playwright, mostly as an emulated
iPhone with real touch input, so creature rotation, carousel swipes and video
playback get checked without anyone testing by hand.

    python tests/browser_test.py                 # serves this folder locally
    python tests/browser_test.py --base https://dacameragirl.github.io/Year-In-Review-2026/

    python tests/browser_test.py --part tour     # one independent part: core, desktop, tour, mobile or full

Needs: pip install playwright (Edge is used as the browser, no download).
"""
import argparse
import functools
import http.server
import os
import re
import sys
import threading
import time
from pathlib import Path

from playwright.sync_api import TimeoutError as PlaywrightTimeout, sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IGNORED_CONSOLE = ("Tracking Prevention", "GL Driver Message", "GPU stall", "WebGL")
# Independent sections, each with its own browser context, so they can run side by side.
PARTS = ("core", "desktop", "tour", "mobile", "full")
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""), flush=True)


def serve():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        range_length = None

        def log_message(self, *a):
            pass

        def send_head(self):
            # Match the byte-range behavior of Pages when the reel seeks into an MP4.
            self.range_length = None
            path = Path(self.translate_path(self.path))
            match = re.fullmatch(r"bytes=(\d+)-(\d*)", self.headers.get("Range", ""))
            if path.suffix != ".mp4" or not match or not path.is_file():
                return super().send_head()
            size = path.stat().st_size
            start = int(match[1])
            end = min(int(match[2]), size - 1) if match[2] else size - 1
            if start > end:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.end_headers()
                return None
            media = path.open("rb")
            media.seek(start)
            self.range_length = end - start + 1
            self.send_response(206)
            self.send_header("Content-Type", "video/mp4")
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            self.send_header("Content-Length", str(self.range_length))
            self.end_headers()
            return media

        def copyfile(self, source, outputfile):
            if self.range_length is None:
                return super().copyfile(source, outputfile)
            remaining = self.range_length
            while remaining:
                data = source.read(min(remaining, 64 * 1024))
                if not data:
                    break
                outputfile.write(data)
                remaining -= len(data)

    handler = functools.partial(Quiet, directory=ROOT)
    class Server(http.server.ThreadingHTTPServer):
        request_queue_size = 128  # the page opens many media requests at once

        def handle_error(self, request, client_address):
            pass  # browsers hang up on videos they no longer need
    srv = Server(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_port}/"


def swipe(page, x0, y0, x1, y1, steps=14):
    """A real touch drag through the DevTools protocol."""
    cdp = page.context.new_cdp_session(page)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x0, "y": y0}]})
    for i in range(1, steps + 1):
        cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [
            {"x": x0 + (x1 - x0) * i / steps, "y": y0 + (y1 - y0) * i / steps}]})
        time.sleep(0.016)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    cdp.detach()


def center(page, selector):
    page.locator(selector).first.scroll_into_view_if_needed()
    time.sleep(0.4)
    b = page.locator(selector).first.bounding_box()
    return b["x"] + b["width"] / 2, b["y"] + b["height"] / 2


def ring_angle(page):
    t = page.eval_on_selector("#ring", "e => e.style.transform")
    return float(re.findall(r"rotateY\((-?[\d.]+)deg\)", t)[-1])


def video_playing(page, selector, wait=3.0):
    end = time.time() + wait + 6
    time.sleep(wait)
    while time.time() < end:
        st = page.eval_on_selector(selector, "v => [v.paused, v.currentTime, v.readyState]")
        if not st[0] and st[1] > 0.3:
            return True, st
        time.sleep(0.5)
    return False, st


def settle(page, expression, timeout=5000):
    """Give the page a bounded time to reach a state; the check that follows still decides."""
    try:
        page.wait_for_function(expression, timeout=timeout)
    except PlaywrightTimeout:
        pass


def close_spot(page):
    page.locator("#spot .x").tap()
    page.wait_for_selector("#spot", state="hidden", timeout=4000)


def run(base, parts):
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
        phone = p.devices["iPhone 13"]
        errors = []

        if "core" in parts:
            # 1. opening sequence and skip
            ctx = browser.new_context(**phone)
            page = ctx.new_page()
            page.on("console", lambda m: m.type == "error" and not m.text.startswith(IGNORED_CONSOLE) and errors.append(m.text))
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(base, wait_until="domcontentloaded")
            check("intro shows on first visit", page.locator("#intro").is_visible())
            page.locator("#iskip").tap(force=True)
            page.wait_for_selector("#intro", state="detached", timeout=4000)
            check("skip removes the intro", page.locator("#intro").count() == 0)
            page.reload(wait_until="load")
            check("intro shows once per visit", page.locator("#intro").count() == 0)
            check("no sideways scrolling on a phone",
                  page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1"),
                  str(page.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")))

            # 2. carousel: arrows, touch swipe, tap a poster to play
            page.evaluate("document.documentElement.style.scrollBehavior='auto'; scrollTo(0,0)")
            time.sleep(0.5)
            page.locator("#now").scroll_into_view_if_needed()
            time.sleep(0.4)
            check("gallery controls clear the front poster", page.evaluate(
                "document.querySelector('.panel.on .front').getBoundingClientRect().bottom <= "
                "document.querySelector('#now').getBoundingClientRect().top"))
            before, b_ang = page.inner_text("#nowT"), ring_angle(page)
            page.locator("#rnext").tap()
            time.sleep(1.6)
            after, a_ang = page.inner_text("#nowT"), ring_angle(page)
            check("carousel next arrow changes the project", before != after, f"{before} -> {after}, {b_ang:.1f} -> {a_ang:.1f} deg")
            x, y = center(page, "#stage")
            top = page.evaluate("scrollY")
            swipe(page, x, y, x, y - 100)
            check("vertical gallery swipe scrolls the page without spinning",
                  page.evaluate("scrollY") > top and abs(ring_angle(page) - a_ang) < 2)
            page.evaluate("(top) => scrollTo(0, top)", top)
            x, y = center(page, "#stage")
            a0 = ring_angle(page)
            swipe(page, x + 120, y - 40, x - 120, y - 40)
            a1 = ring_angle(page)
            check("touch swipe spins the carousel", abs(a1 - a0) > 30, f"{a0:.0f} -> {a1:.0f} deg")
            time.sleep(4.5)
            page.locator("#nowGo").tap()
            page.wait_for_selector("#spot", state="visible", timeout=4000)
            if page.locator("#spotM video").count():
                ok, st = video_playing(page, "#spotM video")
                check("carousel Watch plays the episode", ok, str(st))
            else:
                check("carousel Watch opens the poster", page.locator("#spotM img").count() == 1)
            check("gallery dialog focuses Close and isolates the page", page.evaluate(
                "document.activeElement.matches('#spot .x') && document.querySelector('main').inert"))
            close_spot(page)
            check("closing the gallery dialog returns focus to Watch", page.evaluate(
                "document.activeElement.id === 'nowGo' && !document.querySelector('main').inert"))
            time.sleep(0.6)
            px, py = page.evaluate("(() => {const r=document.querySelector('.panel.on .face.front').getBoundingClientRect();return [r.x+r.width/2, r.y+r.height/2]})()")
            page.touchscreen.tap(px, py)
            page.wait_for_selector("#spot", state="visible", timeout=4000)
            check("tapping the front poster opens the player", page.locator("#spot").is_visible())
            close_spot(page)

            # 3. episode reel
            page.locator("#reel .episode-play").first.scroll_into_view_if_needed()
            page.locator("#reel .episode-play").first.tap()
            ok, st = video_playing(page, "#reel .vid video")
            check("episode plays on tap", ok, str(st))
            page.locator("#reel .episode-play").first.tap()
            check("episode count", page.locator("#reel .vid").count() == 20, str(page.locator("#reel .vid").count()))

            # The replacement VibeCut master is the third episode. Exercise that exact
            # asset instead of relying on the generic first-card playback check above.
            vibe_box = page.locator("#reel .vid").nth(2)
            vibe = vibe_box.locator("video")
            vibe_box.scroll_into_view_if_needed()
            page.wait_for_function("document.querySelector('#reel .vid:nth-child(3) video').poster")
            check("VibeCut episode uses the new master and poster",
                  (vibe.get_attribute("src") or "").endswith("assets/v/vibecut.mp4")
                  and (vibe.get_attribute("poster") or "").endswith("assets/p/vibecut.webp"))
            vibe_box.locator(".episode-play").tap()
            ok, st = video_playing(page, "#reel .vid:nth-child(3) video")
            check("VibeCut episode plays with audio", ok and not vibe.evaluate("v => v.muted") and vibe.evaluate("v => v.volume") > 0, str(st))
            duration = vibe.evaluate("v => v.duration")
            check("VibeCut master is 45 to 60 seconds", 45 <= duration <= 60, f"{duration:.3f}s")
            vibe_box.locator(".episode-play").tap()
            check("VibeCut episode pauses", vibe.evaluate("v => v.paused"))
            vibe_box.locator(".episode-play").tap()
            resumed, st = video_playing(page, "#reel .vid:nth-child(3) video", wait=0.4)
            check("VibeCut episode resumes", resumed, str(st))

            vibe_box.locator(".episode-cc").tap()
            page.wait_for_selector("#spot", state="visible", timeout=4000)
            check("opening the player pauses the inline episode", vibe.evaluate("v => v.paused"))
            modal = page.locator("#spotM video")
            page.wait_for_function("document.querySelector('#spotM video')?.readyState >= 1", timeout=15000)
            controls = modal.evaluate("v => { v.volume = .35; return [v.controls, v.volume, v.muted, v.duration] }")
            check("VibeCut modal exposes playback and audio controls",
                  controls[0] and abs(controls[1] - .35) < .01 and not controls[2] and 45 <= controls[3] <= 60,
                  str(controls))
            page.wait_for_function("document.querySelector('#spotM track')?.readyState === 2")
            check("CC opens with the English caption track showing",
                  modal.evaluate("v => v.textTracks[0].mode === 'showing'"))
            page.locator("#spotTranscript summary").tap()
            cue = page.locator("#spotTranscript li", has_text="Every frame is mine")
            cue.wait_for()
            modal.evaluate("v => v.pause()")
            cue.locator("button").tap()
            check("transcript displays the production lyric and seeks the video",
                  abs(modal.evaluate("v => v.currentTime") - 19) < .3)
            close_spot(page)

            # 4. short film and Primal Kingdom clip
            page.locator(".film").first.scroll_into_view_if_needed()
            page.locator(".film").first.tap()
            ok, st = video_playing(page, "#spotM video")
            check("short film plays on tap", ok, str(st))
            check("no empty link button under films", not page.locator("#spotA").is_visible())
            close_spot(page)
            page.locator(".pkc").first.scroll_into_view_if_needed()
            page.locator(".pkc").first.tap()
            ok, st = video_playing(page, "#spotM video")
            check("Primal clip plays wide", ok and page.locator("#spotM.wide").count() == 1, str(st))
            close_spot(page)

            # 5. creature rotation by touch
            card = '.mcard[data-m="mantis_shrimp"]'
            page.locator(card + " button.btn").scroll_into_view_if_needed()
            page.locator(card + " button.btn").tap()
            page.wait_for_function(f"(() => {{const m=document.querySelector('{card} model-viewer');return m && m.loaded}})()", timeout=60000)
            page.eval_on_selector(card + " model-viewer", "m => {m.autoRotate=false;m.removeAttribute('auto-rotate');m.interpolationDecay=10}")
            time.sleep(0.8)
            th0 = page.eval_on_selector(card + " model-viewer", "m => m.getCameraOrbit().theta")
            mx, my = center(page, card + " model-viewer")
            swipe(page, mx - 110, my, mx + 110, my, steps=18)
            time.sleep(1.2)
            th1 = page.eval_on_selector(card + " model-viewer", "m => m.getCameraOrbit().theta")
            check("touch drag rotates the creature", abs(th1 - th0) > 0.2, f"theta {th0:.2f} -> {th1:.2f}")
            anims = page.eval_on_selector(card + " model-viewer", "m => m.availableAnimations.length")
            check("creature animations load", anims >= 1, f"{anims} animations")

            # 6. GitHub sky
            page.locator("#skycv").scroll_into_view_if_needed()
            time.sleep(0.6)
            page.focus("#skycv")
            page.keyboard.press("ArrowRight")
            tip = page.inner_text("#skytip")
            check("sky star shows its repo", "Made" in tip, tip.replace("\n", " | "))
            page.locator("h2:has-text('My GitHub sky')").tap()
            check("tapping away closes the star card", page.locator("#skytip").is_hidden())
            page.focus("#skycv"); page.keyboard.press("ArrowRight")
            time.sleep(0.3)
            sx, sy = page.eval_on_selector("#skytip", "t => [+t.dataset.x, +t.dataset.y]")
            page.keyboard.press("Escape")
            page.evaluate(f"document.documentElement.style.scrollBehavior='auto';"
                          f"scrollBy(0, document.getElementById('skyc').getBoundingClientRect().top + {sy} - innerHeight / 2)")
            time.sleep(0.3)
            bb = page.locator("#skyc").bounding_box()
            page.touchscreen.tap(bb["x"] + sx, bb["y"] + sy)
            check("tapping a star opens its card", page.locator("#skytip").is_visible())
            count = page.evaluate("document.querySelectorAll('#skylist li').length")
            check("sky lists named repos", count > 80, f"{count} named")
            page.locator("#cons button", has_text="The Arcade").tap()
            time.sleep(1.4)
            check("constellation lights up with its story", "Solitaire came first" in page.inner_text("#conscap")
                  and page.get_attribute("#cons button[data-c='0']", "aria-pressed") == "true")

            # 6b. documentary chapters: builder, exhibition, reel, behind the build
            page.evaluate("document.documentElement.style.scrollBehavior='auto'")
            for k in range(5):
                page.locator(f"#chap li >> nth={k}").scroll_into_view_if_needed(); time.sleep(0.35)
            time.sleep(1.2)
            check("builder chapters wipe in", page.locator("#chap li.in").count() == 5, str(page.locator("#chap li.in").count()))
            page.locator("#exst").scroll_into_view_if_needed(); time.sleep(1.5)
            bb = page.locator("#exst").bounding_box()
            swipe(page, bb["x"] + bb["width"] * .85, bb["y"] + bb["height"] * .3, bb["x"] + bb["width"] * .15, bb["y"] + bb["height"] * .3)
            time.sleep(2.5)
            check("swiping the exhibition opens the next room", page.text_content("#extx h3") == "RetroArcade Grand", page.text_content("#extx h3"))
            ok = page.evaluate("(()=>{const v=document.querySelector('#exst .exm.cur video');return !!v&&!v.paused&&v.currentTime>0})()")
            check("exhibition room footage plays", ok)
            page.locator("#exnav button", has_text="Marisela").tap(); time.sleep(1.4)
            check("Marisela's Market room links to the live app", (page.get_attribute("#extx a", "href") or "") == "https://mariselasmarket.com")
            page.locator("#rl").scroll_into_view_if_needed()
            reel_durs = page.evaluate("window.yr26reel.durations()")
            check("default highlight reel <= 50s while full length reel preserved",
                  page.evaluate("window.yr26reel.mode() === 'highlight'") and reel_durs["highlight"] <= 50.0 and reel_durs["full"] > 60.0 and "Watch full length reel" in page.inner_text("#rlfull"),
                  str(reel_durs))
            page.locator("#rlgo").tap(); time.sleep(2.5)
            c1 = page.text_content("#rlcap b")
            playing = page.evaluate("[...document.querySelectorAll('#rl video')].some(v=>!v.paused&&v.currentTime>0)")
            time.sleep(2.5)
            c2 = page.text_content("#rlcap b")
            check("the reel plays and cuts between clips", playing and c1 != c2, f"{c1} -> {c2}")
            page.locator("#rlpp").tap()
            check("the reel pauses", page.get_attribute("#rlpp", "aria-label") == "Resume the reel")
            page.evaluate("window.yr26reel.stop()")
            page.wait_for_selector("#rlfull", state="visible", timeout=4000)
            page.locator("#rlfull").tap()
            page.wait_for_function("window.yr26reel.mode() === 'full' && document.querySelector('#rlov').hidden === true", timeout=4000)
            check("Watch full length reel plays the preserved 65s cut",
                  page.evaluate("window.yr26reel.mode() === 'full' && window.yr26reel.durations().highlight <= 50.0 && window.yr26reel.durations().full > 60.0"))
            check("links point to the full documentary showcase",
                  all(page.get_attribute(sel, "href") == "https://dacameragirl.github.io/DaCameraGirl-2026-Documentary/"
                      and "Watch the full documentary" in page.inner_text(sel)
                      for sel in ["#heroDoc", "#rlDoc", "#finDoc"]))
            page.locator("#rlpp").tap()
            page.locator("#bbtr").scroll_into_view_if_needed()
            page.locator("#bbtr button[data-s='2']").tap()
            page.locator("#bbm").scroll_into_view_if_needed(); time.sleep(2)
            ok = page.evaluate("(()=>{const v=document.querySelector('#bbm video.on');return !!v&&!v.paused})()")
            check("behind the build step plays its footage", ok and page.text_content("#bbt h3") == "Play")
            page.locator("#bbtabs button", has_text="RetroArcade").tap(); time.sleep(0.8)
            check("behind the build switches projects", page.text_content("#bbt h3") == "Solitaire")
            page.locator("#bbtabs button", has_text="VibeCut").tap()
            check("VibeCut deep dive shows the production footage still and ledger",
                  page.locator("#bbm img.on").get_attribute("src").endswith("vibecut-timeline.webp")
                  and "PRODUCTION_LEDGER.md" in page.get_attribute("#bbref a:last-child", "href"))
            page.locator("#bbtabs button[aria-selected='true']").focus()
            page.keyboard.press("ArrowRight")
            check("keyboard reaches the annotator build and its local workflow",
                  page.locator("#bbtabs button[aria-selected='true']").inner_text() == "AI Video Annotator"
                  and page.text_content("#bbt h3") == "Start with footage")
            check("the annotator uses a real still until the viewer requests the narrated film",
                  page.locator("#bbm img.on").get_attribute("src").endswith("warehouse-input.webp")
                  and page.locator("#bbm video.on").count() == 0)
            page.locator("#cons").scroll_into_view_if_needed()
            page.locator("#cdisc").tap(); time.sleep(1)
            check("discover a project opens a star", page.locator("#skytip").is_visible(), page.inner_text("#skytip").split("\n")[0])
            page.locator("#cons").scroll_into_view_if_needed()
            page.locator("#ctour").tap(); time.sleep(0.5)
            k1 = page.inner_text("#conscap"); time.sleep(4.8); k2 = page.inner_text("#conscap")
            check("the constellation tour moves on by itself", page.get_attribute("#ctour", "aria-pressed") == "true" and k1 != k2)
            page.locator("#ctour").tap()

            # 7. journey and sound
            page.locator("#jr li").last.scroll_into_view_if_needed()
            time.sleep(0.8)
            check("journey lights up as you scroll", page.locator("#jr li.lit").count() >= 8, str(page.locator("#jr li.lit").count()))
            page.evaluate("document.getElementById('beastx').scrollIntoView({block:'center'})"); time.sleep(4.2)
            check("the Beast powers up", "s4" in (page.get_attribute("#beastx", "class") or "") and page.text_content("#bst") == "Ready for the next chapter")
            check("the Beast milestone is dated Dec 9", "Unleashing the Beast: Building the Next Chapter" in page.inner_text("#jr li.beast")
                  and page.text_content("#jr li.beast time") == "Dec 9")
            page.locator(".jt[data-f='primal-kingdom']").scroll_into_view_if_needed()
            page.locator(".jt[data-f='primal-kingdom']").tap()
            ok, st = video_playing(page, "#spotM video")
            check("journey frame plays its film", ok, str(st))
            close_spot(page)
            # sound is on by default and the visitor's first tap anywhere starts it, so it is already playing by now
            check("sound is on after the first taps", page.get_attribute("#snd", "aria-pressed") == "true")
            page.locator("#snd").tap()
            check("sound button turns sound off", page.get_attribute("#snd", "aria-pressed") == "false")
            page.locator("#snd").tap()
            settle(page, "document.getElementById('snd').getAttribute('aria-pressed') === 'true'")
            check("sound turns on with a tap", page.get_attribute("#snd", "aria-pressed") == "true")
            # phones use the dock's volume control; the corner slider would cover the page there
            page.locator("#tourVolBtn").tap()
            page.locator("#dockVol").fill("30")
            check("volume slider shows while sound is on", page.locator("#dockVol").is_visible() and page.input_value("#vol") == "30"
                  and page.evaluate("window.yr26snd.getVol() === 30") and page.locator("#sndv").is_hidden())
            page.locator("#tourVolBtn").tap()
            time.sleep(1)
            page.locator("#snd").tap()
            check("sound turns back off", page.get_attribute("#snd", "aria-pressed") == "false")

            # 8. finale
            pre = page.eval_on_selector_all("#ach .big", "e => e.map(x => [x.textContent, x.previousElementSibling && x.previousElementSibling.className === 'sr' ? x.previousElementSibling.textContent : null])")
            check("finale numbers are real before the count runs, for screen readers and unscrolled renders",
                  [p[1] for p in pre] == ["140", "24", "14", "2", "525"] and [p[0] for p in pre] == ["140", "24", "14", "2", "525"], str(pre))
            page.locator("#ach").scroll_into_view_if_needed()
            time.sleep(2.8)
            nums = page.eval_on_selector_all("#ach .big", "e => e.map(x => x.textContent)")
            check("finale counters finish on real numbers", nums == ["140", "24", "14", "2", "525"], str(nums))
            page.locator("#odo").scroll_into_view_if_needed()
            time.sleep(2.4)
            dy = page.eval_on_selector("#odo .dg i", "e => getComputedStyle(e).transform")
            check("2026 rolls over to 2027", "odo" and page.locator("#odo.go").count() == 1 and dy != "none", dy)
            check("2027 preview names what's next", page.text_content("#nu") in ["RetroArcade 3D", "Music Mash Lab, made at home", "Chase’s Haunt After Dark", "Year two of my master’s", "Everything built on the Beast"])
            page.locator("#credits").scroll_into_view_if_needed()
            y0 = page.eval_on_selector("#credits .roll", "e => e.getBoundingClientRect().top")
            time.sleep(1.5)
            y1 = page.eval_on_selector("#credits .roll", "e => e.getBoundingClientRect().top")
            check("end credits roll", y1 < y0 - 5, f"{y0:.0f} -> {y1:.0f}")
            # phones hand the card to the share sheet; stub it and inspect what it gets
            page.evaluate("""() => { window.__shared = null;
                Object.defineProperty(navigator, 'canShare', {configurable: true, value: d => !!(d && d.files)});
                Object.defineProperty(navigator, 'share', {configurable: true, value: async d => { const f = d.files[0];
                    window.__shared = {name: f.name, type: f.type, size: f.size, text: d.text} }}) }""")
            page.locator("#ach button").nth(4).scroll_into_view_if_needed()
            page.locator("#ach button").nth(4).tap()
            page.wait_for_function("window.__shared", timeout=15000)
            sh = page.evaluate("window.__shared")
            check("phone share sheet gets the 525 hours card as a PNG", sh["name"] == "my-2026-hours.png" and sh["type"] == "image/png"
                  and sh["size"] > 50000 and sh["text"].startswith("525 hours"), str(sh))
            ctx.close()

        if "desktop" in parts:
            # 9. desktop: share card download, intro off with reduced motion
            ctx = browser.new_context(viewport={"width": 1400, "height": 900}, accept_downloads=True)
            page = ctx.new_page()
            page.add_init_script("Object.defineProperty(navigator, 'canShare', {value: undefined})")
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(base + "?skipintro", wait_until="load")
            page.evaluate("window.yr26tour?.pause()")
            page.locator("#ach button").first.scroll_into_view_if_needed()
            with page.expect_download(timeout=15000) as dl:
                page.locator("#ach button").first.click()
            path = dl.value.path()
            size = os.path.getsize(path)
            check("share card downloads as an image", dl.value.suggested_filename.endswith(".png") and size > 50000,
                  f"{dl.value.suggested_filename} {size // 1024} KB")

            # family spotlight on hover, project list size
            page.locator("#frame").scroll_into_view_if_needed()
            time.sleep(1.5)  # let the section finish sliding in so the card stays under the mouse
            page.hover(".who [data-fx='71']")
            time.sleep(0.9)
            check("hovering a name spotlights them with an intro", page.locator("#lens.on").count() == 1 and page.text_content("#l3 b") == "Cheetah"
                  and "Guide" in page.text_content("#l3 small"))
            n = page.evaluate("document.querySelectorAll('#grid .pj').length")
            check("projects grid shows all projects", n == 71, f"{n} projects")

            # 10. keyboard: Enter on the Next button moves on, arrow keys spin the ring
            page.evaluate("document.documentElement.style.scrollBehavior='auto'; scrollTo(0, 0)")
            t0 = page.text_content("#nowT")
            page.focus("#rnext")
            page.keyboard.press("Enter")
            for _ in range(30):
                if page.text_content("#nowT") != t0:
                    break
                time.sleep(0.1)
            check("Enter on Next moves the carousel", page.text_content("#nowT") != t0 and page.locator("#spot").is_hidden(),
                  f"{t0} -> {page.text_content('#nowT')}")
            time.sleep(1.5)  # let the Enter move finish gliding
            page.focus("#stage")
            t1, a0 = page.text_content("#nowT"), ring_angle(page)
            page.keyboard.press("ArrowRight")
            for _ in range(30):
                if page.text_content("#nowT") != t1:
                    break
                time.sleep(0.1)
            time.sleep(1)
            step = 360 / page.locator("#ring .panel").count()
            moved = abs(ring_angle(page) - a0)
            check("arrow key moves one poster", page.text_content("#nowT") != t1 and abs(moved - step) < step * 0.4,
                  f"{t1} -> {page.text_content('#nowT')}, {moved:.1f} of {step:.1f} deg")
            check("page has one main landmark", page.locator("main").count() == 1)
            ctx.close()
            ctx = browser.new_context(reduced_motion="reduce", **phone)
            page = ctx.new_page()
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(base, wait_until="load")
            check("reduced motion skips the intro", page.locator("#intro").count() == 0)
            check("reduced motion shows guided tour launcher", page.locator("#tourStartBtn").is_visible())
            page.locator("#tourStartBtn").tap()
            time.sleep(0.5)
            check("reduced motion guided tour runs cleanly", page.evaluate("window.yr26tour.playing()"))
            page.locator("#tourNext").tap()
            time.sleep(0.4)
            check("reduced motion manual next jumps immediately", page.evaluate("window.yr26tour.chapter().index === 1"))
            ctx.close()

        if "tour" in parts:
            # 11. auto-starting guided cinema: auto-intro -> 7 chapter highlight edition -> sound fallback -> fluid orbit -> natural pace reel -> full showcase chapters -> controls -> replay
            ctx = browser.new_context(viewport={"width": 1366, "height": 840})
            page = ctx.new_page()
            page.on("console", lambda m: m.type == "error" and not m.text.startswith(IGNORED_CONSOLE) and errors.append(m.text))
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(base, wait_until="domcontentloaded")
            check("opening titles play without requiring an Enter button",
                  page.locator("#intro").is_visible() and page.locator("#ienter").count() == 0 and page.locator("#iskip").is_visible())
            page.wait_for_selector("#intro", state="detached", timeout=9000)
            check("visual journey begins automatically after opening titles",
                  page.evaluate("window.yr26tour.playing() && window.yr26snd.on()")
                  and page.locator("#cinemaDock").is_visible())
            if page.evaluate("window.yr26snd.isBlocked()"):
                check("discreet sound-enable control surfaces when browser blocks audio",
                      page.locator("#snd.blocked").is_visible() and page.locator("#tourMute.blocked").is_visible())
                page.locator("#tourMute").click()
                # starting the audio device takes longer on a busy machine
                settle(page, "!window.yr26snd.isBlocked()")
                check("discreet sound control enables audio without interrupting tour",
                      not page.evaluate("window.yr26snd.isBlocked()") and not page.evaluate("window.yr26snd.isMuted()") and page.evaluate("window.yr26tour.playing()"))
            first_poster = page.inner_text("#nowT")
            a_start = ring_angle(page)
            time.sleep(1.1)
            a_mid = ring_angle(page)
            check("guided tour smoothly orbits 3D gallery frames",
                  abs(a_mid - a_start) > 6 and "Frame" in page.inner_text("#tourName"),
                  f"{a_start:.1f} -> {a_mid:.1f} deg ({page.inner_text('#tourName')})")

            # pause, resume, mute, volume, prev/next, chapter menu
            page.locator("#tourToggle").click()
            check("dock pauses guided tour", page.evaluate("window.yr26tour.paused()"))
            page.locator("#tourToggle").click()
            check("dock resumes guided tour", page.evaluate("window.yr26tour.playing()"))
            page.locator("#tourMute").click()
            check("dock mutes sound", page.evaluate("window.yr26snd.isMuted()") and page.get_attribute("#snd", "aria-pressed") == "false")
            page.locator("#tourMute").click()
            settle(page, "!window.yr26snd.isMuted()")
            check("dock unmutes sound", not page.evaluate("window.yr26snd.isMuted()") and page.get_attribute("#snd", "aria-pressed") == "true")
            page.locator("#tourVolBtn").click()
            page.locator("#dockVol").fill("45")
            check("dock volume slider syncs with sound control", page.input_value("#vol") == "45")
            page.evaluate("window.yr26tour.start(0)")
            page.locator("#tourNext").click()
            page.wait_for_selector("#deck .card.tour-active", timeout=6000)
            check("Next chapter reaches Wrapped and activates cards",
                  page.inner_text("#tourIdx") == "2/7" and page.locator("#deck .card.tour-active").count() == 1)
            page.locator("#tourPrev").click()
            time.sleep(0.5)
            check("Prev chapter returns to Opening", page.inner_text("#tourIdx") == "1/7")

            # chapter menu -> the full showcase from the Reel chapter, cut at natural pace
            page.locator("#tourChapBtn").click()
            check("chapter menu lists all 21 chapters", page.locator("#tourMenu button[data-ch]").count() == 21)
            page.locator("#tourMenu button[data-ch='4']").click()
            page.wait_for_function("document.querySelector('#rlov').hidden === true", timeout=8000)
            time.sleep(0.9)
            reel_first = page.inner_text("#rlcap b")
            reel_ok = page.evaluate("[...document.querySelectorAll('#rl video')].some(v => !v.paused && v.currentTime > 0)")
            time.sleep(3.6)
            reel_second = page.inner_text("#rlcap b")
            check("guided tour auto-starts the natural pace Reel",
                  reel_ok and reel_first != reel_second, f"{reel_first} -> {reel_second}")

            # RepoRoulette episodes: plays a short highlight at real speed and advances automatically
            page.evaluate("window.yr26tour.go(7)")
            page.wait_for_function("document.querySelector('#reel .vid.tour-active video') !== null", timeout=6000)
            ep0_playing, ep0_st = video_playing(page, "#reel .vid:nth-child(1) video", wait=0.6)
            page.wait_for_function("document.querySelector('#reel .vid:nth-child(3)').classList.contains('tour-active')", timeout=10000)
            check("episode highlight burst advances automatically", ep0_playing and page.locator("#reel .vid:nth-child(3).tour-active").count() == 1, str(ep0_st))

            # Short films: plays a short highlight at real speed and advances automatically without decision prompts
            page.evaluate("window.yr26tour.go(8)")
            page.wait_for_selector("#spot", state="visible", timeout=8000)
            film0_title = page.inner_text("#spotT")
            film0_playing, film0_st = video_playing(page, "#spotM video", wait=0.6)
            prompts_hidden = page.evaluate("getComputedStyle(document.querySelector('#spot .spot-acts')).display === 'none' && getComputedStyle(document.getElementById('spotTranscript')).display === 'none'")
            page.wait_for_function("document.getElementById('spotT').textContent !== " + repr(film0_title), timeout=10000)
            film1_title = page.inner_text("#spotT")
            check("short film highlight burst advances automatically without prompts",
                  film0_playing and prompts_hidden and film0_title != film1_title, f"{film0_title} -> {film1_title}")

            # Primal Kingdom: opens without loop and advances automatically
            page.evaluate("window.yr26tour.go(9)")
            page.wait_for_selector("#spot", state="visible", timeout=10000)
            pk0_title = page.inner_text("#spotT")
            pk0_loop = page.eval_on_selector("#spotM video", "v => v.loop")
            pk0_playing, pk0_st = video_playing(page, "#spotM video", wait=0.6)
            page.wait_for_function("document.getElementById('spotT').textContent !== " + repr(pk0_title), timeout=10000)
            check("Primal Kingdom highlight plays without loop and advances automatically",
                  pk0_playing and not pk0_loop and page.inner_text("#spotT") != pk0_title,
                  f"{pk0_title} -> {page.inner_text('#spotT')} ({pk0_st})")

            # Walk every remaining chapter (0..20) cleanly to verify zero stalls or errors
            visited = []
            for idx in [2, 3, 5, 6, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19]:
                page.evaluate(f"window.yr26tour.go({idx})")
                time.sleep(0.5)
                visited.append(page.evaluate("window.yr26tour.chapter().index"))
            check("all guided chapters navigate cleanly", visited == [2, 3, 5, 6, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19], str(visited))

            # Finale + Replay
            page.evaluate("window.yr26tour.go(20)")
            page.wait_for_function("document.getElementById('odo').classList.contains('go')", timeout=8000)
            check("guided finale rolls 2026 to 2027 and activates credits",
                  page.locator("#odo.go").count() == 1 and page.locator("#credits.in").count() == 1 and page.locator("#finReplay").is_visible())
            page.locator("#tourReplay").click()
            time.sleep(1.0)
            check("Replay restarts guided tour from chapter 1 at top",
                  page.inner_text("#tourIdx") == "1/7" and page.evaluate("scrollY < 100 && window.yr26tour.playing()"))
            ctx.close()

        if "mobile" in parts:
            # 12. mobile auto-start check & manual player hiding idle dock
            ctx = browser.new_context(**phone)
            page = ctx.new_page()
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(base, wait_until="domcontentloaded")
            page.wait_for_selector("#intro", state="detached", timeout=9000)
            check("mobile auto-starts visual journey without overflow",
                  page.evaluate("window.yr26tour.playing() && document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1"))
            page.evaluate("window.yr26tour.pause(); document.body.classList.remove('tour-on'); openSpot('vibecut', document.querySelector('#ring .panel:nth-child(3)'))")
            page.wait_for_selector("#spot", state="visible", timeout=4000)
            check("manual player hides idle tour dock so transcript stays unobstructed",
                  page.evaluate("getComputedStyle(document.getElementById('cinemaDock')).visibility === 'hidden'"))
            close_spot(page)
            ctx.close()

        if "full" in parts:
            # 13. end-to-end wall-clock duration: the guided highlight edition (intro + 7 chapters, reel included) finishes in about 50 seconds
            ctx = browser.new_context(viewport={"width": 1366, "height": 840})
            page = ctx.new_page()
            page.on("pageerror", lambda e: errors.append(str(e)))
            # sampled inside the page, so a busy test machine cannot skew the measurements
            page.add_init_script("""window.__m = {title: 0, zero: 0, dim: 1}; let zero = 0, last = performance.now(); setInterval(() => {
                const now = performance.now(), dt = Math.min(now - last, 200); last = now;
                const line = document.querySelector('#intro:not(.out) .icount');
                if (line && +getComputedStyle(line).opacity > .95) __m.title += dt;
                const dock = document.querySelector('.cinema-dock.idle-dim');
                if (dock) __m.dim = Math.min(__m.dim, +getComputedStyle(dock).opacity);
                const stuck = [...document.querySelectorAll('.card .big,.fig .big,#ach .big')].some(el => { const r = el.getBoundingClientRect();
                    return r.bottom > 0 && r.top < innerHeight && r.right > 0 && r.left < innerWidth && /^0(\\D|$)/.test(el.textContent.trim()) });
                zero = stuck ? zero + dt : 0; __m.zero = Math.max(__m.zero, zero) }, 50)""")
            t_start = time.monotonic()
            page.goto(base, wait_until="domcontentloaded")
            page.wait_for_function("window.yr26tour?.completed() === true", timeout=75000)
            total_secs = time.monotonic() - t_start
            check("guided highlight edition completes within 55 seconds of page load",
                  total_secs <= 55.0 and page.locator("#odo.go").count() == 1,
                  f"{total_secs:.2f}s (chapter {page.inner_text('#tourIdx')})")
            m = page.evaluate("window.__m")
            check("last line of the opening titles can be read", m["title"] >= 700, f"{m['title']:.0f} ms")
            check("no statistic sits at zero on screen during the tour", m["zero"] <= 1000, f"{m['zero']:.0f} ms at most")
            check("idle tour dock stays solid so page text never shows through", m["dim"] == 1, f"opacity {m['dim']}")
            # counters part-way into view on a short screen must still count up
            page.set_viewport_size({"width": 844, "height": 300})
            page.goto(base + "?skipintro", wait_until="load")
            page.evaluate("window.yr26tour?.pause(); document.documentElement.style.scrollBehavior = 'auto'")
            page.evaluate("const r = document.querySelector('#ach').getBoundingClientRect(); scrollTo(0, scrollY + r.top - innerHeight + 90)")
            time.sleep(3.2)
            ach = page.eval_on_selector_all("#ach .big", "els => els.map(e => [e.textContent, e.dataset.n])")
            check("finale counters finish even when only their top edge is on screen", all(a == b for a, b in ach), str(ach))
            ctx.close()

        check("no console errors", not errors, "; ".join(errors[:3]))
        browser.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--base")
    ap.add_argument("--part", help="comma separated subset of: " + ", ".join(PARTS) + " (default: all)")
    a = ap.parse_args()
    parts = a.part.split(",") if a.part else list(PARTS)
    if not set(parts) <= set(PARTS):
        ap.error("unknown part; choose from " + ", ".join(PARTS))
    srv = None
    base = a.base
    if not base:
        srv, base = serve()
    print("Testing", base, flush=True)
    try:
        run(base, parts)
    finally:
        if srv:
            srv.shutdown()
    failed = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(failed)} of {len(results)} checks passed")
    sys.exit(1 if failed else 0)
