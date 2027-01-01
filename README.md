# Pulse

**Rewind your terminal monitor to see what was running when your machine slowed down.**

Pulse records CPU, memory, busy processes, agent process trees and loaded
Ollama models about every two seconds. The last 3,600 samples stay in a
local SQLite database. That's roughly two hours of continuous recording.

![Pulse Overview showing live CPU and RAM graphs, agent runtimes, busy processes and a two-hour CPU timeline](docs/screenshots/overview.png)

[Screenshots](#pulse-in-action) · [Install](#install) · [Investigate a spike](#investigate-a-spike) ·
[Keys](#keys) · [JSON reports](#json-reports) · [Build from source](#build-from-source)

## Install

The personal Homebrew tap is pending its first public release. Until then,
[build from source](#build-from-source) or use an existing private install.
The planned Homebrew builds target Apple Silicon on macOS 15+ and x86-64
Linux (Ubuntu 24.04 or newer).

```sh
# Once the public formula is available:
brew install ccoussa717/tap/pulse
pulse --version
pulse
```

Use a UTF-8 terminal at least 72 × 22, ideally 110 × 34. Give the recorder
a few seconds to collect its first sample. **Press `q` to quit.**

The Homebrew launcher starts a recorder if needed. To keep recording while
the interface is closed, quit Pulse and run `brew services start pulse`.
Use `brew services stop pulse` to stop background recording.

## Investigate a spike

Suppose a build finished and your laptop is responsive again. The current
process list won't tell you what was busy a minute ago.

1. Click the spike in the bottom CPU timeline, or press `[` to jump to
   the previous recorded incident. Check the time beside **REWIND**.
2. Press `2` to see the busiest recorded processes at that instant.
   Press `1` to check whether a recognized runtime owned the busy workers.
   Select a row with ↑/↓ and press Enter for details.
3. Press `Esc`, then `c` to compare live usage against that sample.
   A CPU change of −60 points means usage fell from, for example, 80% to 20%.
4. Press `l` to follow live samples again.

Pulse can only show what it recorded. Short jobs can fall between samples,
and the oldest samples expire even while you're paused.

## Pulse in action

These captures come from Pulse running on Linux. The Overview above is live.
The three views below show recorded samples. The hostname is anonymized.

### History · `4`

The CPU cooled down before we opened Pulse. The History tab still shows
when it crossed 90°C. Press `[` to jump back through those incidents.

![History in rewind mode with temperature incidents and a cursor on the CPU timeline](docs/screenshots/history.png)

### Processes · `2`

At 19:14:14, Blender was using 1,125.9% CPU, equivalent to about 11 fully
busy logical CPUs. The yellow comparison row shows how much usage changed
between that sample and the live view.

![Processes at 19:14:14 with Blender at the top and live CPU usage 36 percentage points lower](docs/screenshots/processes.png)

### Cores · `5`

Switch tabs without losing your place. At that same second, the machine
was at 38% CPU overall, but CPU 18 was at 74%. The thermal zone on the
right is a separate sensor reading.

![Cores at 19:14:14 showing individual loads for 32 logical CPUs and a Tctl reading of 92°C](docs/screenshots/cores.png)

## Keys

| Key | Action |
| --- | --- |
| `1` / `2` | Overview / Processes |
| `3` / `4` / `5` | Models / History / Cores |
| ↑ / ↓ | Select a row or page through cores |
| Enter / Esc | Freeze and inspect a row in Overview or Processes / close details |
| Space | Pause or resume live tracking |
| ← / → | Step one sample backward or forward |
| `[` / `]` | Previous or next incident |
| `+` / `-` | Zoom the bottom timeline in or out |
| `c` / `l` | Toggle comparison / return to live |
| `?` / `q` | Show help / quit |

## Reading the graphs

The CPU and RAM area graphs use a fixed 0–100% scale and scroll one column
per sample (about two seconds). Press `5` for live logical CPU bars and
temperature zones. Use ↑/↓ to page. Rewind shows the same measurements
at the selected time. Older recordings may have no per-core data.

Linux reads hwmon labels. Apple Silicon probes read-only AppleSMC keys
(`Te` efficiency and `Tp` performance zones). Sensor support varies by chip
and OS. Zone numbers don't establish a one-to-one mapping with logical
cores. Missing readings are unavailable, never inferred from CPU load.

The top plots end at the selected frame. The bottom plot follows live CPU
with a cursor for replay. Columns show peak CPU. Gaps in recording are
not interpolated: the axis counts samples, not wall time. Old frames expire
even while paused. The bottom warning shows the most recent recorded event,
not necessarily an ongoing condition.

## JSON reports

Reports read the database without starting a recorder. Run Pulse first.

```sh
pulse snapshot                 # Latest retained sample
pulse agents                   # Recognized runtime groups
pulse inspect opencode         # Match a runtime by name or PID
pulse models                   # Last recorded Ollama inventory
pulse history --since 30m      # Summary rows with sample IDs
pulse incidents --today        # Retained events since local midnight
pulse compare 14:00 14:30      # Second sample minus first
```

`snapshot` and `compare` accept sample IDs or local clock minutes
today. Missing metrics are null or -1. Session IDs and model billing are not
inferred. Ollama's context is capacity, not usage. The model list refreshes
every ten seconds from localhost:11434/api/ps (no inference requests).

## Privacy and platform limits

Pulse stores `pulse.db` in `~/Library/Application Support/Pulse` on macOS
or `~/.local/state/pulse` on Linux. Set `PULSE_DIR` for both recorder and
viewer to change it. Pulse doesn't upload samples. Reports can contain
process names, PIDs and model names, so review them before sharing.

macOS shows unified memory, swap and home volume usage. It doesn't report
GPU utilization or Linux cgroup events.

Samples retain top 32 processes, up to 32 recognized runtime groups and
15 busiest descendants per group. Grouping uses short process names and
ancestry, not verified agent identities. CPU is per core in tables; summed
RSS can double-count shared pages. Cgroup counters are shared by all tasks
in that scope. A dash for a memory limit means unlimited or unavailable.
On Linux, disk % is root filesystem occupancy; throughput is host-wide. The first
accessible AMD device supplies GPU data.

## Build from source

From the repository root with Blood 0.0.29 on `PATH`, Clang, ncursesw
and SQLite development headers, and Python 3 with psutil:

```sh
# On macOS, install ncurses and sqlite with Homebrew first:
if [ "$(uname)" = Darwin ]; then
  sh prepare-macos.sh
fi
blood build pulse.main -o pulse
blood test --engine native
./mac-launch --version
./mac-launch
```

`main.blood` owns drawing, navigation and replay. `bridge.c` connects the
terminal and SQLite. `recorder` is the Python sampler and JSON CLI.
Despite its name, `./mac-launch` starts the viewer and recorder on both
platforms. The compiled `./pulse` alone expects an existing database.

For version tags, checksums and Homebrew automation, see
[Releasing Pulse](RELEASING.md). The current source version is in [VERSION](VERSION).
