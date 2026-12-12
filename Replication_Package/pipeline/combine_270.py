"""
combine_270.py - RQ1.3 on the same 270 pairs (11 real fixes)

Combines the two samples where BOTH Rule 4 and the LLM judge were run:
  - 6_Sample_50PRs           : 50 agent PRs, 120 pairs (N001-N050)
  - 8_Sample_50PRs_from150   : 50 agent PRs, 150 pairs (T001-T050)

Ground truth = my manual labels (final category = FIX), read from the label files,
so the adjudicated label of T046.2 (FIX) is always used.
Rule 4 decision and judge label = the saved outputs (no GitHub call, no paid API call).

Run: double-click RUN_combine_270.bat   (free)
Output: printed table + RQ1.3_270_pairs.xlsx next to this script
"""
import os, sys
import pandas as pd
from scipy.stats import beta

HERE = os.path.dirname(os.path.abspath(__file__))
S4 = HERE  # this script sits in Sprint4_Linker

LABELS = [os.path.join(S4, "5_Manual_check", "50_PRs", "labels_50PRs_120pairs.xlsx"),
          os.path.join(S4, "8_Sample_50PRs_from150", "0_Sample", "labels_T001-T050_from150.xlsx")]
JUDGE = [os.path.join(S4, "6_Sample_50PRs", "2_LLM_judge_Opus", "output", "LLM_judge_result_50PRs.xlsx"),
         os.path.join(S4, "8_Sample_50PRs_from150", "2_LLM_judge_Opus", "output", "LLM_judge_result_from150PRs.xlsx")]


def final_col(df):
    return [c for c in df.columns if "final" in str(c).lower()][0]


def ci(k, n):  # Clopper-Pearson 95%
    if n == 0:
        return "-"
    lo = 0.0 if k == 0 else beta.ppf(0.025, k, n - k + 1)
    hi = 1.0 if k == n else beta.ppf(0.975, k + 1, n - k)
    return f"{lo*100:.1f}-{hi*100:.1f}%"


parts = []
for lab, jud in zip(LABELS, JUDGE):
    L = pd.read_excel(lab, sheet_name=0)
    L = L[L["test_id"].notna()][["test_id", final_col(L)]].rename(columns={final_col(L): "label"})
    J = pd.read_excel(jud, sheet_name="All pairs")[["test_id", "R4_keeps", "judge_label"]]
    parts.append(L.merge(J, on="test_id", how="inner"))
D = pd.concat(parts, ignore_index=True)
D["fix"] = D["label"].astype(str).str.strip().str.upper().eq("FIX")
D["r4"] = D["R4_keeps"].astype(str).str.lower().isin(["true", "1", "yes"])
D["judge"] = D["judge_label"].astype(str).str.strip().str.lower().eq("direct fix")

n, fixes = len(D), int(D.fix.sum())
rows = []
for name, keep in [("Linker alone (R1-R3)", pd.Series(True, index=D.index)),
                   ("+ Rule 4", D.r4),
                   ("+ LLM judge", D.judge)]:
    kept = int(keep.sum()); tp = int((keep & D.fix).sum())
    p = tp / kept if kept else 0; r = tp / fixes if fixes else 0
    f1 = 2 * p * r / (p + r) if p + r else 0
    rows.append([name, kept, f"{tp} / {fixes}", f"{p*100:.1f}%", ci(tp, kept), f"{r*100:.1f}%", ci(tp, fixes), f"{f1:.2f}"])

# Cohen's kappa: judge "Direct fix" vs my FIX label
a = D.judge; b = D.fix
po = (a == b).mean(); pe = a.mean() * b.mean() + (1 - a.mean()) * (1 - b.mean())
kappa = (po - pe) / (1 - pe)

T = pd.DataFrame(rows, columns=["Setting", "Pairs kept", "Fixes kept", "Precision", "Precision 95% CI",
                                "Recall", "Recall 95% CI", "F1"])
pd.set_option("display.width", 200)
print("=" * 100)
print(f" RQ1.3 - same {n} pairs where Rule 4 and the LLM judge were both run - {fixes} real fixes (my labels)")
print("=" * 100)
print(T.to_string(index=False))
print("-" * 100)
print(f" Cohen's kappa (judge 'Direct fix' vs my FIX label): {kappa:.2f}")
print("=" * 100)

out = os.path.join(HERE, "RQ1.3_270_pairs.xlsx")
with pd.ExcelWriter(out) as w:
    T.to_excel(w, sheet_name="RQ1.3 summary", index=False)
    D[["test_id", "label", "R4_keeps", "judge_label"]].to_excel(w, sheet_name="270 pairs", index=False)
print("Saved", out)
