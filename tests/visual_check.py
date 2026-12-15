"""Visual collision checks for the Year in Review page.

Looks for real presentation bugs that overflow checks miss: text drawn on top of
other text, controls stacked on controls or text, section headings hidden under
the sticky nav after a jump, and video player titles, controls or close buttons
colliding. Runs at desktop, tablet, phone, phone landscape and 200% zoom, and
saves a screenshot of anything it flags.

Usage: python tests/visual_check.py [--base URL] [--shots DIR]
"""
import argparse
import os
import sys
import time

from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.dirname(__file__))
from browser_test import serve  # noqa: E402

VIEWS = [
    ("desktop", {"viewport": {"width": 1440, "height": 900}}),
    ("tablet", {"viewport": {"width": 820, "height": 1180}, "has_touch": True, "is_mobile": True, "device_scale_factor": 2}),
    ("phone", "iPhone 13"),
    ("compact", {"viewport": {"width": 320, "height": 568}, "has_touch": True, "is_mobile": True}),
    ("landscape", "iPhone 13 landscape"),
    ("tablet-landscape", {"viewport": {"width": 1180, "height": 820}, "has_touch": True, "is_mobile": True, "device_scale_factor": 2}),
    ("zoom125", {"viewport": {"width": 1152, "height": 720}, "device_scale_factor": 1.25}),
    ("zoom200", {"viewport": {"width": 720, "height": 450}, "device_scale_factor": 2}),
]

# Finds visible elements that draw their own text, plus controls, in the current viewport,
# and reports pairs whose boxes overlap by more than a few pixels.
COLLIDE_JS = r"""
(root) => {
  const vis = el => { if (el.checkVisibility && !el.checkVisibility({contentVisibilityAuto: true, opacityProperty: true, visibilityProperty: true})) return false;
    const s = getComputedStyle(el); if (s.visibility === 'hidden' || s.display === 'none' || +s.opacity < .2) return false;
    for (let p = el; p; p = p.parentElement) { const ps = getComputedStyle(p); if (+ps.opacity < .2 || ps.visibility === 'hidden') return false } return true };
  const ownText = el => [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim().length > 1);
  const skip = el => el.closest('#intro,.ring,canvas,svg,.paw,.toast,[aria-hidden="true"]:not([data-count]),.skytip,.snd,.sndv,.cinema-dock,nav .scroll');
  const items = [];
  for (const el of document.querySelector(root || 'body').querySelectorAll('*')) {
    if (skip(el)) continue;
    const ctl = el.matches('button,a.btn,.chip,input');
    if (!ctl && !ownText(el)) continue;
    if (!vis(el)) continue;
    // measure the text itself, not the block, so wide blocks with short lines don't false-alarm
    let r;
    if (ctl) r = el.getBoundingClientRect();
    else { const rg = document.createRange(); rg.selectNodeContents(el); const rs = [...rg.getClientRects()].filter(x => x.width > 2 && x.height > 2);
      if (!rs.length) continue; r = rs.reduce((a, b) => ({left: Math.min(a.left, b.left), top: Math.min(a.top, b.top), right: Math.max(a.right, b.right), bottom: Math.max(a.bottom, b.bottom)})) }
    // trim to any ancestor that clips its overflow, since clipped text is never drawn
    r = {left: r.left, top: r.top, right: r.right, bottom: r.bottom};
    // counters are aria-hidden for screen readers but still drawn, so they stay in the check;
    // the element's own clip counts too, so a 1px screen reader copy is never mistaken for drawn text
    for (let p = ctl ? el.parentElement : el; p && p !== document.body; p = p.parentElement) {
      const ps = getComputedStyle(p); if (ps.overflowX === 'visible' && ps.overflowY === 'visible') continue;
      const c = p.getBoundingClientRect(); r.left = Math.max(r.left, c.left); r.top = Math.max(r.top, c.top); r.right = Math.min(r.right, c.right); r.bottom = Math.min(r.bottom, c.bottom) }
    if (r.right - r.left < 3 || r.bottom - r.top < 3) continue;
    if (r.bottom < 70 || r.top > innerHeight || r.right < 0 || r.left > innerWidth) continue;
    items.push({el, r, ctl, fs: parseFloat(getComputedStyle(el).fontSize) || 16});
  }
  const out = [];
  const name = el => (el.id ? '#' + el.id : el.tagName.toLowerCase() + (el.className && typeof el.className === 'string' ? '.' + el.className.trim().split(/\s+/)[0] : '')) + ' "' + (el.textContent || el.value || '').trim().slice(0, 28) + '"';
  for (let i = 0; i < items.length; i++) for (let j = i + 1; j < items.length; j++) {
    const a = items[i], b = items[j];
    if (a.el.contains(b.el) || b.el.contains(a.el)) continue;
    const w = Math.min(a.r.right, b.r.right) - Math.max(a.r.left, b.r.left), h = Math.min(a.r.bottom, b.r.bottom) - Math.max(a.r.top, b.r.top);
    // big display type reserves empty space above its letters; touching that space is not a collision
    const slack = a.ctl || b.ctl ? 4 : Math.max(4, .22 * Math.max(a.fs, b.fs));
    if (w > 4 && h > slack) out.push(name(a.el) + '  x  ' + name(b.el) + `  (${Math.round(w)}x${Math.round(h)})`);
  }
  return out;
}
"""

