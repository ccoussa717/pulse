# Pulse

A terminal monitor with a rolling history for local processes, agent runtimes
and Ollama. The TUI runs natively on Apple Silicon and x86-64 Linux.

The CPU and RAM area graphs use a fixed 0–100% scale and scroll one column
per sample (about two seconds). Press `5` for live logical CPU bars and
temperature zones. Use ↑/↓ to page. Rewind shows the same measurements
at the selected time. Older recordings may have no per-core data.

Linux reads hwmon labels. Apple Silicon probes read-only AppleSMC keys
(`Te` efficiency and `Tp` performance zones). Sensor support varies by chip
and OS. Zone numbers don't establish a one-to-one mapping with logical
cores. Missing readings are unavailable, never inferred from CPU load.

## Homebrew (after the first release)

Apple Silicon on macOS 15+ or x86-64 Linux (Ubuntu 24.04 or newer).

```
brew install ccoussa717/tap/pulse
pulse
```

Homebrew installs a precompiled TUI plus Python and a pinned psutil wheel.
Opening the UI starts a local recorder if needed. Quit with Q. For history
between sessions, quit the UI and run `brew services start pulse`. Stop
background recording with `brew services stop pulse`. `brew test pulse`
checks the sampler in temporary storage. On macOS data stays under
`~/Library/Application Support/Pulse`. The Mac view shows core count,
unified memory, swap, home volume usage and visible process families.
GPU utilization and Linux cgroup events aren't available.

## Controls and data

`pulse` opens the terminal. Use 110 × 34 or larger for the full overview.
`1–5` pick a view. Select with ↑/↓, Enter freezes and inspects, Space
pauses/resumes, ←/→ move one sample, `[`/`]` jump to incidents, `+`/`-`
zoom, `c` compares live minus selected in percentage points, `l` returns
live. Click a tab or the timeline, scroll with the wheel, `?` for keys, `q` quits.

The top plots end at the selected frame. The bottom plot follows live CPU
with a cursor for replay. Columns show peak CPU. Gaps in recording are
not interpolated: the axis counts samples, not wall time. Old frames expire
even while paused. The bottom warning shows the most recent recorded event,
not necessarily an ongoing condition.

`pulse snapshot`, `pulse agents --json`, `pulse models`, `pulse history --since 30m`,
`pulse incidents --today`, `pulse inspect opencode`, `pulse compare 14:00 14:30`
read the local database. Compare accepts sample IDs or local clock minutes
today. Missing metrics are null or -1. Session IDs and model billing are not
inferred. Ollama's context is capacity, not usage. The model list refreshes
every ten seconds from localhost:11434/api/ps (no inference requests).

On Linux, the recorder stores up to 3,600 samples
(nominally two hours) under `~/.local/state/pulse`. No remote sink.
Samples retain top 32 processes, up to 32 recognized runtime groups and
15 busiest descendants per group. Grouping uses short process names and
ancestry, not verified agent identities. CPU is per core in tables; summed
RSS can double-count shared pages. Cgroup counters are shared by all tasks
in that scope. A dash for a memory limit means unlimited or unavailable.
Disk % is root filesystem occupancy; throughput is host-wide. The first
accessible AMD device supplies GPU data.

## Build here

From `~/pulse` with Blood 0.0.29, clang, ncursesw and SQLite development
headers, Python 3 with psutil, and tmux:

```
.toolchain/blood build pulse.main -o pulse
.toolchain/blood test --engine native
python3 check.py
systemctl --user enable --now "$PWD/pulse.service"
python3 terminal_test.py
```

`main.blood` owns drawing, navigation and replay. `bridge.c` connects the
terminal and SQLite. `recorder` is the Linux sampler and JSON CLI. The PTY
test expects live data, an agent runtime and a few samples. The service
assumes this directory is `~/pulse`. Use `./run` as the command entry point.
