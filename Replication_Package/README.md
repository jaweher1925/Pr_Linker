# Replication Package

**Thesis:** What Happens After AI-Generated Code Is Submitted? An Empirical Study of Follow-Up Changes
**Author:** Jaweher Hichri, M.S. in Artificial Intelligence, Grand Valley State University (2026)
**Advisors:** Dr. Samah Mansour (chair), Dr. Mohamed Almukhtar

This package contains the data, labels, LLM-judge outputs and scripts used in the thesis.
Every internal pair identifier (N..., T..., K...) used in the thesis and in Appendix A is
mapped to its real GitHub pull-request URLs in `data/PR_ID_mapping_all_pairs.csv`.

## How to run
Everything is in this one folder. Double-click **`RUN_ALL.bat`** (Windows). It shows a menu of the 13 steps in thesis order.
1. Install Python 3.13 and `uv`, and clone the research group's repository
   (https://github.com/malmukhtar/evolution-assurance, commit 8ed5ab3f7ad7555b93359136a3619489faa88052).
2. Open `RUN_ALL.bat` in a text editor and set `EA_REPO` to that repository's folder.
3. For the paid steps (7 and 12) set `ANTHROPIC_API_KEY`; for GitHub downloads set `GITHUB_TOKEN`. No keys are included.
4. Choose **A** to run all free steps, or a single step number. All outputs used in the thesis are already saved, so the paid steps are not needed to check the results.

## Contents

| Folder / file | What it contains | Thesis section |
|---|---|---|
| `RUN_ALL.bat` | Menu that runs every step of the pipeline in order | All |
| `pipeline/` | All code, run files (`RUN*.bat`) and saved outputs, step by step (folders 1-11) | Chapters 3-4 |
| `data/PR_ID_mapping_all_pairs.csv` | All 2,905 pairs (570 labeled + 2,335 from the 1,000 new PRs): pair ID, agent PR URL, follow-up PR URL, days between merges, Rule 4 result, Sonnet label, manual label, and whether the pair is one of the 81 fixes | 3.7-3.11, 4.2 |
| `data/1_labeled_570_pairs/` | The 570 manually labeled pairs (200 PRs) with R3, Rule 4, Opus 4.8 and Sonnet 5.5 results; manual label files; raw Rule 4 outputs; raw judge answers (JSONL) | 3.8-3.11, 4.2.1-4.2.3 |
| `data/2_new_1000_PRs/` | The 1,000 drawn agent PRs and their 2,335 pairs; Rule 4 results (611 kept); Sonnet 5.5 judgments (JSONL); the 82 Direct-fix pairs reviewed by hand (61 FIX, 21 OTHER) | 4.2.4 |
| `data/3_taxonomy_81_fixes/` | Taxonomy of the 81 corrections and `fixes_81_with_PR_URLs.csv`, linking every fix and Appendix A obligation to its GitHub PRs | 4.3-4.5, Appendix A |
| `prompt/judge_system_prompt.txt` | Full system prompt of the LLM judge (rubric, learned insights, nine worked examples) | 3.11, Appendix B |

## Pipeline steps (folder `pipeline/`)
| Step | Folder | Script(s) |
|---|---|---|
| Dataset | `1_Dataset_AIDev_v5` | step1_download_v5.py, step2_task_type_v5.py, step3_build_lake_v5.py |
| Reproduce original linker | `2_Linker_v3_reproduce_paper` | step1-step4 |
| Linker R1-R3 | `3_Linker_v5_R1_R3` | linker_v5.py, step4_run_linker_v5.py, step4b_netdiff_v5.py |
| Sampling | `5_Manual_check`, `9_New_1000PRs_R1_R4/1_Random_1000_PRs` | step12_how_the_sample_was_drawn.py, draw_sample.py |
| Rule 4 | `6_Sample_50PRs/1_R4`, `7_Sample_150PRs/1_R4`, `8_Sample_50PRs_from150/1_R4`, `9_New_1000PRs_R1_R4/2_R4` | run_r4.py |
| LLM judge | `6_..`, `8_..` (Opus), `10_Judge_Opus_vs_Sonnet`, `9_.../3_LLM_judge_Sonnet` | run_judge.py, run_judge_1000.py |
| Results | `11_Results_Archive`, `combine_270.py` | build_archive.py |

## Labels
- Manual labels in the 570 pairs: FIX, FEATURE, REFACTOR, OTHER. Only code changes that correct the agent PR count as FIX.
- Judge labels: Direct fix, Related touch, Unrelated/mislabeled; `REFUSED` means the model declined (counted as not kept).
- In the 82-pair file, `first_pass_label` is a first-pass label; the final label is `final_label (Jaweher)`.

## Dataset
AIDev, version 5 (Li, Zhang, & Hassan, 2026): https://huggingface.co/datasets/hao-li/AIDev/tree/v5
