"""
run_judge.py - the paper's LLM judge on the manually labelled R3 pairs of ONE sample.

Input : ../../5_Manual_check/<sample>/labels_*.xlsx       (R3 pairs + my labels = ground truth)
        ../1_R4/output/github_patches.json + R4_result_*.xlsx   (code of the shared files + R4 decision, from step 1_R4)
Steps : 1. GitHub: description + commit messages of every P and Q            -> output/github_info.json
        2. build one case per pair (same format as the paper) and ask Claude: is Q a "Direct fix" of P?
           (resumable: answers are saved one by one in output/judgments_*.jsonl)
        3. compare 4 methods with my labels: R3 only / R3 + R4 / R3 + judge / R3 + R4 + judge
Output: output/LLM_judge_result_<sample>PRs.xlsx  (Summary, All pairs, Disagreements)
Run   : RUN_judge.bat   (PAID - uses ANTHROPIC_API_KEY in evolution-assurance/.env)
        RUN_results_only.bat  (free - only rebuilds the table from the saved answers)
"""
import argparse, json, os, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
import pandas as pd
from scipy.stats import beta

HERE = os.path.dirname(os.path.abspath(__file__))
S4 = os.path.dirname(os.path.dirname(HERE))
REPO = os.environ.get("EA_REPO", r"C:\Users\GIGABYTE\Desktop\THESIS_Jaweher\00_CODE\evolution-assurance")
sys.path.insert(0, os.path.join(REPO, "src"))
from prfix.rq1_fix_rates.judge.prompt import JUDGE_TOOL, build_system_prompt, coerce_label, pick_exemplars, render_case  # noqa

ap = argparse.ArgumentParser()
ap.add_argument("--sample", default="from150", choices=["50", "150", "batch2", "from150"])
ap.add_argument("--model", default="claude-sonnet-5-5"); ap.add_argument("--effort", default="low")   # same judge as the paper
ap.add_argument("--workers", type=int, default=5); ap.add_argument("--limit", type=int, default=None)
ap.add_argument("--results-only", action="store_true"); ap.add_argument("--dry-run", action="store_true")
args = ap.parse_args()

SHEETS = {"50": "50_PRs/labels_50PRs_120pairs.xlsx", "150": "150_PRs/labels_150PRs_450pairs.xlsx",
          "batch2": "../8_Sample_50PRs_batch2/0_Sample/labels_batch2_50PRs.xlsx",
          "from150": "../8_Sample_50PRs_from150/0_Sample/labels_T001-T050_from150.xlsx"}
SHEET = os.path.join(S4, "5_Manual_check", SHEETS[args.sample])
R4DIR = os.path.join(os.path.dirname(HERE), "1_R4", "output")
PAIRS = os.path.join(S4, "3_Linker_v5_R1_R3", "output", "results", "net_all_changes_30_60", "candidate_pairs.parquet")
GOLD = os.path.join(REPO, "data", "judge", "rq1_judge_cases.json")
OUT = os.path.join(HERE, "output"); os.makedirs(OUT, exist_ok=True)
PATCH_CAP, NO_TEMP = 12000, ("opus-4-7", "opus-4-8", "fable-5", "mythos-5", "mythos-preview", "sonnet-5-5")

def env_key(name):
    v = os.environ.get(name); f = os.path.join(REPO, ".env")
    if not v and os.path.exists(f):
        for ln in open(f, encoding="utf-8"):
            if ln.strip().startswith(name + "="): v = ln.split("=", 1)[1].strip().strip('"').strip("'")
    return v
def save(obj, path):
    json.dump(obj, open(path + ".tmp", "w", encoding="utf-8")); os.replace(path + ".tmp", path)

# ---------------------------------------------------------------- 1. my labels + R4 (from step 1_R4)
s = pd.read_excel(SHEET, sheet_name=0)
if s["final category"].isna().any() or (s["final category"].astype(str).str.strip() == "").any():
    sys.exit(f"Label all pairs first ({int(s['final category'].isna().sum())} without a final category in {os.path.basename(SHEET)}). "
             "R4 and the judge stay hidden until the manual labels are done.")
r4 = pd.read_excel(os.path.join(R4DIR, f"R4_result_{args.sample}PRs.xlsx"), sheet_name="All pairs")[["test_id", "R4_keeps"]]
s = s.merge(r4, on="test_id", how="left")
lab = s["final category"].astype(str).str.upper().str.strip()
s["fix"] = lab.eq("FIX"); s["fix_or_ref"] = lab.isin(["FIX", "REFACTOR"])
print(f"sample {args.sample} PRs: {s.test_id.str.split('.').str[0].nunique()} AI PRs, {len(s)} pairs, my FIX = {int(s.fix.sum())}")
patches = json.load(open(os.path.join(R4DIR, "github_patches.json"), encoding="utf-8"))

