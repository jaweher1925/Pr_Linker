# Step 5 - Manual check (ground truth)

Every pair is labelled **by hand** (P and Q on GitHub: descriptions, commits, code). Rule:
> **FIX** = Q corrects an error, a wrong assumption or unintended behaviour **introduced by P**.
> **REFACTOR** = Q restructures or finishes migrating P's code and does not say it was wrong.
> Otherwise FEATURE or OTHER (old bug, other PR's bug, clean-up, docs, duplicate/parallel attempt...).
R4 was hidden while labelling (R4_flags_hidden.csv).

| Folder | Sample | Pairs | Result |
|---|---|---:|---|
| 50_PRs | first 50 AI PRs of a random sample (picked before R4) | 120 | 6 FIX, 2 REFACTOR - 6/50 PRs (12%) |
| 150_PRs | 150 random AI PRs with >= 3 follow-ups, 3 closest each | 450 | 15 FIX, 1 REFACTOR - 15/150 PRs (10%) |

Files: labels_*.xlsx (my labels: what was wrong / how it was fixed / notes), R4_flags_hidden.csv,
step12_how_the_sample_was_drawn.py (documentation only), step14_compare_R3_R4.py.

| Sample | Method | Pairs kept | Fixes kept | Precision | Recall |
|---|---|---:|---:|---:|---:|
| 50 PRs | R3 | 120 | 6 | 5.0% | 100% |
| 50 PRs | R4 | 30 | 6 | 20.0% | 100% |
| 150 PRs | R3 | 450 | 15 | 3.3% | 100% |
| 150 PRs | R4 | 103 | 14 | 13.6% | 93.3% (misses T086.3) |

Run: RUN_R3_vs_R4_50PRs.bat / RUN_R3_vs_R4_150PRs.bat (free). Close Excel first.
