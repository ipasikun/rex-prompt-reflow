"""Verify the Mac comparison using the recorded CSVs only."""
from pathlib import Path
from collections import defaultdict
import csv
if not __debug__:
    raise SystemExit("This check requires assertions. Run without -O or PYTHONOPTIMIZE.")
p=Path(__file__).resolve().parents[1] / 'data'
def read(name):
    with (p/name).open() as f:
        return list(csv.DictReader(f))
g=defaultdict(list)
for r in read("Ghostty-vs-Rex.csv"):
    g[r["program"],r["test"]].append(r)
assert len(g)==10 and all(len(rs)==22 for rs in g.values())
def trajectory(app,label,key="row_after"):
    return [int(row[key]) for row in g[app,label]]
for case in ("fish+Tide","fish minimal","zsh + A/B"):
    assert trajectory("Ghostty",case)==[2]*22
    assert trajectory("Rex",case)==trajectory("Ghostty","fish+Tide redraw=0")
    counts=trajectory("Rex",case,"Rex_tildes")
    assert (counts[10],counts[21])==(9,13)
assert trajectory("Rex","fish+Tide redraw=1")==trajectory("Ghostty","fish+Tide redraw=1")==[2]*22
for i,deltas in enumerate([[0,0,1,1,2,2,3],[0]*7,[0]*7,[0,1,1,2,2,3,3],[0]*7,[0]*7]):
    rs=[r for r in read("Rex.csv") if r["id"]=="R"+str(i)]
    assert [int(r["extra_since_baseline"]) for r in rs]==deltas
print("OK: 210 size transitions and 6 layout runs.")
