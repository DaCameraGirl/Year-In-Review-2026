# AGENTS.md: 2026 Year in Review

Read `PROJECT_STATUS.md` first. It is the engineering checkpoint: what is done, what is open and where to resume. Update it after every meaningful change.

## Deployment and privacy: read before any push

- **Pushing to `main` changes the live site.** GitHub Pages publishes `main` from the repository root. Work on a branch. Merge or push to `main` only after Angela approves that release.
- **This repository is public.** Every pushed branch, commit message and file can be read by anyone. Never push secrets, private notes, unapproved drafts or privacy findings about people.
- The DaCameraGirl Studios portfolio preview is a separate, unpublished project. Do not add it here, and do not publish it before Angela approves it.

## Preserve

- Never remove, replace, re-crop or rewrite original family art, personal memories, narration, captions or media without Angela's explicit approval.
- Keep the full length reel and the links to the full documentary. The highlight reel is an addition, not a replacement.
- Check `git status` before starting. Uncommitted changes are someone's work. Never reset, stash away or overwrite them.
- Run `git fetch` and compare with `origin/main` before building on local work. In December 2026 a local copy sat ten commits behind the live site.

## How the page works

- Plain HTML, CSS and JavaScript in `index.html`. No build step.
- The guided tour is the `chapters` array: 21 chapters, each with a pause-aware `run(id, brief)`. Sections expose what the tour needs through `tourHooks`.
- First-time visitors get the highlight edition: the seven chapters marked `hl: true`, finished within 55 seconds of page load. That includes the opening titles. The chapter menu opens the full showcase.
- The opening titles close at 4.7 seconds and their last line finishes drawing at 3.4 seconds. If you change the CSS delays, change `autoTimer` too.
- Reel entries are `[folder, key, startSec, durationSec, title, subtitle]`.
- For automated checks the page exposes `yr26tour`, `yr26reel` and `yr26snd`.

## Tests

Independent parts can run side by side. Two at a time is the safe limit on a 16 GB machine: with four, the CPU saturates and timing checks fail for the wrong reason.

```
python tests/browser_test.py                    # everything
python tests/browser_test.py --part tour        # core, desktop, tour, mobile or full
python tests/visual_check.py --views phone      # desktop, tablet, phone, compact, landscape, tablet-landscape, zoom125, zoom200
```

- `full` plays the highlight edition in real time and measures title reading time, stuck counters and dock opacity inside the page.
- Add `--base https://dacameragirl.github.io/Year-In-Review-2026/` to test the live site.
- Read each command's own exit code and its "N of N checks passed" line. A run that crashes prints no such line, and a trailing `grep` or `tail` hides the failure.
- Every fix needs a check that fails without it. Never weaken or delete an assertion to get a pass.
- Report each check as passed, failed, skipped or not run, and say where it ran. A local pass is not a live-site pass.

## Rollback

Revert the release commit on `main` and push. Pages then republishes the previous version.
