"""
run_r4.py - Rule 4 (R4) on the manually labelled pairs of ONE sample, computed from scratch.

Input : ../../5_Manual_check/<sample>/labels_*.xlsx   (R3 pairs + my labels = ground truth)
Steps : 1. download from GitHub the files + patches (net diff) of every P and Q in the sample  -> output/github_patches.json
        2. R4: keep a pair only if, in at least one shared file, Q DELETES/REWRITES a line that P ADDED
           (lines shorter than 12 characters or without letters/digits are ignored, whitespace normalised,
            version / changelog / lock / generated files ignored)
        3. compare R3 (all pairs) and R4 with my labels: pairs kept, real fixes kept, precision, recall, F1
Output: output/R4_result_<sample>.xlsx  (Summary, All pairs, Fixes lost by R4)
Run   : RUN_R4.bat   (free; needs GITHUB_TOKEN in evolution-assurance/.env)
"""
import argparse, json, os, re, sys, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
from scipy.stats import beta

HERE = os.path.dirname(os.path.abspath(__file__))
S4 = os.path.dirname(os.path.dirname(HERE))
REPO = os.environ.get("EA_REPO", r"C:\Users\GIGABYTE\Desktop\THESIS_Jaweher\00_CODE\evolution-assurance")
if not os.path.isdir(REPO): REPO = os.path.expanduser("~/ea")
ap = argparse.ArgumentParser(); ap.add_argument("--sample", default="from150", choices=["50", "150", "batch2", "from150"]); args = ap.parse_args()
SHEETS = {"50": "50_PRs/labels_50PRs_120pairs.xlsx", "150": "150_PRs/labels_150PRs_450pairs.xlsx",
          "batch2": "../8_Sample_50PRs_batch2/0_Sample/labels_batch2_50PRs.xlsx",
          "from150": "../8_Sample_50PRs_from150/0_Sample/labels_T001-T050_from150.xlsx"}
SHEET = os.path.join(S4, "5_Manual_check", SHEETS[args.sample])
OUT = os.path.join(HERE, "output"); os.makedirs(OUT, exist_ok=True)
CACHE = os.path.join(OUT, "github_patches.json")

MIN_LEN = 12
SKIP = re.compile(r"(^|/)(_{0,2}version_{0,2}\.py|VERSION(\.txt)?|CHANGELOG[^/]*|CHANGES[^/]*)$"
                  r"|(^|/)(playwright-report|htmlcov|coverage-report|site-packages)/"
                  r"|\.(lock|min\.js|map|snap)$", re.I)

def token():
    v = os.environ.get("GITHUB_TOKEN")
    f = os.path.join(REPO, ".env")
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
def pr_files(pr_url):
    need = NEED.get(pr_url, set())
    m = re.match(r"https://github.com/([^/]+)/([^/]+)/pull/(\d+)", pr_url)
    out, page = {}, 1
    while page <= 30:                                     # GitHub returns at most 3,000 files
        j = get(f"https://api.github.com/repos/{m.group(1)}/{m.group(2)}/pulls/{m.group(3)}/files?per_page=100&page={page}")
        if not j: break
        for f in j:
            if f["filename"] in need: out[f["filename"]] = f.get("patch")    # patch = None when GitHub does not show it (too large/binary)
        if len(j) < 100: break
        page += 1
    return out

# 1. labels + patches --------------------------------------------------------------------------------
s = pd.read_excel(SHEET, sheet_name=0)
if s["final category"].isna().any() or (s["final category"].astype(str).str.strip() == "").any():
    sys.exit(f"Label all pairs first ({int(s['final category'].isna().sum())} without a final category in {os.path.basename(SHEET)}). "
             "R4 and the judge stay hidden until the manual labels are done.")
for r in s.itertuples():                                   # keep only the files that P and Q share (smaller cache)
    fs = {f.strip() for f in str(r.shared_files).split(";") if f.strip()}
    NEED.setdefault(r.ai_pr_url, set()).update(fs); NEED.setdefault(r.followup_url, set()).update(fs)
print(f"sample {args.sample} PRs: {s.test_id.str.split('.').str[0].nunique()} AI PRs, {len(s)} pairs  ({os.path.basename(SHEET)})")
def save(c):
    json.dump(c, open(CACHE + ".tmp", "w", encoding="utf-8")); os.replace(CACHE + ".tmp", CACHE)
try:
    cache = json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
except Exception:
    cache = {}
