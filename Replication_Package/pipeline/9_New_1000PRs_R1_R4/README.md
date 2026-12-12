# Step 9 - 1,000 NEW random agent PRs through R1-R4 (no LLM judge, no labels)

| Folder | What it does | Run |
|---|---|---|
| 1_Random_1000_PRs | draws 1,000 new random agent PRs (never used before; 50-PR, 150-PR, batch-2 excluded), random per agent, seed 2030, and their R1-R3 pairs (3 closest follow-ups, linker_v5, net diff, 30 days) -> sample_1000_PRs.xlsx | RUN_draw.bat |
| 2_R4 | downloads the patches from GitHub and applies R4 (Q deletes/rewrites a line P added) -> output/R1_R4_1000_new_PRs.xlsx | RUN_R4.bat |

| Result | Value |
|---|---:|
| Agent PRs | 1,000 |
| Pairs after R1-R3 | 2,335 |
| Pairs kept by R4 | 611 (26.2%) |
| Agent PRs with >= 1 R4 pair | 441 (44.1%) |
| R4 pairs with follow-up typed fix | 160 |

R4 pairs are candidates only (not labeled). The empty folder "output" can be deleted.
