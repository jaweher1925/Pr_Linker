"""Build one archive with the decision of every method on every labeled pair (FREE - saved results only).
R3 (linker), R4 (Rule 4), LLM judge Opus 4.8 (low), LLM judge Sonnet 5.5 (low), and the final manual labels.
Output: Results_archive_R3_R4_Opus_Sonnet.xlsx + the same tables as CSV, and consistency checks."""
import json, os, pandas as pd
from scipy.stats import beta
from sklearn.metrics import cohen_kappa_score
H=os.path.dirname(os.path.abspath(__file__)); S4=os.path.dirname(H)
J=lambda *p: os.path.join(S4,*p)
def jl(path):
    out={}; ref=set()
    for ln in open(path,encoding='utf-8'):
        x=json.loads(ln)
        if x.get('label')=='ERROR':
            if 'refusal' in str(x.get('rationale','')): ref.add(x['pair_id'])
        else: out[x['pair_id']]=x
    return out,ref
# ---- labels (final, after review) + R4, all 570 pairs
L50=pd.read_excel(J('5_Manual_check','50_PRs','labels_50PRs_120pairs.xlsx')); L50['sample']='Sample 1 (N001-N050, 50 PRs)'
L150=pd.read_excel(J('5_Manual_check','150_PRs','labels_150PRs_450pairs.xlsx')); L150['sample']='Sample 2 (T001-T150, 150 PRs)'
R50=pd.read_excel(J('6_Sample_50PRs','1_R4','output','R4_result_50PRs.xlsx'),'All pairs')
R150=pd.read_excel(J('7_Sample_150PRs','1_R4','output','R4_result_150PRs.xlsx'),'All pairs')
keep=['test_id','sample','ai_agent','ai_pr_url','ai_pr_title','followup_url','followup_title','followup_agent','followup_type','days_after','shared_files','final category','3_what_was_wrong (Q2)','4_how_it_was_fixed (Q3)']
A=pd.concat([L50[keep],L150[keep]],ignore_index=True)
R=pd.concat([R50,R150],ignore_index=True)[['test_id','R4_keeps','P_lines_deleted_by_Q','R4_status','example_lines']]
A=A.merge(R,on='test_id',how='left')
A['manual_label']=A['final category'].astype(str).str.upper().str.strip(); A['is_fix']=A.manual_label.eq('FIX')
A['R3_keeps']=True; A['R4_keeps']=A.R4_keeps.astype(str).eq('True')
num=A.test_id.str.extract(r'^T(\d+)')[0].astype(float)
A['in_270']=A.test_id.str.startswith('N')|(num<=50)
# ---- judges (270 pairs)
op={}; so={}; sref=set()
for f in [J('6_Sample_50PRs','2_LLM_judge_Opus','output','judgments_50PRs_claude-opus-4-8_low.jsonl'),J('8_Sample_50PRs_from150','2_LLM_judge_Opus','output','judgments_from150PRs_claude-opus-4-8_low.jsonl')]:
    o,_=jl(f); op.update(o)
for f in [J('6_Sample_50PRs','2_LLM_judge_Sonnet','output','judgments_50PRs_claude-sonnet-5-5_low.jsonl'),J('8_Sample_50PRs_from150','2_LLM_judge_Sonnet','output','judgments_from150PRs_claude-sonnet-5-5_low.jsonl')]:
    o,r=jl(f); so.update(o); sref|=r
