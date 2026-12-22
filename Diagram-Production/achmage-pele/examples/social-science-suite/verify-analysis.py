from pathlib import Path
import sys,subprocess,json,math,argparse,shutil
P=Path(__file__).parent;sys.path.insert(0,str(P/'tools'/'scientific-deps'))
from detail_contract import validate_details
parser=argparse.ArgumentParser()
parser.add_argument('--rscript',default=shutil.which('Rscript'))
parser.add_argument('--contract-only',action='store_true')
args=parser.parse_args()
A=json.loads((P/'output'/'analyses.json').read_text(encoding='utf-8'))
contract=validate_details(A)
if args.contract_only:
 print(json.dumps({'semanticContract':contract,'scope':'No statistical recomputation'}));sys.exit(0)
if not args.rscript:parser.error('Rscript is required for independent numerical verification; pass --rscript ABS/Rscript')
import numpy as np
import pandas as pd
A=json.loads((P/'output'/'analyses.json').read_text(encoding='utf-8'))
pd.read_csv(P/'raw'/'anes96.csv').drop(columns=['age_band']).to_csv(P/'raw'/'anes96-R.csv',index=False,encoding='ascii')
subprocess.run([args.rscript,'--vanilla','--encoding=UTF-8','verify-base-R.R','.'],cwd=P,check=True)
R=dict(pd.read_csv(P/'base-R-results.csv').values);V={v['id']:v for f in A['families'] for v in f['variants']};out=[]
def eq(k,actual,tol=1e-8):
 expected=float(R[k]);passed=bool(math.isclose(float(actual),expected,rel_tol=tol,abs_tol=0 if 0<abs(expected)<1e-50 else tol));out.append({'check':k,'python':actual,'R':expected,'tolerance':tol,'pass':passed})
eq('chi3.stat',V['chi3']['stat']);eq('chi3.p',V['chi3']['p'])
for vid in ['welch','paired']:
 eq(vid+'.t',V[vid]['stat']);eq(vid+'.lo',V[vid]['ci'][0]);eq(vid+'.hi',V[vid]['ci'][1])
eq('welch.df',V['welch']['df'])
x=next(x for x in V['pearson']['pairs'] if x['i']==0 and x['j']==1);eq('pearson.r',x['r']);eq('pearson.lo',x['ci'][0]);eq('pearson.hi',x['ci'][1])
co=lambda id:next(x for x in V[id]['coef'] if x['term']=='age10')
eq('reg.age',co('reg-ols')['b']);eq('reg.se',co('reg-ols')['se']);eq('reg.hc3se',co('reg-hc3')['se']);eq('reg.r2',V['reg-ols']['r2'])
eq('anova.welchF',V['anova-welch']['F']);eq('anova.df2',V['anova-welch']['df'][1]);eq('anova.p',V['anova-welch']['p']);eq('anova.classicF',V['anova-classic']['F'])
for rob in ['classic','hc3']:
 for i,t in enumerate(V['two-'+rob]['terms']):eq('two.'+rob+'.'+str(i+1),t['F'])
eq('mod.interaction',V['mod-classic']['interaction']['value'])
# CI width is checked through an independent t critical, not equated to SE.
from scipy import stats
for rob in ['classic','hc3']:
 n=944;df=n-7;actual=(V['mod-'+rob]['interaction']['ci'][1]-V['mod-'+rob]['interaction']['value'])/stats.t.ppf(.975,df)
 eq('mod.'+('hc3SE' if rob=='hc3' else 'classicSE'),actual)
for f in A['families']:
 assert len(f['variants'])==2
 for v in f['variants']:
  assert v['key'] in A['details']
validate_details(A)
for v in [V['chi3'],V['chi7']]:
 for c in v['cells']:
  assert math.isclose(c['expected'],sum(x['obs'] for x in v['cells'] if x['i']==c['i'])*sum(x['obs'] for x in v['cells'] if x['j']==c['j'])/v['n'])
 assert sum(c['obs'] for c in v['cells'])==v['n']
out.extend(A['referenceChecks'])
(P/'statistical-verification.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'independentR':len(R),'checks':len(out),'failed':[x for x in out if not x['pass']]}))
assert all(x['pass'] for x in out)
