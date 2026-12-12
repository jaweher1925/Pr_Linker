"""
run_r4.py - STEP 2: R4 on the 1,000 random agent PRs of ../1_Random_1000_PRs (no LLM judge, no labels).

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
OUT = os.path.join(HERE, "output"); os.makedirs(OUT, exist_ok=True)
CACHE = os.path.join(OUT, "github_patches_1000.json")
SAMPLE = os.path.join(os.path.dirname(HERE), "1_Random_1000_PRs", "sample_1000_pairs.csv")
N_PRS, PER_PR, SEED, PREFIX = 1000, 3, 2030, "K"
MIN_LEN = 12
SKIP = re.compile(r"(^|/)(_{0,2}version_{0,2}\.py|VERSION(\.txt)?|CHANGELOG[^/]*|CHANGES[^/]*)$"
                  r"|(^|/)(playwright-report|htmlcov|coverage-report|site-packages)/"
                  r"|\.(lock|min\.js|map|snap)$", re.I)


# 1. sample from step 1 ---------------------------------------------------------------------------
if not os.path.exists(SAMPLE): sys.exit("Run ../1_Random_1000_PRs/RUN_draw.bat first.")
s = pd.read_csv(SAMPLE)
print(f"sample: {s.pair_id.str.split('.').str[0].nunique()} agent PRs, {len(s)} pairs")

# 2. GitHub patches ---------------------------------------------------------------------------------
def token():
    v = os.environ.get("GITHUB_TOKEN"); f = os.path.join(REPO, ".env")
    if not v and os.path.exists(f):
        for ln in open(f, encoding="utf-8"):
            if ln.strip().startswith("GITHUB_TOKEN="): v = ln.split("=", 1)[1].strip().strip('"').strip("'")
    return v
TOK = token()
def get(url):
    for k in range(5):
        try:
            r = urllib.request.Request(url, headers={"Authorization": f"Bearer {TOK}", "Accept": "application/vnd.github+json", "User-Agent": "thesis-r4"})
            return json.load(urllib.request.urlopen(r, timeout=60))
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(5 * (k + 1))
        except Exception:
            time.sleep(5 * (k + 1))
    return None
NEED = {}
for r in s.itertuples():
    fs = {f.strip() for f in str(r.shared_files).split(";") if f.strip()}
    NEED.setdefault(r.ai_pr_url, set()).update(fs); NEED.setdefault(r.followup_url, set()).update(fs)
def pr_files(u):
    need = NEED.get(u, set()); m = re.match(r"https://github.com/([^/]+)/([^/]+)/pull/(\d+)", u)
    out, page = {}, 1
    while page <= 30:
        j = get(f"https://api.github.com/repos/{m.group(1)}/{m.group(2)}/pulls/{m.group(3)}/files?per_page=100&page={page}")
        if not j: break
        for f in j:
            if f["filename"] in need: out[f["filename"]] = f.get("patch")
        if len(j) < 100: break
        page += 1
    return out
def save(c):
    json.dump(c, open(CACHE + ".tmp", "w", encoding="utf-8")); os.replace(CACHE + ".tmp", CACHE)
try: cache = json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
except Exception: cache = {}
todo = [u for u in pd.unique(pd.concat([s.ai_pr_url, s.followup_url])) if u not in cache]
print(f"GitHub: {len(cache)} PRs already downloaded, {len(todo)} to download", flush=True)
for i in range(0, len(todo), 80):
    with ThreadPoolExecutor(8) as ex:
        for u, r in zip(todo[i:i + 80], ex.map(pr_files, todo[i:i + 80])): cache[u] = r
    save(cache); print(f"   {min(i + 80, len(todo))}/{len(todo)}", flush=True)

# 3. R4 ---------------------------------------------------------------------------------------------
norm = lambda x: re.sub(r"\s+", " ", x.strip())
def lines(patch, sign):
    out = set()
    for ln in (patch or "").splitlines():
        if ln[:1] != sign or ln.startswith(("+++", "---")): continue
        b = norm(ln[1:])
        if len(b) >= MIN_LEN and re.search(r"[A-Za-z0-9]", b): out.add(b)
    return out
res = []
for r in s.itertuples():
    P, Q = cache.get(r.ai_pr_url) or {}, cache.get(r.followup_url) or {}
    n, ex, status = 0, [], "ok"
    for f in [f.strip() for f in str(r.shared_files).split(";") if f.strip()]:
        if SKIP.search(f): continue
        if P.get(f) is None or Q.get(f) is None: status = "patch missing"; continue
        hit = lines(P[f], "+") & lines(Q[f], "-")
        n += len(hit); ex += [f"{f}: {h[:100]}" for h in list(hit)[:2]]
    res.append({"pair_id": r.pair_id, "R4_keeps": n > 0, "P_lines_changed_by_Q": n, "R4_status": status, "example_lines": " || ".join(ex[:3])})
d = s.merge(pd.DataFrame(res), on="pair_id")
d.insert(1, "agent_pr_id", d.pair_id.str.split(".").str[0])

nP = d.agent_pr_id.nunique(); kept = d[d.R4_keeps]
summ = pd.DataFrame([
    ["Agent PRs in the sample (new, never analyzed)", nP],
    ["Pairs after R1-R3 (3 closest follow-ups per agent PR)", len(d)],
    ["Pairs kept by R4", len(kept)],
    ["Share of pairs kept by R4", f"{100*len(kept)/len(d):.1f}%"],
    ["Agent PRs with >= 1 pair kept by R4", kept.agent_pr_id.nunique()],
    ["Share of agent PRs with >= 1 pair kept by R4", f"{100*kept.agent_pr_id.nunique()/nP:.1f}%"],
    ["Pairs kept by R4 whose follow-up is typed fix", int((kept.followup_type == "fix").sum())],
    ["Pairs with a missing patch (GitHub did not return it)", int((d.R4_status != "ok").sum())],
], columns=["Measure", "Value"])
per = d.groupby("agent").agg(agent_PRs=("agent_pr_id", "nunique"), pairs=("pair_id", "size"), R4_kept=("R4_keeps", "sum")).reset_index()
per["R4_kept_%"] = (100 * per.R4_kept / per.pairs).round(1)
per["agent_PRs_with_R4_pair"] = per.agent.map(kept.groupby("agent").agent_pr_id.nunique()).fillna(0).astype(int)
agents = d.groupby(["agent_pr_id", "agent", "ai_pr_url", "ai_pr_title"]).agg(pairs=("pair_id", "size"), R4_kept=("R4_keeps", "sum")).reset_index()
readme = pd.DataFrame({"README": [
    "1,000 NEW agent PRs (never used in the thesis samples) run through R1-R4. No LLM judge, no manual labels.",
    "R1 same repository · R2 Q merged after P within 30 days · R3 shared file in the net diff (linker_v5, all_changes)",
    "R4 keep the pair only if Q deletes/rewrites a line that P added (>= 12 characters, whitespace normalised).",
    "Sample: random per agent (quota = agent share, min 2), seed 2030, 3 closest follow-ups per agent PR.",
    "Excluded: agent PRs of the 50-PR, 150-PR and batch-2 samples.",
    "R4 kept = candidate fixes only (in the thesis, R4 precision was about 15%): they still need manual check or the judge.",
    "Sheets: Summary · Per agent · All pairs · R4 kept pairs · Agent PRs"]})
out = os.path.join(OUT, "R1_R4_1000_new_PRs.xlsx")
cols = ["pair_id", "agent_pr_id", "agent", "ai_pr_title", "ai_pr_url", "followup_title", "followup_url", "followup_agent", "followup_type", "days_after", "shared_files", "R4_keeps", "P_lines_changed_by_Q", "R4_status", "example_lines"]
with pd.ExcelWriter(out) as w:
    readme.to_excel(w, sheet_name="README", index=False)
    summ.to_excel(w, sheet_name="Summary", index=False)
    per.to_excel(w, sheet_name="Per agent", index=False)
    d[cols].to_excel(w, sheet_name="All pairs", index=False)
    kept[cols].to_excel(w, sheet_name="R4 kept pairs", index=False)
    agents.to_excel(w, sheet_name="Agent PRs", index=False)
print(summ.to_string(index=False)); print(per.to_string(index=False)); print("saved:", out)