SPOT_JS = r"""
() => {
  const R = s => { const e = document.querySelector(s); if (!e || e.hidden) return null; const r = e.getBoundingClientRect(); return r.width ? r : null };
  const m = R('#spotM'), x = R('#spot .x'), t = R('#spotT'), p = R('#spotP'), a = R('#spotA');
  const hit = (a, b) => a && b && Math.min(a.right, b.right) - Math.max(a.left, b.left) > 2 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 2;
  const inside = r => !r || (r.top >= -1 && r.left >= -1 && r.bottom <= innerHeight + 1 && r.right <= innerWidth + 1);
  const bad = [];
  if (hit(x, m)) bad.push('close button covers the video');
  if (hit(x, t) || hit(x, p)) bad.push('close button covers the caption');
  if (hit(t, m) || hit(p, m)) bad.push('caption overlaps the video');
  if (hit(a, m)) bad.push('link button overlaps the video');
  for (const [k, r] of [['video', m], ['close button', x], ['title', t], ['description', p]]) if (!inside(r)) bad.push(k + ' is off screen');
  const v = document.querySelector('#spotM video');
  if (v && v.videoWidth) { const fit = getComputedStyle(v).objectFit, vr = v.videoWidth / v.videoHeight, br = m.width / m.height;
    if (fit === 'cover' && Math.abs(vr - br) / vr > .03) bad.push(`video cropped (${vr.toFixed(2)} in a ${br.toFixed(2)} box)`) }
  return bad;
}
"""

INTRO_JS = r"""
() => {
  const R = s => { const e = document.querySelector(s); if (!e) return null; const st = getComputedStyle(e); if (st.display === 'none' || +st.opacity < .2) return null; const r = e.getBoundingClientRect(); return r.width && r.height ? r : null };
  const hit = (a, b) => a && b && Math.min(a.right, b.right) - Math.max(a.left, b.left) > 2 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 2;
  const inside = r => !r || (r.top >= -1 && r.left >= -1 && r.bottom <= innerHeight + 1 && r.right <= innerWidth + 1);
  const bad = [];
  const enter = R('#ienter'), skip = R('#iskip'), pres = R('.ipres'), title = R('.ititle'), acts = R('.iacts');
  if (!enter) bad.push('Enter button is not visible');
  for (const [k, r] of [['Enter button', enter], ['Skip button', skip], ['Title', title], ['Actions', acts]]) {
    if (r && !inside(r)) bad.push(`intro ${k} clipped (${Math.round(r.left)},${Math.round(r.top)}..${Math.round(r.right)},${Math.round(r.bottom)} in ${innerWidth}x${innerHeight})`);
  }
  if (hit(enter, skip)) bad.push('Enter overlaps Skip');
  if (hit(acts, title)) bad.push('intro actions overlap title');
  if (hit(acts, pres)) bad.push('intro actions overlap presents text');
  return bad;
}
"""

DOCK_JS = r"""
() => {
  const dock = document.getElementById('cinemaDock');
  if (!dock || dock.hidden) return ['cinema dock is hidden'];
  const bad = [];
  const dr = dock.getBoundingClientRect();
  if (dr.left < -1 || dr.top < -1 || dr.right > innerWidth + 1 || dr.bottom > innerHeight + 1) {
    bad.push(`dock clipped (${Math.round(dr.left)}..${Math.round(dr.right)} in ${innerWidth})`);
  }
  const btns = [...dock.querySelectorAll('.cd-controls button')].filter(b => getComputedStyle(b).display !== 'none' && b.getBoundingClientRect().width > 0);
  for (let i = 0; i < btns.length; i++) {
    const a = btns[i].getBoundingClientRect();
    if (a.left < dr.left - 1 || a.right > dr.right + 1) bad.push(`dock button ${btns[i].id} overflows dock`);
    for (let j = i + 1; j < btns.length; j++) {
      const b = btns[j].getBoundingClientRect();
      if (Math.min(a.right, b.right) - Math.max(a.left, b.left) > 2 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 2) {
        bad.push(`dock buttons overlap: ${btns[i].id} x ${btns[j].id}`);
      }
    }
  }
  const hit = (a, b) => a && b && Math.min(a.right, b.right) - Math.max(a.left, b.left) > 2 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 2;
  const snd = document.getElementById('snd');
  if (snd && hit(dr, snd.getBoundingClientRect())) bad.push('dock overlaps sound button');
  if (document.getElementById('spot') && !document.getElementById('spot').hidden) {
    for (const sel of ['#spotM', '#spot .x', '#spotT', '#spotP', '#spotA', '#spotNext']) {
      const el = document.querySelector(sel);
      if (el && !el.hidden && getComputedStyle(el).display !== 'none' && hit(dr, el.getBoundingClientRect())) {
        bad.push(`dock overlaps ${sel}`);
      }
    }
  }
  return bad;
}
"""


