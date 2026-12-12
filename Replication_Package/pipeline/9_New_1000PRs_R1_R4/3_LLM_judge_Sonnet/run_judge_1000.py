"""
run_judge_1000.py - STEP 3: the paper's LLM judge (Claude Sonnet 5.5, effort low) on the 1,000 new agent PRs.

Input : ../2_R4/output/R1_R4_1000_new_PRs.xlsx   (pairs + R4 decision)
        ../2_R4/output/github_patches_1000.json  (code of the shared files)
Pairs : by default the 611 pairs KEPT BY R4 (use --all for all 2,335 pairs)
Steps : 1. GitHub: description + commit messages of every P and Q        -> output/github_info_1000.json
        2. one case per pair (same format and prompt as the paper) -> is Q a "Direct fix" of P?
           (resumable: answers saved one by one in output/judgments_1000_*.jsonl)
        3. table of the judge labels (no manual labels here)
Output: output/Sonnet_judge_1000_new_PRs_all_pairs.xlsx  (Summary, Per agent, Direct fix pairs, All judged pairs)
Run   : RUN_Sonnet_judge_1000.bat   (PAID - ANTHROPIC_API_KEY in evolution-assurance/.env). Run again if it stops: it continues.
"""
import argparse, json, os, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
STEP = os.path.dirname(HERE); S4 = os.path.dirname(STEP)
REPO = os.environ.get("EA_REPO", r"C:\Users\GIGABYTE\Desktop\THESIS_Jaweher\00_CODE\evolution-assurance")
sys.path.insert(0, os.path.join(REPO, "src"))
from prfix.rq1_fix_rates.judge.prompt import JUDGE_TOOL, build_system_prompt, coerce_label, pick_exemplars, render_case  # noqa

ap = argparse.ArgumentParser()
ap.add_argument("--model", default="claude-sonnet-5-5"); ap.add_argument("--effort", default="low")
ap.add_argument("--all", action="store_true", help="judge all 2,335 pairs instead of the 611 kept by R4")
ap.add_argument("--workers", type=int, default=5); ap.add_argument("--limit", type=int, default=None)
ap.add_argument("--results-only", action="store_true"); ap.add_argument("--dry-run", action="store_true")
args = ap.parse_args()

R4OUT = os.path.join(STEP, "2_R4", "output")
XLSX = os.path.join(R4OUT, "R1_R4_1000_new_PRs.xlsx")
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

# 1. pairs ---------------------------------------------------------------------------------------
if not os.path.exists(XLSX): sys.exit("Run ../2_R4/RUN_R4.bat first.")
s = pd.read_excel(XLSX, sheet_name="All pairs" if args.all else "R4 kept pairs")
scope = "all pairs" if args.all else "pairs kept by R4"
print(f"{scope}: {len(s)} pairs from {s.agent_pr_id.nunique()} agent PRs", flush=True)
patches = json.load(open(os.path.join(R4OUT, "github_patches_1000.json"), encoding="utf-8"))

# 2. GitHub: description + commits + id ------------------------------------------------------------
GH = os.path.join(OUT, "github_info_1000.json")
try: gh = json.load(open(GH, encoding="utf-8")) if os.path.exists(GH) else {}
except Exception: gh = {}
tok = env_key("GITHUB_TOKEN")
def gh_get(url):
    for k in range(8):
        try:
            r = urllib.request.Request(url, headers={"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json", "User-Agent": "thesis-judge"})
            return json.load(urllib.request.urlopen(r, timeout=30))
        except Exception as e:
            c = getattr(e, "code", None)
            if c == 404: return None
            if c in (403, 429):                                  # GitHub rate limit: wait until it resets
                try: reset = int(e.headers.get("X-RateLimit-Reset", "0"))
                except Exception: reset = 0
                wait = max(60, min(3700, reset - int(time.time()) + 5)) if reset else 60
                print(f"   GitHub rate limit - waiting {wait // 60} min ...", flush=True); time.sleep(wait); continue
            time.sleep(5 * (k + 1))
def pr_info(url):
    o, r, n = re.match(r"https://github.com/([^/]+)/([^/]+)/pull/(\d+)", url).groups()
    api = f"https://api.github.com/repos/{o}/{r}/pulls/{n}"
    j = gh_get(api) or {}; c = gh_get(api + "/commits?per_page=100") or []
    return url, {"id": j.get("id"), "body": (j.get("body") or "")[:6000],
                 "commits": [(x.get("commit", {}).get("message") or "")[:400] for x in c][:30]}
todo = sorted(u for u in set(s.ai_pr_url) | set(s.followup_url) if not (gh.get(u) or {}).get("id"))   # missing or failed -> download again
print(f"GitHub: {len(gh)} PRs already downloaded, {len(todo)} to download", flush=True)
for i in range(0, len(todo), 40):
    with ThreadPoolExecutor(8) as ex:
        for u, v in ex.map(pr_info, todo[i:i + 40]): gh[u] = v
    save(gh, GH); print(f"   {min(i + 40, len(todo))}/{len(todo)}", flush=True)