A['opus_label']=A.test_id.map(lambda t: op[t]['label'] if t in op else None)
A['opus_rationale']=A.test_id.map(lambda t: op[t].get('rationale') if t in op else None)
A['sonnet_label']=A.test_id.map(lambda t: so[t]['label'] if t in so else ('Refused (no answer)' if t in sref else None))
A['sonnet_rationale']=A.test_id.map(lambda t: so[t].get('rationale') if t in so else None)
A['opus_keeps']=A.opus_label.eq('Direct fix'); A['sonnet_keeps']=A.sonnet_label.eq('Direct fix')
cols=['test_id','sample','in_270','ai_agent','ai_pr_title','ai_pr_url','followup_title','followup_url','followup_agent','followup_type','days_after','shared_files','manual_label','is_fix','R3_keeps','R4_keeps','P_lines_deleted_by_Q','R4_status','example_lines','opus_label','opus_keeps','sonnet_label','sonnet_keeps','3_what_was_wrong (Q2)','4_how_it_was_fixed (Q3)','opus_rationale','sonnet_rationale']
A=A[cols]
# ---- metrics
def ci(k,n): return (beta.ppf(.025,k,n-k+1) if k else 0)*100,(beta.ppf(.975,k+1,n-k) if k<n else 1)*100
def met(D,col,name,setname):
    y=D.is_fix; k=D[col]; tp=int((k&y).sum()); n=int(k.sum()); F=int(y.sum())
    P=tp/n if n else 0; Rr=tp/F if F else 0; pl,ph=ci(tp,n); rl,rh=ci(tp,F)
    return {'Pair set':setname,'Method':name,'Pairs':len(D),'Real fixes':F,'Pairs kept':n,'Fixes kept (TP)':tp,'Non-fixes kept (FP)':n-tp,'Fixes missed (FN)':F-tp,'Non-fixes dropped (TN)':len(D)-n-(F-tp),
            'Precision':round(100*P,1),'Precision 95% CI':f'{pl:.1f}-{ph:.1f}','Recall':round(100*Rr,1),'Recall 95% CI':f'{rl:.1f}-{rh:.1f}','F1':round(2*P*Rr/(P+Rr),2) if P+Rr else 0}
T=A[A.in_270]; M=[]
for col,name in [('R3_keeps','R3 (linker alone)'),('R4_keeps','R3 + Rule 4'),('opus_keeps','R3 + LLM judge Opus 4.8'),('sonnet_keeps','R3 + LLM judge Sonnet 5.5')]: M.append(met(T,col,name,'270 pairs (100 agent PRs)'))
for col,name in [('R3_keeps','R3 (linker alone)'),('R4_keeps','R3 + Rule 4')]: M.append(met(A,col,name,'570 pairs (200 agent PRs)'))
for s_ in A['sample'].unique():
    D=A[A['sample']==s_]
    for col,name in [('R3_keeps','R3 (linker alone)'),('R4_keeps','R3 + Rule 4')]: M.append(met(D,col,name,s_))