# Each transition: the section, then the clicks that start it. The page is checked
# several times while it animates, not only after it settles.
TRANSITIONS = [
    ("#expo", ["#ext1", "#ext2", "#ext3", "#ext4", "#ext5", "#exr"]),
    ("#behind", ["#bbnext", "#bbnext", "#bbnext", "#bbtabs button:nth-child(2)", "#bbnext"]),
    ("#family", ["hover:.who [data-fx]:nth-of-type(1)", "hover:.who [data-fx]:nth-of-type(2)", "hover:.who [data-fx]:nth-of-type(3)"]),
    ("#highlight", ["#rlgo"]),
]
MOMENTS = [0.08, 0.25, 0.5, 0.9, 1.6]


def device(p, spec, engine):
    d = dict(p.devices[spec] if isinstance(spec, str) else spec)
    if engine == "firefox":
        d.pop("is_mobile", None)  # Firefox has no mobile emulation mode
    return d


def transitions(page):
    found = []
    for sec, steps in TRANSITIONS:
        page.evaluate(f"document.querySelector('{sec}').scrollIntoView({{block:'start'}})")
        time.sleep(1.2)
        for s in steps:
            loc = page.locator(s.split(":", 1)[1] if s.startswith("hover:") else s).first
            if not loc.count():
                continue
            loc.scroll_into_view_if_needed()
            (loc.hover if s.startswith("hover:") else loc.click)()
            t0 = time.time()
            for m in MOMENTS:
                time.sleep(max(0, m - (time.time() - t0)))
                for h in page.evaluate(COLLIDE_JS, sec):
                    found.append(f"during {s} at {m}s: {h}")
        if sec == "#highlight":  # the reel cuts between clips; watch a few cuts
            for k in range(8):
                time.sleep(1.0)
                found += [f"reel at {k + 1}s: {h}" for h in page.evaluate(COLLIDE_JS, sec)]
    return sorted(set(found))


