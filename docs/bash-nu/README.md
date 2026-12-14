# Nushell repeats the path. Bash can repeat the input.

[Full report (PDF)](../Rex-prompt-reflow-v2.pdf) · [Overview](../../README.md) · [Run the probe](../../repro/shell_cycle.py) · [Rex data](../../data/bash-nu/rex.csv) · [Ghostty data](../../data/bash-nu/ghostty-tip.csv) · [Sidebar data](../../data/bash-nu/sidebar.csv)

With **73 unsubmitted characters** in a two-line Nushell prompt, the first copy appeared when I widened a Rex pane back to 80 columns. A test that stops after narrowing to 75 misses it. Bash kept one path, but in a plain shell the second line appeared twice.

## Nushell 0.117.0

In a fresh 80 × 24 pane, use a short first line (`~` alone or padded to eight cells) and a two-cell prefix (`❯` and one space) on the next line. Leave the cursor at the end of 73 ASCII `x` characters. Keep the input unchanged and pause after each resize. The two-cell prefix and the 73 characters exactly fill the narrower row. With empty input, neither shell duplicated the path in the 80 → 79 test.

The table counts all visible `~` characters, including the current prompt. Each row ends with a single arrow.

| Terminal and OSC 133 setting | 80 | 75 | 80 | 75 | 80 |
|---|---:|---:|---:|---:|---:|
| Rex, Nushell defaults | 1 | 1 | **2** | 2 | **3** |
| Rex, explicit `redraw=1` | 1 | 1 | 1 | 1 | 1 |
| Ghostty tip, Nushell defaults | 1 | 1 | 1 | 1 | 1 |
| Ghostty tip, explicit `redraw=0` | 1 | 1 | **2** | 2 | **3** |
| Ghostty tip, OSC 133 disabled | 1 | 1 | **2** | 2 | **3** |

The original 73-character series includes five Rex runs and six Ghostty runs with default markers. They agree within each terminal. Both one-cell and eight-cell first lines reproduced the Rex sequence. The relay changed the existing A marker before resize. Ghostty with default markers and Rex with explicit redraw sometimes left a blank row above the prompt.

**Timing.** In [Rex run `nu_cycle-1`](../../data/bash-nu/rex.csv), a relay delayed the resize notification to Nushell. At the first return to 80 columns, the buffer still contained one path before repaint and two afterward. The cursor went from row 3, column 1 to row 3, column 76. Direct runs reproduced the same counts.

| Input length | Narrow width | First duplicate in Rex |
|---|---:|---|
| 72 or 74 | 75 | None in two cycles |
| 58, 73 or 77 | 60, 75 or 79 respectively | When widening back to 80 |
| 78 | 60, 75 or 79 | On narrowing, since the input row already filled the original 80 columns |

### Reproduce with the Rex sidebar

In a separate run I kept the Mac window fixed at 34 rows. Hiding the sidebar gave 137 columns and showing it gave 106. With 104 characters, two independent runs gave **1 → 1 → 2 → 2 → 3**. With 103, the path stayed single. With 135, the first duplicate appeared on narrowing.

![Rex window crops from the same Nushell session. One path at 106 columns, two at 137 and three after the second cycle.](nushell-cycle.png)

The three crops correspond to steps 1, 2 and 4 of `nu-fill-2` in [sidebar.csv](../../data/bash-nu/sidebar.csv). The prompt contains a single tilde on its first line. The sidebar itself was cropped to omit session names.

## Bash 3.2.57 and 5.3.20

In both terminals the plain Bash prompt kept **one path**. At 80 → 75 with 73 characters it showed **two arrows**. Rex captured two visible copies of the same input. No command was submitted. In Ghostty only the first column and cursor were measured.

With the Ghostty tip `ghostty.bash` script loaded manually in Bash 5.3, both terminals kept a single arrow in this test. The script emits `redraw=last` and marks prompt lines separately. This comparison covers the whole integration script. It does not isolate the flag.

![Two Rex panes after showing the sidebar. Plain Bash shows two input lines. Bash with the Ghostty script shows one. Both show one path.](bash-input.png)