M=pd.DataFrame(M)
# ---- consistency checks
C=[]
def chk(what,val,exp): C.append({'Check':what,'Value':val,'Expected':exp,'OK':'yes' if val==exp else 'NO'})
chk('Labeled pairs',len(A),570); chk('Agent PRs',A.ai_pr_url.nunique(),200)
chk('Pairs in sample 1',int((A['sample'].str.startswith('Sample 1')).sum()),120); chk('Pairs in sample 2',int((A['sample'].str.startswith('Sample 2')).sum()),450)
chk('Real fixes (570)',int(A.is_fix.sum()),20); chk('Real fixes (270)',int(T.is_fix.sum()),10)
chk('Pairs in the 270 set',len(T),270); chk('Agent PRs in the 270 set',T.ai_pr_url.nunique(),100)
chk('FIX + REFACTOR + FEATURE + OTHER = 570',int(A.manual_label.isin(['FIX','REFACTOR','FEATURE','OTHER']).sum()),570)
chk('Pairs kept by Rule 4 (570)',int(A.R4_keeps.sum()),133); chk('Fixes kept by Rule 4 (570)',int((A.R4_keeps&A.is_fix).sum()),18)
chk('Pairs kept by Rule 4 (270)',int(T.R4_keeps.sum()),67); chk('Fixes kept by Rule 4 (270)',int((T.R4_keeps&T.is_fix).sum()),9)
chk('Pairs with an Opus label (270)',int(T.opus_label.notna().sum()),270); chk('Opus Direct fix',int(T.opus_keeps.sum()),17); chk('Opus fixes kept',int((T.opus_keeps&T.is_fix).sum()),9)
chk('Pairs with a Sonnet answer or refusal (270)',int(T.sonnet_label.notna().sum()),270); chk('Sonnet refusals',int(T.sonnet_label.eq('Refused (no answer)').sum()),6)
chk('Sonnet Direct fix',int(T.sonnet_keeps.sum()),13); chk('Sonnet fixes kept',int((T.sonnet_keeps&T.is_fix).sum()),10)
chk('TP+FP+FN+TN = 270 for every method (270 set)',int(M[M['Pair set'].str.startswith('270')][['Fixes kept (TP)','Non-fixes kept (FP)','Fixes missed (FN)','Non-fixes dropped (TN)']].sum(axis=1).eq(270).all()),1)
lab=pd.crosstab(A['sample'],A.manual_label,margins=True,margins_name='Total')
C=pd.DataFrame(C)
K=pd.DataFrame([{'Agreement':"Opus vs Sonnet, same decision (Direct fix or not)",'Value':f"{(T.opus_keeps==T.sonnet_keeps).mean():.1%}"},
 {'Agreement':"kappa Opus vs Sonnet (Direct fix or not)",'Value':round(cohen_kappa_score(T.opus_keeps,T.sonnet_keeps),2)},
 {'Agreement':"kappa Opus vs manual labels",'Value':round(cohen_kappa_score(T.is_fix,T.opus_keeps),2)},
 {'Agreement':"kappa Sonnet vs manual labels",'Value':round(cohen_kappa_score(T.is_fix,T.sonnet_keeps),2)}])
out=os.path.join(H,'Results_archive_R3_R4_Opus_Sonnet.xlsx')
with pd.ExcelWriter(out) as w:
    pd.DataFrame({'README':[
     'One row per labeled pair (570 pairs, 200 agent PRs). Labels = final manual labels after review (20 fixes; N004.1 and T125.2 are OTHER).',
     'R3_keeps: every pair passed the linker (R1-R3). R4_keeps: Rule 4 decision (run_r4.py). opus_/sonnet_: LLM judge with the original study prompt, effort low; only on the 270 pairs (in_270 = True).',
     'Sonnet refused 6 pairs (no answer): counted as not Direct fix.',
     'Sources: 5_Manual_check label files; 6_Sample_50PRs and 7_Sample_150PRs 1_R4 outputs; 2_LLM_judge_Opus and 2_LLM_judge_Sonnet jsonl answers.',
     'Rebuild at any time with RUN_build_archive.bat (free, no API call).']}).to_excel(w,sheet_name='README',index=False)
    M.to_excel(w,sheet_name='1 Metrics',index=False); C.to_excel(w,sheet_name='2 Consistency checks',index=False)
    lab.to_excel(w,sheet_name='3 Labels per sample'); K.to_excel(w,sheet_name='4 Agreement',index=False)
    A.to_excel(w,sheet_name='5 All 570 pairs',index=False); T.to_excel(w,sheet_name='6 The 270 pairs',index=False)
    A[A.is_fix].to_excel(w,sheet_name='7 The 20 fixes',index=False)
A.to_csv(os.path.join(H,'all_570_pairs_R3_R4_Opus_Sonnet.csv'),index=False,encoding='utf-8-sig')
M.to_csv(os.path.join(H,'metrics.csv'),index=False,encoding='utf-8-sig')
print(M[['Pair set','Method','Pairs kept','Fixes kept (TP)','Non-fixes kept (FP)','Fixes missed (FN)','Precision','Recall','F1']].to_string(index=False)); print(C.to_string(index=False)); print(lab); print(K.to_string(index=False)); print('saved',out)
