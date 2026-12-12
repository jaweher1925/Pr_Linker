# DOCUMENTATION ONLY - do not re-run (the samples are already drawn and labelled).
# 150 PRs: AI PRs with >= 3 R3 follow-ups (30 days), random by agent quota, seed 2028, 3 closest follow-ups each.
# 50 PRs: first 50 of an earlier random sample (seed 2026, same rule, AI PRs with >= 1 follow-up).
"""
step12_sample_r3_120.py - SAMPLE 2 (120 more AI PRs, seed 2027, ids M001-M120, no overlap with sample 1). NEW ground-truth sample, BEFORE R4 (Mohamed's diagram, 9 Nov 2026).

AIDev v5 -> linker up to R3 (net diff, all_changes, 30 days) -> 120 NEW AI PRs picked at random,
spread over the agents (same quota rule as before, at least 2 per agent) -> the 3 closest follow-ups
per AI PR. R4 is NOT shown in the sheet (so it cannot influence the manual labels); it is saved
separately in 2_LLM_judge_Opus/R3_sample_120_R4_flags.csv.

Run once:  python step12_sample_r3_120.py      (never overwrites a sheet you started filling)
Output:    1_manual_check/R3_sample_150_PRs.xlsx
"""
import os
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from paths import MANUAL, ROOT, RAW_V5, RESULTS, RESULTS_R4, JUDGE

N_PRS, PER_PR, SEED = 150, 3, 2028
PREFIX = "T"   # sample 3: 150 AI PRs with >= 3 R3 follow-ups (samples 1 N / 2 M excluded)
out = os.path.join(MANUAL, "R3_sample_150_PRs.xlsx")
if os.path.exists(out):
    raise SystemExit(f"{out} already exists - not overwritten (delete it only if you have not started labelling).")

pairs = pd.read_parquet(os.path.join(RESULTS, "net_all_changes_30_60", "candidate_pairs.parquet"))
pairs = pairs[pairs.within_30d]
pr = pd.read_parquet(os.path.join(RAW_V5, "pull_request.parquet"), columns=["id", "title", "html_url"]).drop_duplicates("id").set_index("id")

ai = pairs.groupby(["original_pr_id", "original_agent"]).size().reset_index()[["original_pr_id", "original_agent"]]
used = set()
for S in ("Linker_v5_288pairs", "Linker_v5_sample2_120PRs"):
    used |= set(pd.read_csv(os.path.join(os.path.dirname(ROOT), S, "2_LLM_judge_Opus", "R3_sample_120_R4_flags.csv")).original_pr_id)
nfu = pairs.groupby("original_pr_id").size()
ai = ai[ai.original_pr_id.map(nfu) >= PER_PR]
print(f"AI PRs with >= {PER_PR} R3 follow-ups: {len(ai):,}")
ai = ai[~ai.original_pr_id.isin(used)]
print(f"excluded {len(used)} AI PRs already in samples 1-2")
print(f"AI PRs with >= 1 R3 follow-up (30 days): {len(ai):,}")
share = ai.original_agent.value_counts(normalize=True)
quota = (share * N_PRS).round().clip(lower=2).astype(int)
while quota.sum() > N_PRS: quota[quota.idxmax()] -= 1
while quota.sum() < N_PRS: quota[quota.idxmax()] += 1
print("quota per agent:", quota.to_dict())
picked = pd.concat([g.sample(min(quota.get(a, 0), len(g)), random_state=SEED) for a, g in ai.groupby("original_agent")])
picked = picked.sample(frac=1, random_state=SEED)                    # mix the agents

r4 = pd.read_parquet(os.path.join(RESULTS_R4, "r4_all_changes_30_60", "candidate_pairs.parquet"),
                     columns=["original_pr_id", "followup_pr_id", "r4_strict", "r4_lines"])
r4 = r4.set_index(["original_pr_id", "followup_pr_id"])

rows, flags = [], []
for k, (pid, agent) in enumerate(picked.itertuples(index=False), 1):
    fu = pairs[pairs.original_pr_id == pid].sort_values("days_after_merge").head(PER_PR)
    for j, f in enumerate(fu.itertuples(), 1):
        tid = f"{PREFIX}{k:03d}.{j}"
        rows.append({"test_id": tid, "ai_agent": agent,
                     "ai_pr_url": pr.html_url.get(pid), "ai_pr_title": pr.title.get(pid),
                     "followup_url": pr.html_url.get(f.followup_pr_id), "followup_title": pr.title.get(f.followup_pr_id),
                     "followup_agent": f.followup_agent, "followup_type": f.followup_task_type,
                     "days_after": round(f.days_after_merge, 1), "shared_files": "; ".join(f.shared_files),
                     "1_direct_fix? (yes/no)": "", "2_refactor_of_P? (yes/no)": "",
                     "3_what_was_wrong (Q2)": "", "4_how_it_was_fixed (Q3)": "", "notes": "", "final category": ""})
        key = (pid, f.followup_pr_id)
        flags.append({"test_id": tid, "original_pr_id": pid, "followup_pr_id": f.followup_pr_id,
                      "r4_strict": bool(r4.r4_strict.get(key, False)), "r4_lines": int(r4.r4_lines.get(key, 0))})
df = pd.DataFrame(rows); fl = pd.DataFrame(flags)
fl.to_csv(os.path.join(JUDGE, "R3_sample_120_R4_flags.csv"), index=False)

with pd.ExcelWriter(out) as xw:
    df.to_excel(xw, sheet_name="R3 sample 120 PRs", index=False)
    pd.DataFrame({"HOW TO CHECK (same rule as before)": [
        "1. Open ai_pr_url (P) and followup_url (Q) on GitHub: read both descriptions and the code changes (Files changed).",
        "2. Ask: does Q correct an error, a wrong assumption or unintended behaviour INTRODUCED BY P?",
        "   The PR label (fix/feat) is NOT the deciding factor.",
        "   NO if the problem existed before P, if Q adds a new feature, if Q is a project-wide clean-up, a re-submission or a stacked branch.",
        "3. Fill: 1_direct_fix? yes/no | 2_refactor_of_P? yes/no | notes (one sentence why) | final category FIX / REFACTOR / FEATURE / OTHER",
        "4. If YES: also fill 3_what_was_wrong (Q2) and 4_how_it_was_fixed (Q3).",
        "R4 is hidden on purpose. Save and close Excel before running the .bat files."]}).to_excel(xw, sheet_name="How to check", index=False)
wb = load_workbook(out); ws = wb["R3 sample 120 PRs"]
for c in ws[1]: c.fill = PatternFill("solid", fgColor="0032A0"); c.font = Font(bold=True, color="FFFFFF"); c.alignment = Alignment(wrap_text=True, vertical="center")
Y = PatternFill("solid", fgColor="FFF2CC")
for r in ws.iter_rows(min_row=2):
    for c in r[10:16]: c.fill = Y
    for c in r: c.alignment = Alignment(wrap_text=True, vertical="top")
for col, w in zip("ABCDEFGHIJKLMNOP", [9, 12, 32, 36, 32, 36, 12, 9, 7, 30, 9, 9, 30, 30, 45, 12]): ws.column_dimensions[col].width = w
ws.freeze_panes = "B2"; ws.auto_filter.ref = ws.dimensions
wb["How to check"].column_dimensions["A"].width = 130
wb.save(out)
print(f"\n{df.test_id.str.split('.').str[0].nunique()} AI PRs -> {len(df)} pairs  ->  {out}")
print(f"(R4 would keep {int(fl.r4_strict.sum())} of them - hidden in the sheet)")
