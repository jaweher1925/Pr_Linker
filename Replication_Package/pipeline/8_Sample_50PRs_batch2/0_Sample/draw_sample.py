"""
draw_sample.py - BATCH 2: 50 NEW AI PRs (N051-N100), same rule as the first 50 (N001-N050).

Rule (same as batch 1): AI PRs with >= 1 R3 follow-up within 30 days (linker v5, net diff, all_changes),
random per agent (quota = share of the agent, at least 2 per agent), seed 2029, the 3 closest follow-ups
of each AI PR. AI PRs already in the 50-PR and 150-PR samples are excluded.
Drawn BEFORE R4 and the LLM judge: nothing about R4 or the judge is in the label file.

Run once (RUN_draw.bat). Never overwrites a label file you started.
Output: labels_batch2_50PRs.xlsx (fill it by hand, like the first 50)
"""
import json, os, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

HERE = os.path.dirname(os.path.abspath(__file__))
S4 = os.path.dirname(os.path.dirname(HERE))
REPO = os.environ.get("EA_REPO", r"C:\Users\GIGABYTE\Desktop\THESIS_Jaweher\00_CODE\evolution-assurance")
N_PRS, PER_PR, SEED, PREFIX, START = 50, 3, 2029, "N", 51
OUT = os.path.join(HERE, "labels_batch2_50PRs.xlsx")
if os.path.exists(OUT): sys.exit(f"{OUT} already exists - not overwritten.")

pairs = pd.read_parquet(os.path.join(S4, "3_Linker_v5_R1_R3", "output", "results", "net_all_changes_30_60", "candidate_pairs.parquet"))
pairs = pairs[pairs.within_30d]
pr = pd.read_parquet(os.path.join(REPO, "data", "raw_v5", "pull_request.parquet"), columns=["id", "title", "html_url"]).drop_duplicates("id").set_index("id")
url2id = {u: i for i, u in pr.html_url.items()}

used = set()
for f in ("50_PRs/labels_50PRs_120pairs.xlsx", "150_PRs/labels_150PRs_450pairs.xlsx"):
    used |= {url2id.get(u) for u in pd.read_excel(os.path.join(S4, "5_Manual_check", f), sheet_name=0).ai_pr_url}
used.discard(None)
ai = pairs.groupby(["original_pr_id", "original_agent"]).size().reset_index()[["original_pr_id", "original_agent"]]
print(f"AI PRs with >= 1 R3 follow-up (30 days): {len(ai):,}")
ai = ai[~ai.original_pr_id.isin(used)]
print(f"excluded {len(used)} AI PRs already in the 50-PR and 150-PR samples -> {len(ai):,} left")
share = ai.original_agent.value_counts(normalize=True)
quota = (share * N_PRS).round().clip(lower=2).astype(int)
while quota.sum() > N_PRS: quota[quota.idxmax()] -= 1
while quota.sum() < N_PRS: quota[quota.idxmax()] += 1
print("quota per agent:", quota.to_dict())
picked = pd.concat([g.sample(min(quota.get(a, 0), len(g)), random_state=SEED) for a, g in ai.groupby("original_agent")])
picked = picked.sample(frac=1, random_state=SEED)

# descriptions and commit messages from GitHub (AIDev v5 has no PR body)
def token():
    v = os.environ.get("GITHUB_TOKEN"); f = os.path.join(REPO, ".env")
    if not v and os.path.exists(f):
        for ln in open(f, encoding="utf-8"):
            if ln.strip().startswith("GITHUB_TOKEN="): v = ln.split("=", 1)[1].strip().strip('"').strip("'")
    return v
TOK = token()
def get(api):
    for k in range(3):
        try:
            q = urllib.request.Request(api, headers={"Authorization": f"Bearer {TOK}", "Accept": "application/vnd.github+json", "User-Agent": "thesis-sample"})
            return json.load(urllib.request.urlopen(q, timeout=30))
        except Exception as e:
            if getattr(e, "code", None) == 404: return None
            time.sleep(3 * (k + 1))
