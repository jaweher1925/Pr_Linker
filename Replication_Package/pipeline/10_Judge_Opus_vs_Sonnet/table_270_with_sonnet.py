"""RQ1.3 table on the same 270 pairs, with the LLM judge run with Opus 4.8 AND Sonnet 5.5 (FREE - saved answers).
Ground truth = final labels (N004.1 is not a fix -> 10 real fixes). Sonnet refusals count as 'not Direct fix'."""
import json, os, pandas as pd
from scipy.stats import beta
from sklearn.metrics import cohen_kappa_score
HERE=os.path.dirname(os.path.abspath(__file__)); S4=os.path.dirname(HERE)
d=pd.read_csv(os.path.join(S4,'RQ1.3_Rule4_vs_LLM_judge_270_pairs.csv'),encoding='utf-8-sig')
d.loc[d.test_id=='N004.1','manual_label']='OTHER'
J={}
for f in ['6_Sample_50PRs/2_LLM_judge_Sonnet/output/judgments_50PRs_claude-sonnet-5-5_low.jsonl','8_Sample_50PRs_from150/2_LLM_judge_Sonnet/output/judgments_from150PRs_claude-sonnet-5-5_low.jsonl']:
    for ln in open(os.path.join(S4,f),encoding='utf-8'):
        x=json.loads(ln)
        if x.get('label')!='ERROR': J[x['pair_id']]=x['label']
y=d.manual_label.eq('FIX'); F=int(y.sum())
S={'Linker alone (R1-R3)':pd.Series(True,index=d.index),'+ Rule 4':d.R4_keeps.astype(str).eq('True'),
   '+ LLM judge (Opus 4.8)':d.judge_label.eq('Direct fix'),'+ LLM judge (Sonnet 5.5)':d.test_id.map(J).eq('Direct fix')}
def ci(k,n): return (beta.ppf(.025,k,n-k+1) if k else 0)*100,(beta.ppf(.975,k+1,n-k) if k<n else 1)*100
rows=[]
for name,k in S.items():
    tp=int((k&y).sum()); n=int(k.sum()); P=tp/n; R=tp/F; pl,ph=ci(tp,n); rl,rh=ci(tp,F)
    rows.append({'Setting':name,'Pairs kept':n,'Fixes kept':f'{tp} / {F}','Precision':f'{P:.1%}','Precision 95% CI':f'{pl:.1f}-{ph:.1f}%','Recall':f'{R:.1%}','Recall 95% CI':f'{rl:.1f}-{rh:.1f}%','F1':round(2*P*R/(P+R),2)})
T=pd.DataFrame(rows)
ref=sorted(set(d.test_id)-set(J))
line='='*100
print(line); print(f' RQ1.3 - same 270 pairs - {F} real fixes (final labels) - LLM judge with Opus 4.8 and Sonnet 5.5'); print(line)
print(T.to_string(index=False)); print('-'*100)
print(f" Cohen's kappa (judge 'Direct fix' vs my FIX label): Opus 4.8 = {cohen_kappa_score(y,S['+ LLM judge (Opus 4.8)']):.2f} | Sonnet 5.5 = {cohen_kappa_score(y,S['+ LLM judge (Sonnet 5.5)']):.2f}")
print(f" Sonnet 5.5 refused to answer {len(ref)} pairs (counted as not 'Direct fix'): {', '.join(ref)}")
print(line)
out=os.path.join(HERE,'RQ1.3_270_pairs_Opus_and_Sonnet.xlsx'); T.to_excel(out,index=False); print('Saved',out)
