# DaCameraGirl 2026 Wrapped

My 2026 year in review, built as a Spotify Wrapped style web page, with its own look in midnight blue, silver, sapphire and champagne gold, a 3D spinning gallery of my projects, and tilting 3D cards.

**Live site:** https://dacameragirl.github.io/Year-In-Review-2026/

## What's on it

- Swipeable stat cards for the year (140 repos, busiest month, top language, live apps, AI rating hours, streak)
- A month by month timeline of every repo I created in 2026
- The studio family (Angela, Cheetah, Claude and Chloe)
- Seven RepoRoulette Studio episodes you can play on the page
- My return to school, a master's in Agentic AI Engineering at Strayer University
- My Handshake AI rating work
- 50 featured projects you can filter and search, each with a live link or marked private
- What I'm building going into 2027

## How it's built

Plain HTML, CSS and JavaScript in `index.html`, no build step. Images and episode videos live in `assets/` (videos shrunk to about 1.5 MB each). The project list, timeline and cards all render from small arrays at the bottom of the file, so adding a project means adding one line to the `pj` array.

Numbers come from my GitHub account and my Handshake AI recap as of December 2026. Every live link was checked on 2026-12-12.

## Run it locally

Open `index.html` in a browser.

Made with Claude.
