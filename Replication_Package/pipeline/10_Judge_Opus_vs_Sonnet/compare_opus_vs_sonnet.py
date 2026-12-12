"""Compare the LLM judge with Opus 4.8 (low) and Sonnet 5.5 (low) on the same 270 pairs.
Same prompt, same input; only the model changes. All 270 pairs are compared.
For the comparison with my labels, the final labels are used (N004.1 is no longer a fix -> 10 fixes).
Output: Opus_vs_Sonnet_270_pairs.xlsx"""
import json, os, pandas as pd
from sklearn.metrics import cohen_kappa_score
from scipy.stats import beta
HERE=os.path.dirname(os.path.abspath(__file__)); S4=os.path.dirname(HERE)
d=pd.read_csv(os.path.join(S4,'RQ1.3_Rule4_vs_LLM_judge_270_pairs.csv'),encoding='utf-8-sig')
d=d.copy(); d.loc[d.test_id=='N004.1','manual_label']='OTHER'   # removed from the fixes after review
REF=set()
def load(path):
    out={}
    for ln in open(path,encoding='utf-8'):
        x=json.loads(ln)
        if x.get('label')!='ERROR': out[x['pair_id']]=x
        elif 'refusal' in str(x.get('rationale','')): REF.add(x['pair_id'])
    return out
J={}
for f in ['6_Sample_50PRs/2_LLM_judge_Sonnet/output/judgments_50PRs_claude-sonnet-5-5_low.jsonl','8_Sample_50PRs_from150/2_LLM_judge_Sonnet/output/judgments_from150PRs_claude-sonnet-5-5_low.jsonl']:
    p=os.path.join(S4,f)
    if os.path.exists(p): J.update(load(p))
d['opus']=d.judge_label
d['sonnet']=d.test_id.map(lambda t:J.get(t,{}).get('label'))
d['sonnet_rationale']=d.test_id.map(lambda t:J.get(t,{}).get('rationale'))
d.loc[d.sonnet.isna()&d.test_id.isin(REF),'sonnet']='Refused (no answer)'
miss=d.sonnet.isna().sum()
if miss: print(f'WARNING: {miss} pairs have no Sonnet answer yet - run RUN_1_Sonnet_judge_270_pairs.bat again')
d=d[d.sonnet.notna()]
print(f'Sonnet refused to answer {d.sonnet.eq("Refused (no answer)").sum()} pairs: {sorted(d.test_id[d.sonnet.eq("Refused (no answer)")])}')
L=['Direct fix','Related touch','Unrelated/mislabeled']
y=d.manual_label.eq('FIX')
def ci(k,n): return (beta.ppf(.025,k,n-k+1) if k else 0)*100,(beta.ppf(.975,k+1,n-k) if k<n else 1)*100
rows=[]
for m in ['opus','sonnet']:
    k=d[m].eq('Direct fix'); tp=int((k&y).sum()); n=int(k.sum()); fx=int(y.sum())
    P=tp/n if n else 0; R=tp/fx
    rows.append({'Judge':'Opus 4.8 (low)' if m=='opus' else 'Sonnet 5.5 (low)','Pairs':len(d),'Direct fix':n,'Real fixes kept':tp,'Fixes missed':fx-tp,'Non-fixes kept':n-tp,
      'Precision':f'{P:.1%} ({ci(tp,n)[0]:.1f}–{ci(tp,n)[1]:.1f})' if n else '–','Recall':f'{R:.1%} ({ci(tp,fx)[0]:.1f}–{ci(tp,fx)[1]:.1f})',
      'F1':round(2*P*R/(P+R),2) if P+R else 0,'Kappa vs my labels':round(cohen_kappa_score(y,k),2)})
S=pd.DataFrame(rows)
ans=d[d.sonnet!='Refused (no answer)']
agree3=(ans.opus==ans.sonnet).mean(); ob=d.opus.eq('Direct fix'); sb=d.sonnet.eq('Direct fix')
A=pd.DataFrame([{'Measure':'Pairs','Value':len(d)},{'Measure':'Sonnet refused to answer (counted as not Direct fix)','Value':int(d.sonnet.eq('Refused (no answer)').sum())},{'Measure':'Pairs answered by both','Value':len(ans)},
 {'Measure':'Same label (3 labels)','Value':f'{agree3:.1%}'},
 {'Measure':'Same decision (Direct fix or not)','Value':f'{(ob==sb).mean():.1%}'},
 {'Measure':'Kappa Opus vs Sonnet (Direct fix or not)','Value':round(cohen_kappa_score(ob,sb),2)},
 {'Measure':'Kappa Opus vs Sonnet (3 labels, answered pairs)','Value':round(cohen_kappa_score(ans.opus,ans.sonnet),2)},
 {'Measure':'Direct fix by both','Value':int((ob&sb).sum())},{'Measure':'Direct fix by Opus only','Value':int((ob&~sb).sum())},{'Measure':'Direct fix by Sonnet only','Value':int((~ob&sb).sum())}])
C=pd.crosstab(d.opus,d.sonnet,rownames=['Opus 4.8'],colnames=['Sonnet 5.5']).reindex(index=L,columns=L+['Refused (no answer)'],fill_value=0)
D=d[d.opus!=d.sonnet][['test_id','manual_label','opus','sonnet','ai_pr_url','followup_url','judge_rationale','sonnet_rationale']]
F=d[y][['test_id','opus','sonnet','ai_pr_url','followup_url']]
out=os.path.join(HERE,'Opus_vs_Sonnet_270_pairs.xlsx')
with pd.ExcelWriter(out) as w:
    S.to_excel(w,sheet_name='1 Summary vs my labels',index=False); A.to_excel(w,sheet_name='2 Opus vs Sonnet',index=False)
    C.to_excel(w,sheet_name='3 Label table'); F.to_excel(w,sheet_name='4 The real fixes',index=False); D.to_excel(w,sheet_name='5 Disagreements',index=False)
    d[['test_id','sample','manual_label','opus','sonnet','R4_keeps']].to_excel(w,sheet_name='6 All pairs',index=False)
print(S.to_string(index=False)); print(A.to_string(index=False)); print(C); print('saved',out)