The crops show the two Bash panes at 106 columns. Both displayed the same counts on each narrowing. See steps 1 and 3 of `bash-plain` and `bash-hook` in [sidebar.csv](../../data/bash-nu/sidebar.csv).

**Why the distinction matters.** In a separate idle Bash test with a full-width first line, forcing `redraw=1` removed the path on the first resize. Bash repainted the final line only. See Rex `baseline-5` and `baseline-13`, and Ghostty `base-9`. A global full-prompt redraw policy could hide valid output.

## Reproduce in a fresh pane

For a manual Nushell test, use the following temporary configuration in a fresh Nu session. Type the test input without pressing Enter. In Rex, start Nu directly in a new pane to avoid inheriting an earlier prompt’s redraw setting. The example assumes Nu is on the server’s PATH.

```sh
rex window new --shell=none -- nu --no-config-file --no-history
```

In that Nu pane, set the prompt for this session.

```nu
$env.config.shell_integration.osc133 = true
$env.PROMPT_COMMAND = {|| "~" + (char nl) }
$env.PROMPT_COMMAND_RIGHT = {|| "" }
$env.PROMPT_INDICATOR = "❯ "
```

The [Rex probe](../../repro/shell_cycle.py) automates two cycles per input length with a fresh detached 80 × 24 pane for each run. It uses the local Rex CLI, a running local server and Python 3.11+. Review the [session and cleanup notes](../running.md) first. The script uses temporary startup files. It sets the width of the first prompt line to one cell in Nu and eight in Bash. It checks the session label and block IDs before closing each test session. Use a new output filename for each invocation.

```sh
python3 -B repro/shell_cycle.py nu --csv my-nu.csv
python3 -B repro/shell_cycle.py bash --executable /bin/bash --csv my-bash3.csv
python3 -B repro/shell_cycle.py bash --executable /opt/homebrew/bin/bash --csv my-bash5.csv
python3 -B repro/shell_cycle.py bash --executable /opt/homebrew/bin/bash --ghostty-bash --csv my-hook.csv
```

Adjust the Bash 5 path to your installation. The last command explicitly sources Ghostty’s bundled macOS script. The probe covers the direct Rex cases only. Ghostty, sidebar toggles and marker overrides were separate experiments.

## Measurement notes

- [rex.csv](../../data/bash-nu/rex.csv) contains 572 samples from 94 runs. `text` is the trimmed Rex capture with literal `\n` row separators. Where recorded, `frozen` precedes shell repaint. Blank height fields in `nu_cycle` correspond to 24 rows.
- [ghostty-tip.csv](../../data/bash-nu/ghostty-tip.csv) contains 510 samples from 87 runs. A PTY relay delayed resize delivery while we measured cursor position and the first cell of each of the first 15–16 rows in a test window. `before` and `after` read top to bottom. A dot represents a blank. For example, `~.❯` has a gap while `~~❯` has two paths. These measurements do not represent a full text capture. A full reset separated cases in shared windows. The main cases also ran in fresh windows.
- [sidebar.csv](../../data/bash-nu/sidebar.csv) contains 30 samples from six additional Mac runs. Each capture used the actual sidebar control. We checked the text against Rex’s buffer and used only terminal crops in the figures.
- `plain` means Bash without integration or Nu with built-in OSC 133. `none` disables OSC 133 in Nu. `integration` loads Ghostty’s Bash script. `ab` adds plain A/B markers to Bash. `on` and `off` specify 1 and 0. Ghostty’s `marker` field records the original payload before relay changes. `padding` is the total first-line width, with 0 denoting a full initial row. `xs` counts visible copies of the character, not the shell’s internal edit buffer.
- With empty input and 80 written cells on the first line, narrowing to 79 in plain Bash and Nu left a gap before the arrow in both terminals. In the ten-resize fish control, Rex retained nine paths and Ghostty one.

**Scope** · Apple silicon · macOS 27.3 · Rex 1.0.1 snapshot 2389 · Rex Server 1.0.2-preview.3 (`b74a3a36`) · Ghostty tip 19163 (`a5ed303d0`) · 13 December 2026. Each `x` and the arrow occupied one cell in these tests. The measurements describe these builds and prompts. They do not establish which component should change.
