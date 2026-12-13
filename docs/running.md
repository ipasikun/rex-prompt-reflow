# Run the reproductions

Start in the repository root. All data needed to review the findings is [available as text](../data/README.md). There are no prebuilt executables. The Python scripts use the standard library. Use Python 3.11 or newer for the PTY tests.

| Goal | What runs | Requirements |
|---|---|---|
| Check the published data | [Three checks](../checks/) | Python only |
| Isolate reflow | [In-memory C example](../repro/minimal.c) | C compiler and libghostty-vt |
| Reproduce in Rex | [Synthetic PTY child](../repro/probe.py) | Python, local Rex CLI and running local server |
| Compare fish and zsh | [Interactive probes](../repro/shell_cases.py) | The Rex setup above, fish and macOS zsh |
| Compare Bash and Nushell | [Two resize cycles](../repro/shell_cycle.py) | The Rex setup above and the selected shell |

## Read the evidence offline

```sh
python3 -B checks/verify_results.py
python3 -B checks/verify_mac.py
python3 -B checks/verify_shell_cycle.py
```

The first check compares the recorded results with the width model, shell counts and reference runs. The second checks cursor trajectories and layout changes. The third verifies the Bash and Nushell comparisons, including the sidebar captures. These commands only read local files. The original unredacted window captures are excluded.

## Build the C examples

On macOS, follow the [official installation and verification instructions](https://lib.ghostty.org/vt/installing.html) for the 1.1.0 XCFramework. Put the unpacked `ghostty-vt.xcframework` in the repository root. The library, headers and compiler output stay local.

```sh
SDK=ghostty-vt.xcframework/macos-arm64_x86_64
for tool in minimal reset_min replay sweep; do
  cc -std=c11 -O2 -Wall -Wextra -I"$SDK/Headers" "repro/$tool.c" "$SDK/libghostty-vt.a" -o "$tool"
done
./minimal
./reset_min
./sweep > my-sweep.csv
python3 -B repro/trace_replay.py ./replay
python3 -B repro/probe.py --full --library-only --replay ./replay --csv my-standalone.csv
```

These examples run in memory. Compare [minimal output](../data/releases/minimal-1.1.0.txt), [reset rows](../data/reset_min.csv), [sweep totals](../data/sweep-1.1.0.csv), [fish trace](../data/releases/trace-1.1.0.txt) and [standalone cases](../data/releases/standalone-1.1.0.csv). To regenerate the full table, run `./sweep --all > my-cases.csv`.

The optional `./reset_min --assert-parity` exits 1 when the implicit redraw behavior differs after a full reset, as observed in 1.0.1 through 1.1.0. It exits 0 on parity or 2 if a control fails. For a different release, rebuild against matching headers and library.

## Run the three cases in Rex

> [!IMPORTANT]
> Use a local test server with no remote target selected. Read [TestSession](../repro/probe.py) first. It creates a detached session and test windows, sends synthetic keystrokes, resizes the panes and reads their buffers. It checks the session label and block IDs before closing the test session. Leave the session detached. A connected client can change its size. If the layout changes, the cleanup stops and leaves the session open.

```sh
python3 -B repro/probe.py
```

The default test requires neither the C library nor an interactive shell. The CLI runs with server autostart disabled. Use `--rex /path/to/rex` to select the binary explicitly. The three cases should end with these buffers on the tested version.

```text
79 cells → 79 columns              OUT / NEW / >
80 cells → 79 columns              OUT / OLD / NEW / >
80 cells → 79 columns, redraw=1    OUT / NEW / >
```

## Bash and Nushell

[Run two complete resize cycles](bash-nu/README.md#reproduce-in-a-fresh-pane) to check both the narrowing and widening steps with unsubmitted input.

## Optional suites

The commands below create multiple short-lived test panes. Use a fresh CSV filename for each run. The first four commands compare the Rex buffers with `./replay`. Add `--library-only` to those commands to run them without Rex.

```sh
python3 -B repro/probe.py --full --replay ./replay --csv my-rex.csv
python3 -B repro/controls.py --replay ./replay --csv my-controls.csv
python3 -B repro/reset_cases.py --replay ./replay --csv my-resets.csv
python3 -B repro/edge_cases.py --replay ./replay --csv my-edge.csv
```

The remaining scripts use real shells. Run them individually on a test machine. The input tests type synthetic characters without submitting a command.

```sh
python3 -B repro/shell_cases.py --csv my-shells.csv
python3 -B repro/fish_relay.py --csv my-relay.csv
python3 -B repro/repeated.py --csv my-repeated.csv
python3 -B repro/real_input.py --csv my-input.csv
python3 -B repro/input_sweep.py --csv my-input-sweep.csv
python3 -B repro/input_repeat.py --csv my-repeat.csv
python3 -B repro/cursor_check.py --csv my-cursor.csv
```

- The regular shell suite uses isolated startup files. The optional `--tide` flag copies and runs the local fish configuration, including its startup commands. Omit it unless you have reviewed that configuration and want to test the same Tide setup. The published 70 rows include 10 Tide cases.
- The relay changes the existing OSC 133 A marker before the resize. The cursor probe delays delivery of the resize to the child until it measures the cursor.
- Reset probes send control sequences only to fresh test panes. A full reset can erase state in a working session.
- The [macOS comparison](macos.md) describes a separate app-level experiment. Its measurements are included. These commands do not drive the Mac app UI.
