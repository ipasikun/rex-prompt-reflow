# Rex · Duplicate prompt lines after a resize

[Full report (PDF, 8 pages)](docs/Rex-prompt-reflow-v2.pdf) · [Minimal C example](repro/minimal.c) · [Run the tests](docs/running.md) · [Measurements](data/) · [Bash and Nushell](docs/bash-nu/README.md)

Narrowing a Rex pane can leave an old path above a two-line prompt in fish and zsh. **The cursor moves down before the shell repaints.** A program that moves up one row to replace its prompt then misses the old first line.

**Bash and Nushell follow-up.** With a full input row, Nushell can leave a second path when the pane widens again. Plain Bash can repeat the input line while keeping one path. [See the window captures, controls and reproduction steps.](docs/bash-nu/README.md)

The [Rex probe](repro/probe.py) reproduces the duplicate without a shell. The screenshots below show one resize from 76 to 75 columns, followed by one repaint. `OUT` is earlier output. The test writes `OLD` and `NEW` so you can see which row survives.

![Three Rex captures after narrowing to 75 columns. Omitting the redraw option with 76 written cells leaves OLD above NEW. Enabling redraw or writing only 75 cells leaves NEW alone.](docs/reflow.png)

## Reproduce it in memory

The [48-line C example](repro/minimal.c) creates a fresh terminal for each case, writes an OSC 133 A/B prompt, resizes the terminal, reads the cursor row and repaints once. This example runs entirely inside libghostty-vt. It needs no Rex server, shell configuration or window.

On macOS, unpack the official [libghostty-vt 1.1.0 XCFramework](https://lib.ghostty.org/vt/installing.html) in the repository root. Run these commands from that directory.

```sh
SDK=ghostty-vt.xcframework/macos-arm64_x86_64
cc -std=c11 -I"$SDK/Headers" repro/minimal.c "$SDK/libghostty-vt.a" -o minimal
./minimal
```

[Recorded output](data/releases/minimal-1.1.0.txt) for **80 → 79 columns**. Rows are one-based. Each slash separates two screen rows.

| First line | OSC 133 A option | Cursor before → after resize | Buffer after repaint |
|---|---|---|---|
| 79 cells | omitted | 3 → 3 | `OUT / NEW / >` |
| 80 cells | omitted | **3 → 4** | **`OUT / OLD / NEW / >`** |
| 80 cells | `redraw=1` | 3 → 3 | `OUT / NEW / >` |

The screenshot and the C example use different widths to show the same one-cell boundary. With empty input and room below the cursor, the first line wraps when its written width exceeds the **new** pane width. Trailing spaces count. A 78-cell line in an 80-column pane first failed at 77.

## What else triggers it?

| Reproduction | What we observed | Evidence |
|---|---|---|
| Show the left sidebar, 106 → 75 columns | One extra path each time, three cycles | [Window captures](docs/sidebar.png) |
| Open a right split, 75 → 35 columns | Three extra paths in three cycles. A height-only split added none. | [Layout measurements](data/Rex.csv) |
| Type after `❯ `, then narrow 80 → 75 | With an eight-cell first line, 72 ASCII characters stayed clean. At 73 the insertion point wrapped in fish and zsh. | [Input captures](docs/input.png) · [Cursor positions](data/cursor.csv) |
| Add `redraw=1` to fish’s existing A marker before resizing | After ten width changes, one path remained instead of nine. A second marker was unnecessary. | [Relay code](repro/fish_relay.py) · [Counts](data/relay.csv) |

## What should a new pane assume?

In **125 paired cases**, Rex and standalone libghostty-vt agreed on cursor position and trimmed screen text before resize, after resize and after repaint. The embedded library version in Rex is unknown. The [macOS comparison](docs/macos.md) measured cursor positions in standalone Ghostty and also captured screen text in Rex.

The [libghostty-vt C constructor](https://github.com/ghostty-org/ghostty/blob/vt-1.1.0/src/terminal/c/terminal.zig) starts with prompt redraw disabled. In the Ghostty macOS app, Tide kept the cursor on row 2 across 21 size changes. Explicit `redraw=0` made its cursor rows match the Rex default.

> **Open question for Rex maintainers**
>
> When a shell marks its prompt with OSC 133 A/B and omits `redraw`, should Rex supply a redraw hint for integrations known to repaint? In the [no-repaint control](data/controls.csv), forcing `redraw=1` left the prompt blank.

A separate [reset test](repro/reset_min.c) found that a full reset changed the implicit behavior in libghostty-vt 1.1.0. Use fresh terminals for comparisons. [Results and limits](data/README.md)

## Verify the recorded results

These three checks use only Python’s standard library and local data. They do not start Rex or run shell prompts.

```sh
python3 -B checks/verify_results.py
python3 -B checks/verify_mac.py
python3 -B checks/verify_shell_cycle.py
```

For live testing, review the [run guide](docs/running.md) first. It covers session creation, cleanup, dependencies and the optional shell tests.

---

**Original tests, 13 December 2026** · Apple silicon · macOS 27.3 · Rex 1.0.1 (2388) · Rex Server 1.0.2-preview.3 (`b74a3a36`) · fish 4.9.3 · zsh 5.9 · Tide 6.2.1 · Ghostty tip `a5ed303d0`

**Follow-up, 13 December 2026** · Rex snapshot 2389 · Bash 3.2.57 and 5.3.20 · Nushell 0.117.0 · same server and Ghostty tip

Independent reproduction by a Rex user. OpenAI Codex assisted with testing and analysis.