# ---------------------------------------------------------------- 2. GitHub: description + commits + id
GH = os.path.join(OUT, "github_info.json")
try: gh = json.load(open(GH, encoding="utf-8")) if os.path.exists(GH) else {}
except Exception: gh = {}
tok = env_key("GITHUB_TOKEN")
def gh_get(url):
    for k in range(4):
        try:
            r = urllib.request.Request(url, headers={"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json", "User-Agent": "thesis-judge"})
            return json.load(urllib.request.urlopen(r, timeout=30))
        except Exception as e:
            if getattr(e, "code", None) == 404: return None
            time.sleep(5 * (k + 1))
def pr_info(url):
    o, r, n = re.match(r"https://github.com/([^/]+)/([^/]+)/pull/(\d+)", url).groups()
    api = f"https://api.github.com/repos/{o}/{r}/pulls/{n}"
    j = gh_get(api) or {}; c = gh_get(api + "/commits?per_page=100") or []
    return url, {"id": j.get("id"), "body": (j.get("body") or "")[:6000],
                 "commits": [(x.get("commit", {}).get("message") or "")[:400] for x in c][:30]}
todo = sorted(u for u in set(s.ai_pr_url) | set(s.followup_url) if u not in gh)
print(f"GitHub: {len(gh)} PRs already downloaded, {len(todo)} to download", flush=True)
for i in range(0, len(todo), 40):
    with ThreadPoolExecutor(8) as ex:
        for u, v in ex.map(pr_info, todo[i:i + 40]): gh[u] = v
    save(gh, GH); print(f"   {min(i + 40, len(todo))}/{len(todo)}", flush=True)

# ---------------------------------------------------------------- 3. one case per pair (paper format)
net = pd.read_parquet(PAIRS, columns=["original_pr_id", "followup_pr_id", "followup_merged_at", "shared_files"])
pids = {gh[u]["id"] for u in s.ai_pr_url if gh.get(u, {}).get("id")}
net = net[net.original_pr_id.isin(pids)]; by_p = {k: g for k, g in net.groupby("original_pr_id")}
def n_before(p_url, q_url, shared):                     # follow-ups of P on the same files merged before Q
    g = by_p.get(gh.get(p_url, {}).get("id")); qid = gh.get(q_url, {}).get("id")
    if g is None or qid not in set(g.followup_pr_id): return 0
    t = g[g.followup_pr_id == qid].followup_merged_at.iloc[0]
    return int(sum(1 for fs in g[(g.followup_merged_at < t) & (g.followup_pr_id != qid)].shared_files if set(fs) & set(shared)))
cap = lambda x: (x or "")[:PATCH_CAP] + (f"\n... [truncated {len(x) - PATCH_CAP:,} more chars] ..." if x and len(x) > PATCH_CAP else "")
cases = []
for r in s.itertuples():
    sh = [f.strip() for f in str(r.shared_files).split(";") if f.strip()]
    pp, qp = patches.get(r.ai_pr_url) or {}, patches.get(r.followup_url) or {}
    pi, qi = gh.get(r.ai_pr_url, {}), gh.get(r.followup_url, {})
    cases.append({"pair_id": r.test_id, "p_title": r.ai_pr_title, "q_title": r.followup_title,
                  "p_body": pi.get("body", ""), "q_body": qi.get("body", ""), "p_commits": pi.get("commits", []), "q_commits": qi.get("commits", []),
                  "day_gap": int(round(float(r.days_after))), "q_type": r.followup_type, "n_intervening": n_before(r.ai_pr_url, r.followup_url, sh),
                  "shared": [{"name": f, "p_patch": cap(pp.get(f)), "q_patch": cap(qp.get(f)), "boilerplate": False} for f in sh]})
gold = json.load(open(GOLD, encoding="utf-8")); ex_ids, _ = pick_exemplars(gold)
system_prompt = build_system_prompt(gold, ex_ids)

# ---------------------------------------------------------------- 4. the judge (resumable)
CK = os.path.join(OUT, f"judgments_{args.sample}PRs_{args.model}_{args.effort}.jsonl")
done = {}
if os.path.exists(CK):
    for ln in open(CK, encoding="utf-8"):
        try: d = json.loads(ln)
        except Exception: continue
        if d.get("label") != "ERROR": done[d["pair_id"]] = d
todo = [] if args.results_only else [c for c in cases if c["pair_id"] not in done]
if args.limit: todo = todo[: args.limit]
chars = sum(len(render_case(c)) for c in todo)
print(f"judge: {args.model} (effort {args.effort}) | already judged {len(done)} | to judge now {len(todo)} "
      f"| about {chars // 4:,} input tokens + system prompt {len(system_prompt) // 4:,} tokens (cached)", flush=True)