# 3. one case per pair (paper format) --------------------------------------------------------------
by_p = {}
if os.path.exists(PAIRS):
    net = pd.read_parquet(PAIRS, columns=["original_pr_id", "followup_pr_id", "followup_merged_at", "shared_files"])
    pids = {gh[u]["id"] for u in s.ai_pr_url if gh.get(u, {}).get("id")}
    by_p = {k: g for k, g in net[net.original_pr_id.isin(pids)].groupby("original_pr_id")}
def n_before(p_url, q_url, shared):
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
    cases.append({"pair_id": r.pair_id, "p_title": r.ai_pr_title, "q_title": r.followup_title,
                  "p_body": pi.get("body", ""), "q_body": qi.get("body", ""), "p_commits": pi.get("commits", []), "q_commits": qi.get("commits", []),
                  "day_gap": int(round(float(r.days_after))), "q_type": r.followup_type, "n_intervening": n_before(r.ai_pr_url, r.followup_url, sh),
                  "shared": [{"name": f, "p_patch": cap(pp.get(f)), "q_patch": cap(qp.get(f)), "boilerplate": False} for f in sh]})
gold = json.load(open(GOLD, encoding="utf-8")); ex_ids, _ = pick_exemplars(gold)
system_prompt = build_system_prompt(gold, ex_ids)

# 4. the judge (resumable) -------------------------------------------------------------------------
CK = os.path.join(OUT, f"judgments_1000_{args.model}_{args.effort}.jsonl")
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
                  messages=[{"role": "user", "content": render_case(case)}], tools=[JUDGE_TOOL], tool_choice={"type": "auto"})
        if not any(t in args.model for t in NO_TEMP): kw["temperature"] = 0
        if args.effort: kw["extra_body"] = {"output_config": {"effort": args.effort}}
        try:
            resp = client.messages.create(**kw); tu = [x for x in resp.content if getattr(x, "type", "") == "tool_use"]
            if tu: out = dict(tu[0].input); out["label"] = coerce_label(out.get("label")) or "ERROR"
            elif resp.stop_reason == "refusal": out = {"label": "REFUSED", "rationale": "model refused"}
            else: out = {"label": "ERROR", "rationale": "no tool call (stop: %s)" % resp.stop_reason}
        except Exception as e:
            out = {"label": "ERROR", "rationale": f"{type(e).__name__}: {str(e)[:300]}"}
        out["pair_id"] = case["pair_id"]; out["model"] = args.model; return out
    with open(CK, "a", encoding="utf-8") as ck:
        o = judge(todo[0]); ck.write(json.dumps(o) + "\n"); ck.flush(); done[o["pair_id"]] = o
        print(f"   1/{len(todo)} {o['pair_id']}: {o['label']}", flush=True)
        if o["label"] == "ERROR": sys.exit("first call failed: " + o.get("rationale", ""))
        with ThreadPoolExecutor(args.workers) as ex:
            for i, f in enumerate(as_completed([ex.submit(judge, c) for c in todo[1:]]), 2):
                o = f.result(); ck.write(json.dumps(o) + "\n"); ck.flush(); done[o["pair_id"]] = o
                print(f"   {i}/{len(todo)} {o['pair_id']}: {o['label']}", flush=True)

# 5. results ---------------------------------------------------------------------------------------
s["judge_label"] = s.pair_id.map(lambda t: done.get(t, {}).get("label"))
s["judge_rationale"] = s.pair_id.map(lambda t: done.get(t, {}).get("rationale"))
s["judge_direct_fix"] = s.judge_label.eq("Direct fix")
J = s[s.judge_label.notna() & s.judge_label.ne("ERROR")]
df = J[J.judge_direct_fix]
summ = pd.DataFrame([
    ["Scope", scope],
    ["Pairs to judge", len(s)],
    ["Pairs judged", len(J)],
    ["Pairs refused by the model", int(J.judge_label.eq("REFUSED").sum())],
    ["Pairs labeled Direct fix", len(df)],
    ["Agent PRs with >= 1 Direct fix", df.agent_pr_id.nunique()],
    ["Direct fix whose follow-up is typed fix", int((df.followup_type == "fix").sum())],
] + [[f"Label: {k}", v] for k, v in J.judge_label.value_counts().items()], columns=["Measure", "Value"])
per = J.groupby("agent").agg(pairs_judged=("pair_id", "size"), direct_fix=("judge_direct_fix", "sum")).reset_index()
pd.set_option("display.width", 220)
print("\n" + summ.to_string(index=False)); print(per.to_string(index=False))
if len(J) < len(s): print(f"\nNOTE: {len(s) - len(J)} pairs not judged yet (or ERROR). Run the .bat again - it continues where it stopped.")
cols = ["pair_id", "agent_pr_id", "agent", "ai_pr_title", "ai_pr_url", "followup_title", "followup_url", "followup_type", "days_after",
        "shared_files", "R4_keeps", "P_lines_changed_by_Q", "judge_label", "judge_rationale"]
out = os.path.join(OUT, "Sonnet_judge_1000_new_PRs_" + ("all_pairs" if args.all else "R4_kept") + ".xlsx")
with pd.ExcelWriter(out) as w:
    summ.to_excel(w, sheet_name="Summary", index=False)
    per.to_excel(w, sheet_name="Per agent", index=False)
    df[cols].assign(my_label="").to_excel(w, sheet_name="Direct fix pairs", index=False)
    s[cols].to_excel(w, sheet_name="All judged pairs", index=False)
print("saved:", out)
