# Sprint 4 - Linker: finding the follow-up PRs that fix AI-written code

**Question:** after an AI agent's PR (P) is merged, which later PR (Q) fixes the code P wrote?

```
AIDev v5 (merged AI PRs)
   -> Step 1  dataset            (download, task type, database)
   -> Step 2  linker v3          (the paper's original linker, reproduced on AIDev v3)
   -> Step 3  linker v5  R1-R3   (same repo + within 30 days + shared file in the net diff)  = candidate pairs (P, Q)
   -> Step 4  Rule 4 (R4)        (Q must delete/rewrite lines P added - idea from SZZ)
   -> Step 5  manual check       (ground truth: I label every pair by hand)
   -> Step 6  LLM judge          (the paper's judge) - compare R3 / R4 / judge / R4+judge with my labels
```

| Step | Folder | Run | Output |
|---|---|---|---|
| 1 | 1_Dataset_AIDev_v5 | RUN.bat | AIDev v5 tables + database (in evolution-assurance/data) |
| 2 | 2_Linker_v3_reproduce_paper | RUN_ALL_v3.bat | results/ (reproduces the paper's candidate pairs) |
| 3 | 3_Linker_v5_R1_R3 | RUN.bat, then step5_results_v5.ipynb | output/results (R3 pairs), tables, charts |
| 4 | 4_Rule4_R4 | RUN.bat | output/results (R4 pairs), charts |
| 5 | 5_Manual_check | RUN_R3_vs_R4_50PRs.bat / _150PRs.bat | precision / recall of R3 and R4 vs my labels |
| 6 | 6_LLM_judge | RUN_judge_*.bat, then RUN_results_*.bat | output/<sample>/LLM_judge_results_*.xlsx |

All code uses Mohamed's repo `evolution-assurance` (path in each step's paths.py; it holds the data, the API keys
in .env, and the paper's linker/judge code). Steps 1-4 are already run; their outputs are included.

## Results (ground truth = my manual labels)
| Sample | AI PRs | Pairs | FIX | REFACTOR | AI PRs with a fix | R3 precision | R4 precision | R4 recall |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| First 50 PRs (base batch) | 50 | 120 | 6 | 2 | 6 (12%) | 5.0% | 20.0% | 100% |
| 150 PRs (>= 3 follow-ups) | 150 | 450 | 15 | 1 | 15 (10%) | 3.3% | 13.6% | 93.3% (misses T086.3) |

Paper (Takerngsaksiri et al.): 4.5% of AI PRs get a verified fix; 13.3% of judged candidates are "Direct fix".
LLM judge columns: run Step 6 (after Mohamed's OK).
