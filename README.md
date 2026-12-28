# DaCameraGirl 2026 Wrapped

My 2026 year in review as an interactive, cinematic web page, with its own look in midnight blue, silver, sapphire and champagne gold.

**Live site:** https://dacameragirl.github.io/Year-In-Review-2026/

## What's on it

- An opening title sequence: "DaCameraGirl Software Studios presents", then the year's 140 repos fly in as points of light and gather into a ring before the title lands. It plays once per visit, has a Skip button (Esc or Enter also skip), and never plays for people who turn on reduced motion
- A guided cinematic highlight edition that starts on its own after the titles: seven chapters in about fifty seconds at a natural pace, so nobody has to keep scrolling. The dock lets you pause, step between chapters, open any of the 21 chapters for the full showcase, change the volume and replay. A link to the full documentary sits in the hero, the reel and the finale
- A 3D poster ring you can drag, tilt and flick, with moving light on the posters, a "Now showing" bar, arrows to step through projects, a Watch button and a pause control for automatic desktop rotation
- Swipeable stat cards for the year that count up as they come into view
- Meet the Builder: my portrait from the studio family art, with my degree, my master's, my AI rating hours, my repos and my films as title cards that wipe in
- The studio family portrait, revealed with a gold light sweep. A spotlight then finds Claude, Angela, Cheetah, Dex (in the laptop) and Chloe in turn, each with a documentary style name card using the roles from the portrait. Pointing at or tapping a name lights that person up
- The reel: a 44 second highlight reel of my year at real speed, cut live in the browser from real footage of my games, apps and films, with cinema bars and name cards. The 65 second full length reel and the full documentary are one tap away
- The studio exhibition: six rooms for my flagships (Primal Kingdom, RetroArcade Grand, CheetahLab, CheetahCloud, Marisela's Market and RepoRoulette Studio) with circular reveal transitions, room footage and links to play the public ones. Private builds get a designed visual instead of screenshots
- Behind the build: follow the development of Primal Kingdom, RetroArcade Grand, VibeCut Studio and AI Video Annotator through original footage, extracted stills and project records
- 20 RepoRoulette Studio episodes, original footage cut from my own apps and games
- 24 short films cut from real footage of my apps and games (Table Rules and Sporelight stay on hold)
- Primal Kingdom: my silverback gorilla built in Blender 5.1 and playable in Unreal Engine 5.8, with the cinematic, gameplay clips and renders
- The road through 2026: a gold line that follows your scroll from my first repo in March to buying THE BEAST on December 9 and bringing it online. The workstation milestone includes the processor, graphics card and installed RAM confirmed in Windows. Tap a frame on the line to watch that moment.
- A month by month timeline of every repo I created in 2026
- My GitHub sky: all 140 repos from 2026 as stars, grouped by month and colored by language. Tap a star to see it. Named constellations link projects that grew from each other, like The Arcade and For Jaxon, with a guided tour, a light that travels each constellation, and a Discover button that finds a random project. Private repos stay unnamed
- What I built with: 21 programming languages, my 3D work, a gallery of my Blender creature models you can spin in 3D, and the engines, frameworks and tools I use
- How I build with an AI crew
- My return to school and my Handshake AI rating work, with links that connect them to the project deep dives
- 71 featured projects you can filter and search, each with a live link, or an Under Construction banner if it has none yet
- A 2027 finale: 2026 rolls over to 2027 under champagne fireworks, then "I didn't wait for the future. I started building it.", achievement counters, shareable achievement cards (shares through the phone's share sheet, or downloads as a PNG) rolling end credits, and a "Next up in 2027" preview
- My original soundtrack, on by default wherever the browser allows sound. When a browser holds sound back until you interact, the sound button and the dock glow gold and say Enable sound, and your first tap or key press turns it on. It's generated live in the browser, so there's no audio file to download, it quiets itself while a video plays, it has a volume slider, and it swells when 2026 turns into 2027

## How it's built

Plain HTML, CSS and JavaScript in `index.html`, no build step and no paid assets. Images and videos live in `assets/` (`v/` episodes, `f/` short films, `p/` posters, `pk/` Primal Kingdom clips and renders, `x/` exhibition footage and stills, `m/` 3D models, all shrunk for the web). 3D models load through Google's model-viewer only when someone taps one, and only one runs at a time. On phones the star skies stay still and the ring pauses when it's off screen. `assets/og.jpg` is the preview image shown when the link is shared. The project list, timeline, sky and cards all render from small arrays in the script, so adding a project means adding one line to the `pj` array. Add `?skipintro` to the address to skip the opening titles.

Numbers come from my GitHub account, my RepoRoulette Studio records and my Handshake AI recap as of December 2026. Every live link was checked on December 13 and again on December 18, 2026. Marisela's Market links to its live app at https://mariselasmarket.com.

## Run it locally

Serve this folder with `npx http-server -c-1 -p 8000`, then open `http://localhost:8000/`. The reel jumps into the middle of each clip, so the server needs byte range support, which Python's built in `http.server` doesn't have (the test scripts bring their own server that does). Serving over HTTP also lets the browser load the local WebVTT files.

The films and RepoRoulette episodes have English WebVTT tracks under `assets/captions/`. The player uses the same cues for its timestamped transcript. The Built Different music video track includes the timed on-screen lyrics from its preserved VibeCut project. The Primal Kingdom gameplay clips and the arcade flythrough have no audio streams.

The copy-ready competition description is in [COMPETITION_SUBMISSION.md](COMPETITION_SUBMISSION.md).

## Automated browser tests

`tests/browser_test.py` drives the page in Microsoft Edge through Playwright, mostly as an emulated iPhone with real touch input. It checks the intro and Skip, carousel arrows and touch swipes, video playback for episodes, films and Primal clips, touch rotation of a 3D creature, the GitHub sky, the journey, the sound button, the finale counters, share card downloads, keyboard control of the carousel, reduced motion, sideways scrolling on phones, and console errors.

`tests/visual_check.py` walks the page at desktop, tablet, tablet landscape, phone, compact 320 px phone, phone landscape, 125% zoom and 200% zoom sizes. It checks for text and control collisions during animations, headings hidden by the sticky menu, and player elements falling off-screen. It saves screenshots and supports Edge, Firefox and WebKit with `--engine`.

The page also passes an axe-core accessibility audit (WCAG 2 A and AA plus best practices) with zero violations as of December 18, 2026.

```
pip install playwright
python tests/browser_test.py                  # tests this folder on a local server
python tests/browser_test.py --part tour      # one part: core, desktop, tour, mobile or full
python tests/browser_test.py --base https://dacameragirl.github.io/Year-In-Review-2026/
python tests/visual_check.py                  # the same choice of local or --base
python tests/visual_check.py --engine webkit  # or firefox; --views phone,desktop for a subset
```

Created by Angela (DaCameraGirl), creator and studio director, with Cheetah, Claude and Dex as AI collaborators.
