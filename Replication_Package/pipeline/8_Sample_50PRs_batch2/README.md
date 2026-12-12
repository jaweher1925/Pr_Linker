# Step 8 - Batch 2: 50 more AI PRs (N051-N100)

Same rule as the first 50 (N001-N050), which stay unchanged: AI PRs with >= 1 R3 follow-up in 30 days,
random per agent (seed 2029), 3 closest follow-ups each, AI PRs of the 50-PR and 150-PR samples excluded.
Drawn BEFORE R4 and the judge.

| Order | Folder / file | What to do |
|---|---|---|
| 1 | 0_Sample/labels_batch2_50PRs.xlsx | Label every pair by hand (same rule, sheet "How to check"). 50 AI PRs, 108 pairs. |
| 2 | 1_R4/RUN_R4.bat | Free. Downloads the code, computes R4, compares with my labels. |
| 3 | 2_LLM_judge/RUN_judge.bat | Paid (Anthropic API). Runs the paper's judge, table R3 / R3+R4 / R3+judge / R3+R4+judge. |

The scripts refuse to run until every pair has a final category, so R4 and the judge cannot influence the labels.
0_Sample/draw_sample.py = how the sample was drawn (already run - do not run again).
