# Step 6.1 - R4 on the 50-PR sample

**Input:** `../../5_Manual_check/50_PRs/labels_50PRs_120pairs.xlsx` (120 R3 pairs + my manual labels).

**What it does:**
1. Downloads the net diff (GitHub API) of P and Q for the shared files -> `output/github_patches.json`.
2. R4 keeps a pair only if Q removes at least one line that P added
   (lines < 12 chars, no letters/digits, and version/changelog/lock files are ignored).
3. Compares R3 only vs R4 against my labels (precision, recall, F1, 95% CI).

**Run:** double-click `RUN_R4.bat` (needs GITHUB_TOKEN in the evolution-assurance `.env`).

**Output:** `output/R4_result_50PRs.xlsx` - tabs Summary, All pairs, Fixes lost by R4.

| method | pairs kept | real fixes kept | precision | recall | F1 |
|---|---|---|---|---|---|
| R3 only | 120 | 6 / 6 | 5.0% | 100% | 9.5% |
| R4 | 30 | 6 / 6 | 20.0% | 100% | 33.3% |
| R3 only (fix+refactor) | 120 | 8 / 8 | 6.7% | 100% | 12.5% |
| R4 (fix+refactor) | 30 | 8 / 8 | 26.7% | 100% | 42.1% |