if args.dry_run: sys.exit(0)
if todo:
    import anthropic
    key = env_key("ANTHROPIC_API_KEY")
    if not key: sys.exit("No ANTHROPIC_API_KEY in evolution-assurance/.env")
    client = anthropic.Anthropic(api_key=key, max_retries=3, timeout=300)
    def judge(case):
        kw = dict(model=args.model, max_tokens=8096, system=[{"type": "text", "text": system_prompt, "cache_control": {"type": "ephemeral"}}],
                  messages=[{"role": "user", "content": render_case(case)}], tools=[JUDGE_TOOL], tool_choice={"type": "auto"})   # Sonnet 5.5 does not accept a forced tool; the prompt asks for the tool call
        if not any(t in args.model for t in NO_TEMP): kw["temperature"] = 0
        if args.effort: kw["extra_body"] = {"output_config": {"effort": args.effort}}
        try:
            resp = client.messages.create(**kw); tu = [x for x in resp.content if getattr(x, "type", "") == "tool_use"]
            if tu: out = dict(tu[0].input); out["label"] = coerce_label(out.get("label")) or "ERROR"
            else: out = {"label": "ERROR", "rationale": "no tool call (stop: %s)" % resp.stop_reason}   # retried on the next run
        except Exception as e:
            out = {"label": "ERROR", "rationale": f"{type(e).__name__}: {str(e)[:300]}"}
        out["pair_id"] = case["pair_id"]; out["model"] = args.model; return out
    with open(CK, "a", encoding="utf-8") as ck:
        o = judge(todo[0]); ck.write(json.dumps(o) + "\n"); ck.flush(); done[o["pair_id"]] = o     # first one alone (fills the cache)
        print(f"   1/{len(todo)} {o['pair_id']}: {o['label']}", flush=True)
        if o["label"] == "ERROR": sys.exit("first call failed: " + o.get("rationale", ""))
        with ThreadPoolExecutor(args.workers) as ex:
            for i, f in enumerate(as_completed([ex.submit(judge, c) for c in todo[1:]]), 2):
                o = f.result(); ck.write(json.dumps(o) + "\n"); ck.flush(); done[o["pair_id"]] = o
                print(f"   {i}/{len(todo)} {o['pair_id']}: {o['label']}", flush=True)

# ---------------------------------------------------------------- 5. compare the 4 methods with my labels
s["judge_label"] = s.test_id.map(lambda t: done.get(t, {}).get("label"))
s["judge_rationale"] = s.test_id.map(lambda t: done.get(t, {}).get("rationale"))
s["judge_fix"] = s.judge_label.eq("Direct fix")
E_ = s[s.judge_label.notna() & s.judge_label.ne("ERROR")].copy()
def ci(k, n):
    if n == 0: return "-"
    lo = beta.ppf(0.025, k, n - k + 1) if k else 0.0; hi = beta.ppf(0.975, k + 1, n - k) if k < n else 1.0
    return f"{100*lo:.1f}-{100*hi:.1f}%"
def row(name, kept, real):
    k, tp, n = int(kept.sum()), int((kept & real).sum()), int(real.sum())
    p = tp / k if k else 0; r = tp / n if n else 0
    return {"method": name, "pairs kept": k, "real kept": tp, "of real": n, "precision": f"{100*p:.1f}%", "precision 95% CI": ci(tp, k),
            "recall": f"{100*r:.1f}%", "recall 95% CI": ci(tp, n), "F1": f"{100*(2*p*r/(p+r) if p + r else 0):.1f}%"}
all_ = pd.Series(True, index=E_.index)
res = pd.DataFrame([row("R3 only", all_, E_.fix), row("R3 + R4", E_.R4_keeps, E_.fix),
                    row("R3 + LLM judge", E_.judge_fix, E_.fix), row("R3 + R4 + LLM judge", E_.R4_keeps & E_.judge_fix, E_.fix)])
pd.set_option("display.width", 220)
print("\n" + "=" * 100 + f"\n {args.sample} AI PRs - {len(E_)} pairs judged - ground truth = my labels (FIX)\n" + "=" * 100)
print(res.to_string(index=False))
print("\njudge labels:", E_.judge_label.value_counts().to_dict())
print(f"my FIX missed by the judge: {list(E_[E_.fix & ~E_.judge_fix].test_id)}")
print(f"judge 'Direct fix' that I did NOT label FIX: {list(E_[~E_.fix & E_.judge_fix].test_id)}")
if len(E_) < len(s): print(f"\nNOTE: {len(s) - len(E_)} pairs not judged yet (or ERROR). Run RUN_judge.bat again - it continues where it stopped.")
out = os.path.join(OUT, f"LLM_judge_result_{args.sample}PRs.xlsx")
cols = ["test_id", "ai_pr_title", "ai_pr_url", "followup_title", "followup_url", "shared_files", "final category", "R4_keeps", "judge_label", "judge_rationale"]
with pd.ExcelWriter(out) as w:
    res.to_excel(w, sheet_name="Summary", index=False)
    s[cols].to_excel(w, sheet_name="All pairs", index=False)
    E_[E_.fix != E_.judge_fix][cols].to_excel(w, sheet_name="Disagreements", index=False)
print("saved:", out)
