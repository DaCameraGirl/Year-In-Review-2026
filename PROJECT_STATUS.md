# Project status: 2026 Year in Review

Engineering checkpoint. Read this first, then `AGENTS.md`. Last updated 2026-12-28.

## Where things stand

- **Live site:** `main` at `9cccca2`. Nothing in this checkpoint has been deployed.
- **Ready for release review:** branch `polish/post-submission`, based on that `main`.
- **Archive:** branch `wip/five-minute-tour-2026-12-18` keeps the unfinished December 18 work exactly as it was found. The submitted site went a different way (a seven chapter highlight edition), so do not merge the archive as it is.

## What `polish/post-submission` changes

| Problem on the live site | Fix | Check that covers it |
| --- | --- | --- |
| The last line of the opening titles was timed to appear after the titles had closed | It draws by 3.4 s and the titles close at 4.7 s | `full`: last line of the opening titles can be read |
| Finale counters could stay at 0 when only partly on screen | Counting starts at the first visible pixel | `full`: finale counters finish |
| Page text showed through the idle tour dock and the phone header | Both stay solid. Only the dock's controls dim | `full`: idle tour dock stays solid |
| Footer links broke across lines and overlapped on phones | Links no longer break | `visual_check.py`: phone, compact |

The first three checks were also run against the live site on 2026-12-28 and failed there, as expected.

The sound check in `core` was out of date with the December 20 change that starts sound on the first tap. It now covers on, off and on again, and it uses the dock volume control that phones show. `browser_test.py` gained `--part`; no existing check was removed.

## Test results, 2026-12-28, local, Microsoft Edge

- `browser_test.py`: core 65 of 65, desktop 11 of 11, tour 21 of 21, mobile 3 of 3, full 6 of 6. The parts were run separately, not as one combined run.
- `visual_check.py`: 0 issues at all eight sizes.
- Highlight edition: 51.4 seconds from page load to finale (limit 55).
- Earlier runs the same day failed timing checks while another project's test suite was using the machine. The results above come from the runs after that.

Not run: Firefox and WebKit, physical phones, and the axe accessibility audit (last recorded pass December 18).

## Open items

1. Angela: approve or decline releasing `polish/post-submission` to `main`.
2. After a release, run both test files again with `--base` pointed at the live site.
3. Idea kept in the archive branch, not on the live site: highlight reel frames for Marisela's Market and CheetahCloud, and a spotlight on flagship project cards.
4. Branch `review/primal-production-stats` (December 15) is unmerged. It predates this checkpoint and was not touched.
5. The Music Mash Lab link returned HTTP 503 on 2026-12-28. The fault is in that app, not in this repository. All other public links responded.