def run(base, shots, engine="chromium"):
    os.makedirs(shots, exist_ok=True)
    problems = 0
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge") if engine == "chromium" else getattr(p, engine).launch()
        for vname, spec in VIEWS:
            ctx = browser.new_context(**device(p, spec, engine))
            page = ctx.new_page()
            # 0. verify first-time intro entrance screen never clips or overlaps
            page.goto(base, wait_until="domcontentloaded", timeout=90000)
            time.sleep(1.0)
            found = []
            for b in page.evaluate(INTRO_JS):
                found.append(f"intro early: {b}")
            time.sleep(4.8)
            for b in page.evaluate(INTRO_JS):
                found.append(f"intro title: {b}")
            if found:
                page.screenshot(path=f"{shots}/{vname}-intro.png")
            page.goto(base + "?skipintro", wait_until="domcontentloaded", timeout=90000)
            time.sleep(3)  # layout and fonts; waiting for every video to load can stall WebKit
            page.evaluate("document.documentElement.style.scrollBehavior='auto'")
            depth, clearance = page.evaluate("""() => {
                const panels = [...document.querySelectorAll('#ring .panel')];
                const front = panels.findIndex(panel => panel.classList.contains('on'));
                const face = panels[front].querySelector('.front').getBoundingClientRect();
                const rear = panels[(front + panels.length / 2) % panels.length].querySelector('.back').getBoundingClientRect();
                return [rear.height / face.height, document.querySelector('#now').getBoundingClientRect().top - face.bottom];
            }""")
            if depth > .85:
                found.append(f"carousel lost perspective (rear / front height: {depth:.2f})")
            if clearance < -1:
                found.append(f"carousel controls cover the front poster by {-clearance:.0f}px")
            # 1. walk the page and look for collisions once each screen settles
            height = page.evaluate("document.documentElement.scrollHeight")
            vh = page.evaluate("innerHeight")
            y, n = 0, 0
            while y < height:
                page.evaluate(f"scrollTo(0,{y})")
                time.sleep(1.0)
                hits = page.evaluate(COLLIDE_JS, None)
                if hits:
                    page.screenshot(path=f"{shots}/{vname}-{n:02d}.png")
                    found += [f"at y={y}: {h}" for h in hits]
                y += int(vh * .8)
                n += 1
            # 2. collisions while things animate
            found += transitions(page)
            # 3. every nav jump lands with its heading clear of the sticky nav
            links = page.eval_on_selector_all("nav .scroll a", "a => a.map(x => x.getAttribute('href'))")
            for href in links:
                page.evaluate(f"document.querySelector('{href}').scrollIntoView()")
                page.evaluate(f"history.replaceState(null,'','{href}')")
                page.evaluate(f"(()=>{{const t=document.querySelector('{href}');window.scrollTo(0,t.getBoundingClientRect().top+scrollY-parseFloat(getComputedStyle(document.documentElement).scrollPaddingTop||0))}})()")
                time.sleep(0.3)
                clear = page.evaluate(f"""(()=>{{const nb=document.querySelector('nav').getBoundingClientRect().bottom;
                    const h=document.querySelector('{href} h2, {href} h1');if(!h)return true;return h.getBoundingClientRect().top>=nb-1}})()""")
                if not clear:
                    found.append(f"nav covers the heading of {href}")
            # 3. the video player: Primal clips, a portrait film and an episode
            page.evaluate("document.documentElement.style.overflow=''")
            for sel in [".pkmain", ".pkc[data-v='sanctuary']", ".film", "#reel .vid button"]:
                page.locator(sel).first.scroll_into_view_if_needed()
                time.sleep(0.4)
                if sel.startswith("#reel"):
                    continue  # episodes play inline, not in the player
                page.locator(sel).first.click()
                page.wait_for_selector("#spot", state="visible")
                time.sleep(1.6)
                # measure the settled player: under CPU load the open animation can still be in flight at 1.6s
                page.evaluate("Promise.all(document.getElementById('spotM').getAnimations().map(a => a.finished)).catch(() => {})")
                for b in page.evaluate(SPOT_JS):
                    found.append(f"player {sel}: {b}")
                    page.screenshot(path=f"{shots}/{vname}-player-{sel.strip('.#[]=').replace(chr(39), '')[:12]}.png")
                page.keyboard.press("Escape")
                time.sleep(0.4)
            # The approved replacement is VibeCut-specific, so preserve a clean
            # screenshot and run the same player collision/cropping checks on it
            # in every requested engine and viewport.
            page.evaluate("openSpot('vibecut', document.querySelector('#ring .panel:nth-child(3)'))")
            page.wait_for_selector("#spot", state="visible")
            page.wait_for_function("document.querySelector('#spotM video')?.readyState >= 1", timeout=15000)
            time.sleep(1.6)
            page.evaluate("Promise.all(document.getElementById('spotM').getAnimations().map(a => a.finished)).catch(() => {})")
            for b in page.evaluate(SPOT_JS):
                found.append(f"player vibecut: {b}")
            page.screenshot(path=f"{shots}/{vname}-player-vibecut.png")
            page.keyboard.press("Escape")
            time.sleep(0.4)
            # 4. active cinema dock layout and player clearance
            page.evaluate("scrollTo(0, 0); window.yr26tour.go(8)")
            page.wait_for_selector("#spot", state="visible", timeout=6000)
            page.evaluate("window.yr26tour.pause()")
            time.sleep(0.5)
            for b in page.evaluate(DOCK_JS):
                found.append(f"dock in player: {b}")
                page.screenshot(path=f"{shots}/{vname}-dock-player.png")
            page.evaluate("window.yr26tour.go(0); window.yr26tour.pause()")
            time.sleep(0.6)
            for b in page.evaluate(DOCK_JS):
                found.append(f"dock in hero: {b}")
                page.screenshot(path=f"{shots}/{vname}-dock-hero.png")
            print(f"{engine} {vname}: {len(found)} issue(s)", flush=True)
            for f in found:
                print("   ", f)
            problems += len(found)
            ctx.close()
        browser.close()
    print(f"\n{problems} visual issue(s) found")
    return problems


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--base")
    ap.add_argument("--engine", default="chromium", choices=["chromium", "firefox", "webkit"])
    ap.add_argument("--views", help="comma separated subset, like phone,desktop")
    ap.add_argument("--shots", default=os.path.join(os.environ.get("TEMP", "."), "yr26-visual"))
    a = ap.parse_args()
    srv = None
    base = a.base
    if not base:
        srv, base = serve()
    try:
        if a.views:
            VIEWS[:] = [v for v in VIEWS if v[0] in a.views.split(",")]
        sys.exit(1 if run(base, a.shots, a.engine) else 0)
    finally:
        if srv:
            srv.shutdown()
