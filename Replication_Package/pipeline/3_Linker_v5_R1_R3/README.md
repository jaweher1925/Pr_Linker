# Step 3 - Linker v5 (rules R1-R3)

For every merged AI PR P, keep a later PR Q when:
- **R1** same repository
- **R2** Q merged within 30 days after P (60 days also computed)
- **R3** P and Q share a file in their **net diff** (boilerplate files ignored), like the paper

| Script | Does |
|---|---|
| linker_v5.py | the linker (adapted from the paper's linker.py) |
| step4_run_linker_v5.py | runs the linker on all files changed by the commits |
| step4b_netdiff_v5.py | gets each PR's net diff from GitHub and runs the linker again (final R3 pairs) |
| step5_results_v5.ipynb | follow-up rate per agent, charts |

Output: output/results/net_all_changes_30_60/candidate_pairs.parquet = the R3 pairs used in steps 4-6.
Run: RUN.bat (already done).
