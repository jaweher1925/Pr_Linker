"""
draw_sample.py - STEP 1: draw 1,000 NEW random agent PRs and their R1-R3 pairs (linker_v5).

1. Sample: agent PRs with >= 1 follow-up within 30 days (linker_v5 = R1 same repo, R2 merged after P within
   30 days, R3 shared file in the net diff; mode all_changes), random per agent (quota = share of the agent,
   at least 2 per agent), seed 2030, the 3 closest follow-ups of each agent PR - same rule as the earlier samples.
   EXCLUDED: every agent PR already used (50-PR, 150-PR, batch-2 samples; from150 is inside the 150-PR sample).
2. GitHub: patches (net diff) of the shared files of every P and Q   -> output/github_patches_1000.json (resumable)
3. R4: keep a pair only if, in at least one shared file, Q deletes/rewrites a line that P added
   (lines < 12 characters or without letters/digits ignored, whitespace normalised,
    version / changelog / lock / generated files ignored) - identical to run_r4.py of the earlier samples.
Output: output/R1_R4_1000_new_PRs.xlsx   (README, Summary, Per agent, All pairs, R4 kept pairs, Agent PRs)
Run   : RUN.bat  (free; needs GITHUB_TOKEN in evolution-assurance/.env). Run again if it stops: it continues.
"""
import json, os, re, sys, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
S4 = os.path.dirname(os.path.dirname(HERE))
CANDS = [os.environ.get("EA_REPO", ""), r"C:\Users\GIGABYTE\Desktop\THESIS_Jaweher\00_CODE\evolution-assurance",
         os.path.join(os.path.dirname(os.path.dirname(S4)), "THESIS_Jaweher", "00_CODE", "evolution-assurance")]
REPO = next(p for p in CANDS if p and os.path.isdir(p))
SAMPLE = os.path.join(HERE, "sample_1000_pairs.csv")
N_PRS, PER_PR, SEED, PREFIX = 1000, 3, 2030, "K"
MIN_LEN = 12
SKIP = re.compile(r"(^|/)(_{0,2}version_{0,2}\.py|VERSION(\.txt)?|CHANGELOG[^/]*|CHANGES[^/]*)$"
                  r"|(^|/)(playwright-report|htmlcov|coverage-report|site-packages)/"
                  r"|\.(lock|min\.js|map|snap)$", re.I)

pr = pd.read_parquet(os.path.join(REPO, "data", "raw_v5", "pull_request.parquet"), columns=["id", "title", "html_url"]).drop_duplicates("id").set_index("id")

# 1. sample (drawn once, then reused) ---------------------------------------------------------------
if os.path.exists(SAMPLE):
    s = pd.read_csv(SAMPLE)
else:
    pairs = pd.read_parquet(os.path.join(S4, "3_Linker_v5_R1_R3", "output", "results", "net_all_changes_30_60", "candidate_pairs.parquet"))
    pairs = pairs[pairs.within_30d]
    url2id = {u: i for i, u in pr.html_url.items()}
    used = set()
    for f in ("5_Manual_check/50_PRs/labels_50PRs_120pairs.xlsx", "5_Manual_check/150_PRs/labels_150PRs_450pairs.xlsx",
              "8_Sample_50PRs_batch2/0_Sample/labels_batch2_50PRs.xlsx"):
        p = os.path.join(S4, f)
        if os.path.exists(p): used |= {url2id.get(u) for u in pd.read_excel(p, sheet_name=0).ai_pr_url}
    used.discard(None)
    ai = pairs.groupby(["original_pr_id", "original_agent"]).size().reset_index()[["original_pr_id", "original_agent"]]
    n_all = len(ai); ai = ai[~ai.original_pr_id.isin(used)]
    print(f"agent PRs with >= 1 follow-up (30 days): {n_all:,}; excluded {len(used)} already used -> {len(ai):,} left")
    share = ai.original_agent.value_counts(normalize=True)
    quota = (share * N_PRS).round().clip(lower=2).astype(int)
    while quota.sum() > N_PRS: quota[quota.idxmax()] -= 1
    while quota.sum() < N_PRS: quota[quota.idxmax()] += 1
    print("quota per agent:", quota.to_dict())
    picked = pd.concat([g.sample(min(quota.get(a, 0), len(g)), random_state=SEED) for a, g in ai.groupby("original_agent")]).sample(frac=1, random_state=SEED)
    rows = []
    for k, r in enumerate(picked.itertuples(), 1):
        g = pairs[pairs.original_pr_id == r.original_pr_id].sort_values("days_after_merge").head(PER_PR)
        for j, q in enumerate(g.itertuples(), 1):
            rows.append({"pair_id": f"{PREFIX}{k:04d}.{j}", "agent": q.original_agent,
                         "ai_pr_url": pr.html_url.get(q.original_pr_id), "ai_pr_title": pr.title.get(q.original_pr_id),
                         "followup_url": pr.html_url.get(q.followup_pr_id), "followup_title": pr.title.get(q.followup_pr_id),
                         "followup_agent": q.followup_agent, "followup_type": q.followup_task_type,
                         "days_after": round(float(q.days_after_merge), 2), "shared_files": "; ".join(list(q.shared_files))})
    s = pd.DataFrame(rows); s.to_csv(SAMPLE, index=False)
print(f"sample: {s.pair_id.str.split('.').str[0].nunique()} agent PRs, {len(s)} pairs")


xl = os.path.join(HERE, "sample_1000_PRs.xlsx")
with pd.ExcelWriter(xl) as w:
    s.to_excel(w, sheet_name="1000 PRs - R1-R3 pairs", index=False)
    s.assign(agent_pr_id=s.pair_id.str.split(".").str[0]).drop_duplicates("agent_pr_id")[["agent_pr_id", "agent", "ai_pr_title", "ai_pr_url"]].to_excel(w, sheet_name="1000 agent PRs", index=False)
print("saved:", SAMPLE, "and", xl)
