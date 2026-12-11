"""Step 3 - Line up transcript lines with clip time for the excerpt table (Table 4).

Usage:
    python 03_align_excerpts.py --data DATA_DIR --clips 1013b 0722d 0490c --out OUT_DIR

Each clip starts at the first transcript line of its segment, so
    time in clip = line start - first line start of the segment.
We checked this against Garrett's annotation (clip 0490c): his action began 0:58 into
the clip, which is 0:58 after the segment's first transcript line.

Output: one CSV per clip (excerpt_<clip>.csv) listing every transcript line with its
time in the clip, ready to be lined up with the annotations by hand.
"""
import argparse, re
from pathlib import Path
import numpy as np
import pandas as pd

FPS = 30


def to_seconds(cue):
    m = re.fullmatch(r"\s*(\d{1,2}):(\d{2}):(\d{2}):(\d{2})\s*", str(cue))
    if not m:
        return np.nan
    h, mi, s, ff = map(int, m.groups())
    return h * 3600 + mi * 60 + s + ff / FPS


def mmss(x):
    return f"{int(x // 60)}:{int(x % 60):02d}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True, type=Path)
    ap.add_argument("--clips", nargs="+", default=["1013b", "0722d", "0490c"])
    ap.add_argument("--out", default=Path("outputs"), type=Path)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)

    T = pd.read_csv(a.data / "all_observations_combined.csv", low_memory=False)
    T["clip"] = T.source_file.str.extract(r"-(\d+)_segment_([a-z])").agg("".join, axis=1)
    for clip in a.clips:
        g = T[T["clip"] == clip].copy()
        if g.empty:
            print(f"{clip}: not found"); continue
        g["start"] = g.in_cue.map(to_seconds)
        g["end"] = g.out_cue.map(to_seconds)
        g = g.sort_values(["start", "line_order"])
        t0 = g.start.min()
        g["clip_start"] = (g.start - t0).map(mmss)
        g["clip_end"] = (g.end - t0).map(mmss)
        cols = ["clip_start", "clip_end", "speaker", "dialogue"]
        g[cols].to_csv(a.out / f"excerpt_{clip}.csv", index=False)
        print(f"== {clip} ({len(g)} lines)")
        for _, r in g.iterrows():
            print(f"  {r.clip_start}-{r.clip_end}  {r.speaker}: {str(r.dialogue)[:90]}")


if __name__ == "__main__":
    main()
