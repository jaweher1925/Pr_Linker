# Step 1 - Dataset: AIDev v5

| Script | Does |
|---|---|
| step1_download_v5.py | downloads the AIDev v5 tables (HuggingFace hao-li/AIDev-7.6M) -> evolution-assurance/data/raw_v5 |
| step2_task_type_v5.py | task type of every PR: title prefix (fix:, feat:...) + logistic-regression classifier (84.4% accuracy) |
| step3_build_lake_v5.py | builds the DuckDB database used by the linker |
| step0_data_analysis_v3_v5.py | numbers of the dataset (AIDev v3 vs v5): PRs, repos, agents |

Run: RUN.bat (already done - takes 3-4 h the first time; files are cached).
