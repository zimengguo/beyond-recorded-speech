"""Step 2 - Build Table 3 (visible actions mentioned in each clip) from the human annotations.

Usage:
    python 02_actions_by_clip.py --annotations EDUC435_A5_Annotations.xlsx --out OUT_DIR

The workbook (not included; it describes students in the restricted videos) must have
a 'Round 2 details' sheet with one row per second-pass annotation record, the columns
'Segment' and 'Focal student', and one 0/1 column per action code.
A clip gets a mark for an action if ANY of its records mentions it.
A blank means "not mentioned", not "did not happen".

Output: actions_by_clip.csv (Table 3) and the per-action totals printed to the console
(Finding 1: looking 16, writing 11, handling 11, posture 8, ... of 21 clips).
"""
import argparse
from pathlib import Path
import pandas as pd

CODES = {  # workbook column -> label used in the paper
    "ORIENT": "Looking", "WRITE": "Writing / revising", "HANDLE": "Handling materials",
    "BODY": "Posture / moving", "SELF": "Object play / self-touch",
    "LISTEN": "Described as listening", "RESP": "Bodily response / contact",
    "FACE": "Facial expression", "REF": "Pointing", "SHOW": "Showing work", "TURN": "Hand raise",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--annotations", required=True, type=Path)
    ap.add_argument("--out", default=Path("outputs"), type=Path)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)

    r2 = pd.read_excel(a.annotations, sheet_name="Round 2 details", dtype={"Segment": str})
    codes = list(CODES)
    g = (r2.groupby(["Segment", "Focal student"], sort=False)[codes]
           .max().fillna(0).astype(int).reset_index())
    g["n_actions"] = g[codes].sum(axis=1)
    g = g.sort_values(["n_actions", "Segment"], ascending=[False, True])
    g = g.rename(columns=CODES)
    g.to_csv(a.out / "actions_by_clip.csv", index=False)

    print(f"clips analyzed in detail: {len(g)}")
    print("clips mentioning each action:")
    for label in CODES.values():
        print(f"  {label:28s} {int(g[label].sum())}")


if __name__ == "__main__":
    main()
