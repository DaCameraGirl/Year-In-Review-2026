# Project status: 2026 Year in Review

Engineering checkpoint. Read this first, then `AGENTS.md`. Last updated 2026-12-28.

## Where things stand

**On hold, no active session.** Angela will review first. Until Angela approves, do not merge to `main` or change the public site's content.

- **Live site:** `main` at `9cccca2`. The live page was compared with that commit on 2026-12-28 and matches (ignoring line endings). Nothing in this checkpoint has been deployed.
- **Ready for release review:** branch `polish/post-submission`, based on that `main`. The tested code is commit `6c5923e`; later commits on the branch change only this file. No pull request is open.

### Branches

All are on GitHub. Keep every one of them.

| Branch | Commit | Purpose |
| --- | --- | --- |
| `main` | `9cccca2` | Live site |
| `polish/post-submission` | `6c5923e` plus handoff notes | Finished fixes, awaiting approval |
| `wip/five-minute-tour-2026-12-18` | `265b4a6` | Archive of the unfinished December 18 work, exactly as found. The submitted site went a different way (a seven chapter highlight edition), so do not merge it as it is |
| `submission/year-in-review-final-2026-12-18` | `aa7748b` | Submission history |
| `fix/mobile-auto-progression-2026-12-18` | `4a6afdf` | Already merged through pull request 2 |
| `review/primal-production-stats` | `8c937df` | Unmerged, December 15, not reviewed here |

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

Decisions for Angela:

1. Finish the content review of the live site. The notes are kept privately, outside this repository.
2. Then approve or decline releasing `polish/post-submission` to `main`.
3. Decide whether to add the DaCameraGirl Studios creator credit. Neither `main` nor the fixes branch has it yet.

After a release: run both test files again with `--base` pointed at the live site.

Other notes:

- Idea kept in the archive branch, not on the live site: highlight reel frames for Marisela's Market and CheetahCloud, and a spotlight on flagship project cards.
- The Music Mash Lab link returned HTTP 503 on 2026-12-28. The fault is in that app, not in this repository. All other public links responded.

## To resume

`git fetch`, check out `polish/post-submission`, confirm `git status` is clean and that `origin/main` is still `9cccca2`, then start with the decisions above.
