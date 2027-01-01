# Pulse releases

Run **Build Pulse** manually to smoke-test both native builds without
publishing. The workflow uses a pinned Blood release, runs the native tests,
and exercises the recorder and terminal in a temporary directory. It
archives only the compiled TUI, launcher, recorder and sensor adapter.

After release approval, push a new stable `vMAJOR.MINOR.PATCH` tag to
`ccoussa717/pulse`. The publish job waits for both architectures, creates
a draft with both archives and SHA256SUMS, then publishes it. If publication
is interrupted, inspect the draft before retrying. Never replace published
assets; use a new version.

In `ccoussa717/homebrew-tap`, dispatch **Refresh Pulse** or wait for its
next scheduled run. Confirm both install tests passed and the formula
landed. The release workflow only needs write access to its own repository.
