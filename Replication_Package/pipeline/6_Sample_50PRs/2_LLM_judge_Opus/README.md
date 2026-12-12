# Step 6.2 - LLM judge on the 50-PR sample

**Input:** my labels (`5_Manual_check/50_PRs`) + the code and R4 decision from step `1_R4`.

**What it does:** for each of the 120 pairs it sends P and Q (titles, descriptions, commits, code of the shared files)
to Claude with the paper's judge prompt. Claude answers: Direct fix / Related touch / Unrelated / Indeterminate.
"Direct fix" = the judge keeps the pair.

**Run:**
1. `RUN_judge.bat` - PAID (Anthropic API key in evolution-assurance `.env`). If it stops, run it again: it continues.
2. `RUN_results_only.bat` - FREE, rebuilds the table from the saved answers.

**Output:** `output/LLM_judge_result_50PRs.xlsx` - Summary (4 methods), All pairs, Disagreements (judge vs me).

| method | meaning |
|---|---|
| R3 only | every linker pair |
| R3 + R4 | pairs where Q removes lines that P added |
| R3 + LLM judge | pairs the judge calls "Direct fix" |
| R3 + R4 + LLM judge | both |