def info(url):
    o, r, n = re.match(r"https://github.com/([^/]+)/([^/]+)/pull/(\d+)", url).groups()
    api = f"https://api.github.com/repos/{o}/{r}/pulls/{n}"
    j = get(api) or {}; c = get(api + "/commits?per_page=100") or []
    return url, (str(j.get("body") or "")[:3000], " | ".join((x.get("commit", {}).get("message") or "").split("\n")[0] for x in c)[:3000])

rows = []
for k, (pid, agent) in enumerate(picked.itertuples(index=False), START):
    fu = pairs[pairs.original_pr_id == pid].sort_values("days_after_merge").head(PER_PR)
    for j, f in enumerate(fu.itertuples(), 1):
        pu, qu = pr.html_url.get(pid), pr.html_url.get(f.followup_pr_id)
        rows.append({"test_id": f"{PREFIX}{k:03d}.{j}", "ai_agent": agent, "ai_pr_url": pu, "ai_pr_title": pr.title.get(pid),
                     "P_files_link": f"{pu}/files", "P_description": "",
                     "followup_url": qu, "followup_title": pr.title.get(f.followup_pr_id), "Q_files_link": f"{qu}/files",
                     "Q_description": "", "Q_commits": "",
                     "followup_agent": f.followup_agent, "followup_type": f.followup_task_type,
                     "days_after": round(f.days_after_merge, 1), "shared_files": "; ".join(f.shared_files),
                     "1_direct_fix? (yes/no)": "", "2_refactor_of_P? (yes/no)": "", "3_what_was_wrong (Q2)": "",
                     "4_how_it_was_fixed (Q3)": "", "notes": "", "final category": ""})
df = pd.DataFrame(rows)
urls = sorted(set(df.ai_pr_url) | set(df.followup_url))
print(f"GitHub: descriptions and commits of {len(urls)} PRs ...", flush=True)
with ThreadPoolExecutor(8) as ex: gi = dict(ex.map(info, urls))
df["P_description"] = df.ai_pr_url.map(lambda u: gi[u][0]); df["Q_description"] = df.followup_url.map(lambda u: gi[u][0])
df["Q_commits"] = df.followup_url.map(lambda u: gi[u][1])

how = pd.read_excel(os.path.join(S4, "5_Manual_check", "50_PRs", "labels_50PRs_120pairs.xlsx"), sheet_name="How to check")
with pd.ExcelWriter(OUT) as xw:
    df.to_excel(xw, sheet_name="Batch 2 - 50 PRs", index=False); how.to_excel(xw, sheet_name="How to check", index=False)
wb = load_workbook(OUT); ws = wb["Batch 2 - 50 PRs"]
for c in ws[1]: c.fill = PatternFill("solid", fgColor="0032A0"); c.font = Font(bold=True, color="FFFFFF"); c.alignment = Alignment(wrap_text=True, vertical="center")
Y = PatternFill("solid", fgColor="FFF2CC")
for r in ws.iter_rows(min_row=2):
    for c in r: c.alignment = Alignment(wrap_text=True, vertical="top")
    for c in r[15:21]: c.fill = Y
for col, w in zip("ABCDEFGHIJKLMNOPQRSTU", [9, 12, 30, 34, 14, 40, 30, 34, 14, 40, 40, 12, 9, 7, 30, 10, 10, 30, 30, 45, 12]): ws.column_dimensions[col].width = w
ws.auto_filter.ref = ws.dimensions
wb["How to check"].column_dimensions["A"].width = 130
wb.save(OUT)
print(f"\n{df.test_id.str.split('.').str[0].nunique()} AI PRs -> {len(df)} pairs -> {OUT}")
print("agents of P:", df.drop_duplicates("ai_pr_url").ai_agent.value_counts().to_dict())
