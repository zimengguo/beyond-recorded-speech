"""Step 1 - Screen transcript segments and draw the 20 additional clips (paper Section 3.1).

Usage:
    python 01_select_clips.py --data DATA_DIR --out OUT_DIR

DATA_DIR must contain the restricted MathOutLoud files (not included):
    all_observations_combined.csv   (transcript lines, one row per utterance)
    observation_metadata.csv        (lesson metadata incl. student pseudonyms)

Outputs (in OUT_DIR):
    segment_screening.csv   one row per transcript segment with the screening features
    selected_20_clips.csv   the 20 randomly drawn clips with their proposed focal student
Printed numbers reproduce the counts reported in the paper
(2,088 segments -> 907 screened -> 110 eligible -> 20 drawn).
"""
import argparse, ast, re
from pathlib import Path
import numpy as np
import pandas as pd

SEED = 435
FPS = 30
MATH_WORDS = re.compile(
    r"\b(?:equation|fraction|graph|pattern|multiply|divide|number|answer|solve|diagram|"
    r"worksheet|shape|angle|ratio|ecuación|fracción|gráfica|patrón|número|respuesta|"
    r"problema|igual|dividir|multiplicar)\b", re.I)


def norm_obs(x):
    return str(x).strip().replace("OBS-", "OBS_")


def parse_list(v):
    try:
        a = ast.literal_eval(str(v))
        return [str(x).strip() for x in a] if isinstance(a, (list, tuple)) else []
    except Exception:
        return []


def to_seconds(cue):
    """Convert an HH:MM:SS:FF timecode (30 fps) to seconds."""
    m = re.fullmatch(r"\s*(\d{1,2}):(\d{2}):(\d{2}):(\d{2})\s*", str(cue))
    if not m:
        return np.nan
    h, mi, s, ff = map(int, m.groups())
    return h * 3600 + mi * 60 + s + ff / FPS


def short_id(source_file):
    """OBS_26-1013_segment_b.csv -> 1013b (the clip IDs used in the paper)."""
    m = re.search(r"-(\d+)_segment_([a-z])", source_file)
    return m.group(1) + m.group(2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True, type=Path)
    ap.add_argument("--out", default=Path("outputs"), type=Path)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)

    T = pd.read_csv(a.data / "all_observations_combined.csv", low_memory=False)
    M = pd.read_csv(a.data / "observation_metadata.csv", low_memory=False)
    T["observation_id"] = T.observation.map(norm_obs)
    M["observation_id"] = M.obs_index.map(norm_obs)
    M["student_list"] = M.student_pseudonyms.map(parse_list)
    roster = M.drop_duplicates("observation_id").set_index("observation_id")["student_list"]
    T["in_s"] = T.in_cue.map(to_seconds)
    T["out_s"] = T.out_cue.map(to_seconds)

    # ---- 1. Screen every segment (four criteria, Section 3.1)
    rows = []
    for f, g in T.groupby("source_file", sort=True):
        obs = g.observation_id.iloc[0]
        students = roster.get(obs, [])
        sg = g[g.speaker.isin(students)].sort_values(["in_s", "line_order"])
        sp = sg.speaker.astype(str).tolist()
        counts = sg.speaker.value_counts().to_dict()
        rows.append(dict(
            source_file=f, observation=obs, listed=len(students),
            zero_turn_students=sum(1 for s in students if counts.get(s, 0) == 0),
            student_speakers=len(set(sp)), student_lines=len(sp),
            speaker_switches=sum(x != y for x, y in zip(sp, sp[1:])),
            math_lines=int(g.dialogue.fillna("").str.contains(MATH_WORDS).sum()),
            seconds=float(g.out_s.max() - g.in_s.min())))
    S = pd.DataFrame(rows)
    S["screened"] = (S.student_speakers.ge(2) & S.student_lines.ge(6)
                     & S.speaker_switches.ge(3) & S.math_lines.ge(2))
    S.to_csv(a.out / "segment_screening.csv", index=False)
    print(f"transcript segments: {len(S)}")
    print(f"met all four screening criteria: {int(S.screened.sum())}")

    # ---- 2. Eligibility: 3+ listed students, 180-300 s
    pool = S[S.screened & S.listed.ge(3) & S.seconds.between(180, 300)].copy()
    print(f"eligible (3+ students, 3-5 min): {len(pool)}")

    by_seg = {f: g.sort_values(["in_s", "line_order"]) for f, g in T.groupby("source_file", sort=False)}

    def max_gaps(f):
        """Most 5-120 s gaps between a student's own turns while a peer is speaking."""
        g = by_seg[f]
        students = roster.get(g.observation_id.iloc[0], [])
        sr = g[g.speaker.isin(students)]
        best = 0
        for s in students:
            own = sr[sr.speaker.eq(s)]
            peers = sr[sr.speaker.ne(s)]
            c = 0
            for i in range(len(own) - 1):
                x, y = float(own.iloc[i].out_s), float(own.iloc[i + 1].in_s)
                if 5 <= y - x <= 120 and (peers.in_s.lt(y) & peers.out_s.gt(x)).any():
                    c += 1
            best = max(best, c)
        return best

    pool["max_gaps"] = [max_gaps(f) for f in pool.source_file]
    zero_pool = pool[pool.zero_turn_students.ge(1)]
    gap_pool = pool[pool.zero_turn_students.eq(0) & pool.max_gaps.ge(2)]

    # ---- 3. Draw 6 + 14 clips with fixed seeds, one clip per lesson
    used = set()

    def draw(df, n, seed):
        sh = df.sample(frac=1, random_state=seed).drop_duplicates("observation")
        sh = sh[~sh.observation.isin(used)]
        sel = sh.sample(n=n, random_state=seed + 100)
        used.update(sel.observation)
        return sel

    new = pd.concat([draw(gap_pool, 14, SEED + 1).assign(group="repeated_gaps"),
                     draw(zero_pool, 6, SEED).assign(group="zero_turn_student")])
    new["clip"] = new.source_file.map(short_id)

    # ---- 4. Propose a focal student: longest stretch with no recorded turn
    out = []
    for _, r in new.iterrows():
        g = by_seg[r.source_file]
        start, end = float(g.in_s.min()), float(g.out_s.max())
        cands = []
        for s in roster.get(r.observation, []):
            own = g[g.speaker.eq(s)]
            if own.empty:
                continue
            bounds = ([(start, float(own.iloc[0].in_s))]
                      + [(float(own.iloc[k].out_s), float(own.iloc[k + 1].in_s)) for k in range(len(own) - 1)]
                      + [(float(own.iloc[-1].out_s), end)])
            cands += [(b - x, s, x, b) for x, b in bounds if b > x]
        d, s, x, b = sorted(cands, key=lambda c: (-c[0], c[1], c[2]))[0]
        out.append(dict(clip=r["clip"], group=r["group"], focal_student=s, stretch_s=round(d, 1),
                        stretch_start_in_clip=round(x - start, 1), stretch_end_in_clip=round(b - start, 1),
                        clip_seconds=round(r.seconds, 1), listed_students=r.listed))
    O = pd.DataFrame(out)
    O.to_csv(a.out / "selected_20_clips.csv", index=False)
    print(f"drawn: {len(O)} clips; median focal stretch {O.stretch_s.median():.0f} s")
    print(O.to_string(index=False))


if __name__ == "__main__":
    main()
