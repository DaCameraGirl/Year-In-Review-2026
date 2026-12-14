# VibeCut BUILT DIFFERENT production ledger

Updated: 2026-12-14

## Recovered checkpoint

- Year in Review started from pushed commit `24b00a1`.
- VibeCut source is preserved and pushed on branch `feature/music-video-mode` at `b16b625`.
- Claude's browser recording is preserved locally under `production/vibecut/raw/frames` as 6,893 hard-linked 1920x1200 JPEGs. `shots.json` spans 0.0000-198.4315 seconds.
- The exact production timestamps are bin 3.243, timeline 7.474, sound 11.846, captions 16.735, mix 20.181, brand 22.963, render click 26.033 and render monitor 183.935 seconds.
- The five staged source clips are byte-identical to tracked exhibition sources under `assets/pk` and `assets/x`.
- `recovery/` contains the recovered project JSON, automation, recording metadata and assembly script.

## Completed render inventory

- `built-different-export.webm`: completed VibeCut browser-local export, 47.400 seconds, 720x1280, VP9/Opus. Full decode passed. This is a source render, not the published master.
- `final.log` records an earlier successful 31,931 KB render; the later 51,973,924-byte export now preserved in `raw/source` overwrote it and is corroborated by `pts5.txt` through 47.367 seconds.
- `built-different-song.wav`: completed original 47.400-second stereo song render.
- `smoke.webm` and `smoke2/built-different-export.webm`: incomplete intermediates; not used.
- `work/built-different-master.mp4`: completed 47.400-second CFR master with two authentic, beat-timed VibeCut process sequences at 4.8-9.6 and 28.8-33.6 seconds.
- `work/built-different-poster.webp`: title-frame poster taken directly from the finished master at 2.0 seconds.

## Master verification

- H.264 High / AAC stereo, 540x960, yuv420p, 30 fps, browser-compatible MP4 with fast start.
- Exactly 1,422 decoded video frames and 47.400 seconds duration.
- Full decode passed with no errors.
- No black-frame detections.
- No silence detections at -45 dB for 0.35 seconds.
- Peak audio level is -0.81 dBFS; no clipping detected.
- The only freeze longer than 0.5 seconds is the intentional closing title card.
- Visual contact-sheet review passed after moving the live-render process label out of the protected caption area.
- No private files, credentials or personal data are visible in the recovered UI capture or master contact sheet.

## Deployment ledger

- [x] Replace `assets/v/vibecut.mp4` and `assets/p/vibecut.webp` from the verified work outputs.
- [x] Run functional browser tests, including the focused VibeCut playback/pause/audio assertions: 57/57 passed locally.
- [x] Run Chromium, Firefox and WebKit at desktop, tablet, phone and landscape, saving VibeCut screenshots: 12/12 clean.
- [x] Commit and push the approved exhibition-only changes in `6b7f7e1`.
- [x] GitHub Pages deployment `8537003672` completed successfully from exact SHA `6b7f7e10a6afbe70bc1642240cf7215934cf07e2`.
- [x] Published MP4 and poster SHA-256 hashes exactly match the verified local assets.
- [x] Published functional suite: 57/57 passed.
- [x] Published Chromium, Firefox and WebKit matrix: 12/12 clean with saved VibeCut screenshots.

The ignored `raw/` and `work/` directories retain bulky local production inputs and intermediates without adding them to Git history. The final master and poster are retained in the tracked exhibition assets after replacement.
