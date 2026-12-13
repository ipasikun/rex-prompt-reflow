"""Measure two resize cycles in a private Rex session. No commands are submitted."""
import argparse
import csv
from pathlib import Path
import shutil
import tempfile
import time

from probe import TestSession


def command(kind, executable, folder, integration):
    if kind == "nu":
        rc = folder / "config.nu"
        rc.write_text(
            '$env.config.show_banner = false\n'
            '$env.config.shell_integration.osc133 = true\n'
            '$env.PROMPT_COMMAND = {|| "~" + (char nl) }\n'
            '$env.PROMPT_COMMAND_RIGHT = {|| "" }\n'
            '$env.PROMPT_INDICATOR = "❯ "\n',
            encoding="utf-8",
        )
        env = folder / "env.nu"
        env.touch()
        return [executable, "--no-history", "--config-home", str(folder),
                "--env-config", str(env), "--config", str(rc), "-i"]
    rc = folder / "bashrc"
    script = "unset HISTFILE PROMPT_COMMAND\nset +o history\nPS1='~       \\n❯ '\n"
    if integration:
        script += 'source "/Applications/Ghostty.app/Contents/Resources/ghostty/shell-integration/bash/ghostty.bash"\n'
    rc.write_text(script, encoding="utf-8")
    return [executable, "--noprofile", "--rcfile", str(rc), "-i"]


def trial(opts, count, folder):
    shell = command(opts.shell, opts.executable, folder, opts.ghostty_bash)
    variables = {k: str(folder) for k in (
        "HOME", "XDG_CONFIG_HOME", "XDG_CACHE_HOME", "XDG_DATA_HOME",
        "XDG_STATE_HOME", "CFFIXED_USER_HOME",
    )}
    variables.update(SHELL=shell[0], INPUTRC="/dev/null", HISTFILE="/dev/null",
                     BASH_SILENCE_DEPRECATION_WARNING="1", LC_ALL="en_US.UTF-8")
    env = [item for k, v in variables.items() for item in ("--env", f"{k}={v}")]
    test = TestSession(opts.rex, folder)
    try:
        info = test.info("new", test.label, "--json", "-c", str(folder),
                         "--shell=none", *env, "--", *shell)
        test.session = info["session_id"]
        block = info["initial_windows"][0]["block_ids"][0]
        test.ids.append(block)

        def capture():
            return test.run("capture", "-b", block, "--trim").rstrip()

        def check_width(cols):
            size = test.info("block", "call", "-b", block, "size")
            if (size["columns"], size["rows"]) != (cols, 24) or size.get("owner"):
                raise RuntimeError("Expected a detached pane at the requested size")

        deadline = time.monotonic() + 8
        while capture() != "~\n❯":
            if time.monotonic() > deadline:
                raise RuntimeError("Could not confirm the synthetic prompt")
            time.sleep(.08)
        check_width(80)
        test.run("send", "-b", block, "x" * count)
        rows = []
        for step, width in enumerate([80, 75, 80, 75, 80]):
            if step:
                test.resize(block, width, 24)
            time.sleep(.35)
            check_width(width)
            txt = capture()
            if not step and txt != "~\n❯ " + "x" * count:
                raise RuntimeError("Unexpected starting input")
            if set(txt) - set("~❯ x\n"):
                raise RuntimeError("Unexpected output in the test pane")
            rows.append((opts.shell, count, step, width, txt.count("~"),
                         txt.count("❯"), txt.count("x"), txt.replace("\n", r"\n")))
        return rows
    finally:
        test.close()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("shell", choices=["nu", "bash"])
    p.add_argument("--executable", help="Path to the shell binary")
    p.add_argument("--rex", default=shutil.which("rex") or
                   "/Applications/Rex.app/Contents/Helpers/Rex Server.rex/Contents/MacOS/rex")
    p.add_argument("--ghostty-bash", action="store_true",
                   help="Explicitly source the Ghostty macOS integration in Bash 5.3")
    p.add_argument("--csv", type=Path, required=True, help="New output file")
    opts = p.parse_args()
    opts.executable = shutil.which(opts.executable or opts.shell)
    if not opts.executable:
        p.error("Shell executable missing")
    opts.executable = str(Path(opts.executable).resolve())
    if opts.ghostty_bash and opts.shell != "bash":
        p.error("--ghostty-bash only applies to Bash")
    if opts.ghostty_bash and not Path("/Applications/Ghostty.app/Contents/Resources/ghostty/shell-integration/bash/ghostty.bash").is_file():
        p.error("Ghostty integration script missing")
    with opts.csv.open("x", newline="", encoding="utf-8") as out:
        writer = csv.writer(out)
        writer.writerow("shell typed step cols paths arrows xs text".split())
        for n in [72, 73, 74, 78]:
            with tempfile.TemporaryDirectory(prefix="rex-cycle-") as tmp:
                rows = trial(opts, n, Path(tmp).resolve())
                writer.writerows(rows)
                print(n, "typed, paths", [r[4] for r in rows], "arrows", [r[5] for r in rows])


if __name__ == "__main__":
    main()
