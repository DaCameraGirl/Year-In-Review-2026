# DaCameraGirl 2026 Wrapped

My 2026 year in review, built as a Spotify Wrapped style web page, with its own look in midnight blue, silver, sapphire and champagne gold, a real 3D spinning gallery of my projects over a starry sky, and tilting 3D cards.

**Live site:** https://dacameragirl.github.io/Year-In-Review-2026/

## What's on it

- A 3D poster ring you can drag, tilt and flick. Tap a poster to zoom it forward and watch its episode
- Swipeable stat cards for the year (140 repos, busiest month, 22 languages, 13 repos in 3D, live apps, AI rating hours, streak) that count up as they come into view
- A month by month timeline of every repo I created in 2026
- What I built with: 21 programming languages, my 3D work (Three.js, Blender, Godot, Unreal), a gallery of my Blender creature models you can spin in 3D, and the engines, frameworks and tools I use
- How I build with an AI crew: how I direct Claude, Cheetah and Cheetah Jr. from plan to ship
- The studio family (Angela, Cheetah, Claude and Chloe)
- Seven RepoRoulette Studio episodes you can play on the page
- 24 short films cut from real footage of my apps and games (Table Rules and Sporelight stay on hold)
- Primal Kingdom: my silverback gorilla built in Blender 5.1 and playable in Unreal Engine 5.8, with the cinematic, gameplay clips and renders
- My return to school, a master's in Agentic AI Engineering at Strayer University
- My Handshake AI rating work
- 50 featured projects you can filter and search, each with a live link, or an Under Construction banner if it has none yet
- What I'm building going into 2027
- A closing scene with a gold sparkle burst, and a tap on Chloe's card for a surprise

## How it's built

Plain HTML, CSS and JavaScript in `index.html`, no build step. Images and episode videos live in `assets/` (`v/` episodes, `f/` short films, `p/` posters, `pk/` Primal Kingdom clips and renders, `m/` 3D models, all shrunk for the web). 3D models load through Google's model-viewer only when someone taps one, and only one runs at a time. On phones the star sky stays still and the ring pauses when it's off screen.. `assets/og.jpg` is the preview image shown when the link is shared. Motion effects are skipped for people who turn on reduced motion. The project list, timeline and cards all render from small arrays at the bottom of the file, so adding a project means adding one line to the `pj` array.

Numbers come from my GitHub account and my Handshake AI recap as of December 2026. Every live link was checked on 2026-12-12.

## Run it locally

Open `index.html` in a browser.

Made with Claude.
