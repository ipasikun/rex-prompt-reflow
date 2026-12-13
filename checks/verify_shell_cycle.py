"""Check the Bash and Nushell report using the recorded files only."""
from collections import defaultdict
import csv
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data" / "bash-nu"


def require(value, context):
    if not value:
        raise ValueError(context)


def load(name, records, runs):
    grouped = defaultdict(list)
    with (DATA / name).open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    require(len(rows) == records, name)
    for r in rows:
        key = r["run"]
        text = r["after"] if "after" in r else r["text"].replace(r"\n", "\n")
        for field, char in (("paths", "~"), ("arrows", "❯"), ("xs", "x")):
            if field in r:
                require(text.count(char) == int(r[field]), (name, key, field))
        if r["shell"] in ("bash3", "bash5"):
            require(int(r["paths"]) <= 1, (name, key, "duplicate Bash path"))
        if r.get("phase") != "frozen":
            require(len(grouped[key]) == int(r["step"]), (name, key, "order"))
            grouped[key].append(r)
    require(len(grouped) == runs, name)
    return grouped


def counts(rows, column="paths"):
    return "".join(r[column] for r in rows)


def nu_cycles(data, mode, typed=73, narrow=75):
    return [counts(run) for run in data.values()
            if run[0]["shell"] == "nu" and run[0]["mode"] == mode
            and int(run[0]["typed"]) == typed
            and [int(r["cols"]) for r in run] == [80, narrow, 80, narrow, 80]]


def main():
    rex = load("rex.csv", 572, 94)
    ghost = load("ghostty-tip.csv", 510, 87)
    mac = load("sidebar.csv", 30, 6)
    require(nu_cycles(rex, "plain") == ["11223"] * 5, "Nu in Rex")
    require(nu_cycles(ghost, "plain") == ["11111"] * 6, "Nu in Ghostty")
    require(nu_cycles(rex, "on") == ["11111"], "Nu opt-in")
    for mode in ("off", "none"):
        require(nu_cycles(ghost, mode) == ["11223"], mode)
    for width in (60, 75, 79):
        require(set(nu_cycles(rex, "plain", width - 2, width)) == {"11223"}, width)
        require(set(nu_cycles(rex, "plain", 78, width)) == {"12233"}, width)
        require(set(nu_cycles(ghost, "plain", 78, width)) == {"11111"}, width)
    for typed in (72, 74):
        require(nu_cycles(rex, "plain", typed) == ["11111"], typed)
    for data in (rex, ghost):
        for shell, mode, arrows in (("bash3", "plain", "2"),
                                    ("bash5", "plain", "2"),
                                    ("bash5", "integration", "1")):
            samples = [v[1] for v in data.values()
                       if v[0]["shell"] == shell and v[0]["mode"] == mode
                       and v[0]["typed"] == "73" and v[1]["cols"] == "75"]
            require(len(samples) == 3, (shell, mode))
            for row in samples:
                require((row["paths"], row["arrows"]) == ("1", arrows), row["run"])
                if data is rex:
                    require(int(row["xs"]) == int(arrows) * 73, row["run"])
    for run in ("baseline-5", "baseline-13"):
        require(counts(rex[run]) == "10000000000", run)
    require(counts(ghost["base-9"]) == "10000000000", "Bash opt-in")
    for name, paths, arrows in (
        ("nu-fill-1", "11223", "11111"), ("nu-fill-2", "11223", "11111"),
        ("nu-short", "11111", "11111"), ("nu-edge", "12233", "11111"),
        ("bash-plain", "11111", "12121"), ("bash-hook", "11111", "11111"),
    ):
        run = mac[name]
        require([r["cols"] for r in run] == ["137", "106", "137", "106", "137"], name)
        require(all(r["rows"] == "34" for r in run), name)
        require(counts(run) == paths and counts(run, "arrows") == arrows, name)
        for r in run:
            require(int(r["xs"]) == int(r["typed"]) * int(r["arrows"]), name)
    print("OK: 94 Rex runs, 87 Ghostty runs and 6 Rex sidebar runs.")


if __name__ == "__main__":
    main()