cache = {u: {f: p for f, p in (v or {}).items() if f in NEED.get(u, set())} for u, v in cache.items() if u in NEED}
todo = [u for u in pd.unique(pd.concat([s.ai_pr_url, s.followup_url])) if u not in cache]
print(f"GitHub: {len(cache)} PRs already downloaded, {len(todo)} to download")
for i in range(0, len(todo), 40):
    with ThreadPoolExecutor(8) as ex:
        for u, r in zip(todo[i:i + 40], ex.map(pr_files, todo[i:i + 40])): cache[u] = r
    save(cache); print(f"   {min(i + 40, len(todo))}/{len(todo)}", flush=True)

# 2. R4 ----------------------------------------------------------------------------------------------
norm = lambda x: re.sub(r"\s+", " ", x.strip())
def lines(patch, sign):
    out = set()
    for ln in (patch or "").splitlines():
        if ln[:1] != sign or ln.startswith(("+++", "---")): continue
        b = norm(ln[1:])
        if len(b) >= MIN_LEN and re.search(r"[A-Za-z0-9]", b): out.add(b)
    return out
rows = []
for r in s.itertuples():
    P, Q = cache.get(r.ai_pr_url) or {}, cache.get(r.followup_url) or {}
    files = [f.strip() for f in str(r.shared_files).split(";") if f.strip()]
    n, ex, status = 0, [], "ok"
    for f in files:
        if SKIP.search(f): continue
        if P.get(f) is None or Q.get(f) is None: status = "patch missing"; continue
        hit = lines(P[f], "+") & lines(Q[f], "-")
        n += len(hit); ex += [f"{f}: {h[:100]}" for h in list(hit)[:2]]
    rows.append({"test_id": r.test_id, "R4_keeps": n > 0, "P_lines_deleted_by_Q": n, "R4_status": status, "example_lines": " || ".join(ex[:3])})
fl = pd.DataFrame(rows)
d = s.merge(fl, on="test_id")
lab = d["final category"].astype(str).str.upper().str.strip()
d["fix"] = lab.eq("FIX"); d["fix_or_ref"] = lab.isin(["FIX", "REFACTOR"])

# 3. compare -----------------------------------------------------------------------------------------
def ci(k, n): return (beta.ppf(.025, k, n - k + 1) if k else 0.0, beta.ppf(.975, k + 1, n - k) if k < n else 1.0)
def row(name, kept, pos):
    k, P = int(kept.sum()), int(pos.sum()); tp = int((kept & pos).sum())
    p, rc = (tp / k if k else 0), (tp / P if P else 0); lo, hi = ci(tp, k) if k else (0, 0); rlo, rhi = ci(tp, P) if P else (0, 0)
    return {"method": name, "pairs kept": k, "real kept": tp, "of real": P, "precision": f"{100*p:.1f}%", "precision 95% CI": f"{100*lo:.1f}-{100*hi:.1f}%",
            "recall": f"{100*rc:.1f}%", "recall 95% CI": f"{100*rlo:.1f}-{100*rhi:.1f}%", "F1": f"{100*(2*p*rc/(p+rc) if p + rc else 0):.1f}%"}
all_ = pd.Series(True, index=d.index)
res = pd.DataFrame([row("R3 only (linker)", all_, d.fix), row("R4", d.R4_keeps, d.fix),
                    row("R3 only - fix+refactor", all_, d.fix_or_ref), row("R4 - fix+refactor", d.R4_keeps, d.fix_or_ref)])
lost = d[d.fix_or_ref & ~d.R4_keeps]
pd.set_option("display.width", 220)
print("\n" + "=" * 100 + f"\n R3 vs R4 - {args.sample} AI PRs, {len(d)} pairs - ground truth = my labels\n" + "=" * 100)
print(res.to_string(index=False))
print(f"\nR4 status: {fl.R4_status.value_counts().to_dict()}")
print(f"fixes/refactors removed by R4: {len(lost)}" + (f" -> {', '.join(lost.test_id)}" if len(lost) else ""))
out = os.path.join(OUT, f"R4_result_{args.sample}PRs.xlsx")
cols = ["test_id", "ai_pr_title", "ai_pr_url", "followup_title", "followup_url", "shared_files", "final category", "R4_keeps", "P_lines_deleted_by_Q", "R4_status", "example_lines"]
with pd.ExcelWriter(out) as w:
    res.to_excel(w, sheet_name="Summary", index=False)
    d[cols].to_excel(w, sheet_name="All pairs", index=False)
    lost[cols].to_excel(w, sheet_name="Fixes lost by R4", index=False)
print("saved:", out)
