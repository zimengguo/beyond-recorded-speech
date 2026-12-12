# Beyond Recorded Speech: code

Code for *Beyond Recorded Speech: Multimodal Participation in Mathematics Classroom Interactions*
(Zimeng Guo, Wenyu Zhang, Liyun Luo; EDUC 435).

## What is here

| File | What it does | Where it appears in the paper |
|---|---|---|
| `code/01_select_clips.py` | Screens all transcript segments, applies the eligibility rules, draws the 20 additional clips with fixed seeds, and proposes each clip's focal student (longest stretch with no recorded turn). | Section 3.1; counts 2,088 → 907 → 110 → 20; median focal stretch 91 s |
| `code/02_actions_by_clip.py` | Combines the second-pass human annotations into one row per clip, marking each action that is mentioned at least once. | Table 3; Finding 1 (Section 4.1) |
| `code/03_align_excerpts.py` | Converts transcript timecodes to time within each clip, so transcript lines can be lined up with the annotations. | Table 4; Section 4.4 |

## Data (not included)

The scripts need files we cannot redistribute:

- `all_observations_combined.csv` and `observation_metadata.csv`: the MathOutLoud transcripts and lesson metadata, available under the dataset's data-use terms.
- `EDUC435_A5_Annotations.xlsx`: our human annotation workbook. It describes students in the restricted videos, so it is kept with the restricted data.

No video, audio, or identifiable images are included.

## How to run

```bash
pip install -r code/requirements.txt
python code/01_select_clips.py     --data PATH/TO/DATA --out outputs
python code/02_actions_by_clip.py  --annotations PATH/TO/EDUC435_A5_Annotations.xlsx --out outputs
python code/03_align_excerpts.py   --data PATH/TO/DATA --clips 1013b 0722d 0490c --out outputs
```

Expected console output of step 1 includes:

```
transcript segments: 2088
met all four screening criteria: 907
eligible (3+ students, 3-5 min): 110
drawn: 20 clips; median focal stretch 91 s
```

Step 2 prints the totals in the bottom row of Table 3 (looking 16, writing/revising 11, handling 11, posture 8, ...).

## Notes

- The 7 pilot clips came from an exploratory review of 12 clips and were chosen by hand, so they are not drawn by the code. The 20 drawn clips and seven pilot clips contained one duplicate. Two additional pilot clips were not included in the final annotation sample, leaving 24 distinct clips; 21 were analyzed in detail (Section 3.1).
- All video coding was done by the researchers. The code only screens transcripts, aggregates our annotation codes, and converts timestamps. ChatGPT and Claude assisted with writing and cleaning the code, as stated in the paper.
- A blank in `actions_by_clip.csv` means an action was not mentioned in the annotations, not that it did not occur.
