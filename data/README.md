# Reading the measurements

[Back to the report](../README.md) · [How to run the probes](../docs/running.md) · [macOS test conditions](../docs/macos.md)

A **cell** is one terminal column in these ASCII tests. Coordinates start at 1. Screen fields use literal `\n` for row breaks. The original Ghostty comparison recorded cursor positions. The later Bash and Nushell tests also sampled the first column.

## Bash and Nushell follow-up

[Results and data dictionary](../docs/bash-nu/README.md) · [Detached Rex](bash-nu/rex.csv) · [Ghostty tip](bash-nu/ghostty-tip.csv) · [Mac sidebar](bash-nu/sidebar.csv)

## Rex and the standalone library

Each pair uses the same prompt bytes, size change and repaint. The probes sample the initial state, the resized state before repaint and the state after repaint. All 125 pairs agreed on the cursor and trimmed text.

| Cases | What changed | Source | Results |
|---:|---|---|---|
| 53 | Width, fill, OSC options and height | [probe.py](../repro/probe.py) | [Rex](vt-rex.csv) · [libghostty-vt](standalone.csv) |
| 24 | Previous markers, erasure, repaint timing and a fish trace | [controls.py](../repro/controls.py) | [Controls](controls.csv) |
| 24 | Fresh terminal, clear and reset variants | [reset_cases.py](../repro/reset_cases.py) | [Reset cases](resets.csv) |
| 24 | Input, last column, bottom row and right prompt | [edge_cases.py](../repro/edge_cases.py) | [Edge cases](edge.csv) |

The first 101 comparisons used libghostty-vt 1.0.2 and were checked against 1.0.1 and 1.1.0. The last 24 used 1.1.0. At the bottom of a full screen, scrolling can keep the cursor on the final row while the old prompt survives. Check the buffer as well as the cursor.

## Width sweep

For an idle prompt starting at column 1, let **L** be the first line’s written width and **W** the new terminal width. With a hard newline, autowrap enabled, space below the cursor and no redraw hint, the number of extra physical rows was `floor((L − 1) / W)`. The first stale row appeared at **L > W**. Moving the cursor alone left the unwritten cells empty.

[Each release](summary.csv) was tested in memory at starting widths of 40, 80, 120 and 160 columns. The [sweep](../repro/sweep.c) tried every line length from 3 through the original width, destination widths from 8 through the original width plus 4, and both spaces and dots. There were 92,048 cases per mode per release.

| libghostty-vt | Old row retained, option omitted | Old row retained, `redraw=1` |
|---|---:|---:|
| 1.0.0 | 42,224 | 42,224 |
| 1.0.1 | 42,224 | 0 |
| 1.0.2 | 42,224 | 0 |
| 1.1.0 | 42,224 | 0 |

In [the 1.1.0 table](releases/cases-1.1.0.csv) and sweep output, **0 means the option was omitted**. The explicit protocol value `redraw=0` was tested separately. The [small summary](sweep-1.1.0.csv) is easier to view in a browser.

## Fish and zsh

- [Idle prompts](shells.csv) cover 70 cases in fish, zsh and Tide. All 22 unprotected overflows duplicated the path. The 13 fits and the 35 explicit redraw cases stayed clean.
- [Repeated resizes](repeated.csv) and [the marker relay](relay.csv) isolate the option from the number of markers. The five relay runs ended with 9, 1, 9, 1 and 9 paths for pass-through, explicit 1, explicit 0, explicit 1 and pass-through. [Captured fish suffixes](fish-trace.txt) show the corresponding buffer states.
- [Typed input](input.csv), [five widths](input_sweep.csv), [edge repeats](input_repeat.csv) and [cursor positions](cursor.csv) cover a short first line. At 75 columns, the arrow, space and 73 typed characters filled the row. The cursor needed one more cell.

![At 75 columns, fish and zsh both show one path with 72 typed characters, two with 73, and one with 73 plus redraw enabled.](../docs/input.png)

The first duplicate occurred at 18, 38, 58, 73 and 77 typed characters for widths 20, 40, 60, 75 and 79. At the original right edge (78 characters plus the two-cell prompt), fish and zsh differed. The tests do not establish a general rule for longer commands or wide Unicode characters.

## Reset behavior

The [in-memory reset test](../repro/reset_min.c) needs no repaint. In [1.1.0](reset_min.csv) a new terminal reported row 4 after narrowing. After a full reset it reported row 3 for identical bytes with the option omitted. An explicit 0 or 1 produced stable rows across reset variants.

[One experimental build](experiment/reset-vt-1.1.0-patched.csv) preserved the initial redraw setting across a full reset. Its results are included for comparison only. This experiment left the fresh-pane behavior unchanged. No patch or binary is shipped here.

The [reflow](screens/states.csv) and [input](screens/input-states.csv) capture logs include hashes of original frames. Only the cropped comparison images are published. The hashes refer to the originals.
