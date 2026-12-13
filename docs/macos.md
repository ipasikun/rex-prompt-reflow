# Ghostty tip and Rex · 13 Dec 2026

**Environment.** Apple silicon, macOS 27.3, Homebrew fish 4.9.3, system zsh 5.9, Tide 6.2.1. Ghostty for macOS 1.4.1-main+a5ed303d0 (tip 19163). Rex 1.0.1 (2388), Rex Server 1.0.2-preview.3 (b74a3a36). Ghostty was updated from stable 1.4.0 (18457) before the comparison. The tip appcast and GitHub release matched (DMG SHA-256 b098a6c9850b019c8d42fb77c9396e8227815194054d848a8b223b92204cc0d1). The Sparkle signature, notarization and app signing identity were also checked.

## Rex client

![Rex with the sidebar shown and hidden, with and without the redraw hook](sidebar.png)

The native Mac client kept its window size. We used actual Hide Sidebar and Show Sidebar controls for three cycles per case. [Rex.csv](../data/Rex.csv) records the observed tilde counts at each step. The fish test configs only logged dimensions and hook status. Native window observations provided sidebar counts. The split tests used real splits via Rex CLI attached to the Mac client and the trimmed server buffer. The Rex-only fish hook sent `OSC 133;A;redraw=1` before the built-in A marker. With that hook, a single home marker remained. The short prompt control displayed the same two symbols without padding.

| Layout | Measured grid | Extra path rows over 3 cycles |
|---|---|---:|
| Hide → show left sidebar, full-width Tide without the hook | 75 → 106 → 75 columns, 34 rows | 3, all on showing |
| Same layout, Tide with the hook | 75 → 106 → 75 | 0 |
| Same layout, short prompt without the hook | 75 → 106 → 75 | 0 |
| Open → close right split, Tide without the hook | 75 → 35 → 75 columns | 3, all on opening |
| Open → close right split, Tide with the hook | 75 → 35 → 75 columns | 0 |
| Open → close lower split, Tide without the hook | 34 → 15 → 34 rows, 75 columns | 0 |

Delta is relative to each tab's baseline. The initial attachment of an 80-column tab at 75 columns could already leave a stale row. This is why the first screenshot has two tildes. The right split also had one setup cycle before its three measured cycles. The sidebar comparison uses six cropped views from this run.

## Cross-terminal test

[Ghostty-vs-Rex.csv](../data/Ghostty-vs-Rex.csv) contains five fresh runs per program, 21 size changes each, plus starting samples. The first 10 width changes followed the [same sequence as the relay](../data/relay.csv). Steps 12–17 match the Rex sidebar widths. Steps 18–19 change only height. Steps 20–21 test 75 → 40 → 75 because Ghostty clamps programmatic widths to 40. We did not use a Ghostty sidebar. The same PTY relay delayed the child resize until a cursor query had completed, then issued the resize and measured the post-repaint cursor. The wrapper recorded widths and A marker payloads from the synthetic prompt output. The child used an isolated configuration with the Rex-only hook disabled. The test with Tide loaded the same Ghostty fish integration environment for both terminals. The minimal fish test and the synthetic zsh prompt did not require Tide. The explicit controls added redraw=0 or redraw=1 to the existing A marker.

The standalone signed Ghostty macOS app ran these tests in actual windows using the documented CSI 8 resize request with vt-window-resize-allowed enabled only on the test command line. [Ghostty-VT.csv](../data/Ghostty-VT.csv) is an additional no-shell control recording cursor positions at three stages. DSR 6 reports only the cursor position. Direct visual inspection and capture of Ghostty were unavailable. The Rex columns include server text counts. The Ghostty text counts are intentionally blank. No screen-readback protocol was enabled.

With omitted redraw, the cursor remained at row 2, column 3 for all 21 steps in Ghostty for Tide, minimal fish and zsh. The equivalent Rex runs each ended the first 10 changes with 9 tildes and all 21 with 13. Ghostty with explicit redraw=0 matched Rex's default cursor row at every step. With explicit redraw=1 both apps stayed at 2:3 throughout. In the Rex explicit-zero run, one delayed 74-cell render appeared during the transition to 73 columns (step 6), so its count was one higher at the end. These are observations on this build and layout. The terminal input was empty and no previous output occupied the bottom row.

See [Rex sidebar setting](https://www.superlogical.com/rex/docs/reference/mac-settings) and [Ghostty 1.4 VT controls](https://ghostty.org/docs/install/release-notes/1-4-0). No persistent setting changes were used for the probes.
