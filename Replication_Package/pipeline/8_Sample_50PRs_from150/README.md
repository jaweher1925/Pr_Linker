# Step 8 - 50 AI PRs taken from the 150 already labelled (T001-T050)

The first 50 AI PRs of the 150-PR sample (T001-T050, 150 pairs). They are already labelled by hand
(copied from 5_Manual_check/150_PRs). Rule of that sample: AI PRs with >= 3 R3 follow-ups, seed 2028, 3 closest follow-ups.

| Order | File | What it does |
|---|---|---|
| 1 | 0_Sample/labels_T001-T050_from150.xlsx | my labels (ground truth): 4 FIX, 1 REFACTOR |
| 2 | 1_R4/RUN_R4.bat | free - R3 vs R4 (done: R3 2.7%, R4 10.8%, recall 100%) |
| 3 | 2_LLM_judge_Opus/RUN_results_only.bat (Opus, already run) and 2_LLM_judge_Sonnet/RUN_judge_Sonnet.bat | paid - R3 / R3+R4 / R3+judge / R3+R4+judge |
