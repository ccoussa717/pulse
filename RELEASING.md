# Pulse releases

Run **Build Pulse** manually to smoke-test both native builds without
publishing. The workflow uses a pinned Blood release, runs the native tests,
and exercises the recorder and terminal in a temporary directory. It
archives only the compiled TUI, launcher, recorder, sensor adapter and VERSION.

Commit one `MAJOR.MINOR.PATCH` bump in `VERSION` per push to `main`.
After both builds pass, Actions creates an annotated `vMAJOR.MINOR.PATCH`
tag on that exact commit. For offline use run `python3 tag_version.py`
from the committed checkout. It never pushes or moves tags. Run
`python3 test_version.py` to check this in an isolated repository.

Tags pushed with the workflow token do not trigger another push workflow.
After release approval, run **Build Pulse** on the new tag with `publish`
checked, or use `gh workflow run release.yml --ref vX.Y.Z -f publish=true`
with the actual tag. Pushing a local version tag directly also publishes.
The publish job waits for both architectures, creates
a draft with both archives and SHA256SUMS, then publishes it. If publication
is interrupted, inspect the draft before retrying. Never replace published
assets; use a new version.

In `ccoussa717/homebrew-tap`, dispatch **Refresh Pulse** or wait for its
next scheduled run. Confirm both install tests passed and the formula
landed. The release workflow only needs write access to its own repository.
