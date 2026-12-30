"""usage: python -I 18_calfresh_status.py DATA OUT"""
import sys,numpy as np,pandas as pd
from math import erf
D,OUT=sys.argv[1:3]; m=pd.read_csv(f'{D}/calfresh_monthly.csv',dtype={'geoid':str},parse_dates=['date']); L=pd.read_csv(f'{D}/low_income_residents.csv',dtype={'geoid':str})
m=m[m.persons>0]; m=m[m.persons>0]; P=m.pivot(index='date',columns='geoid',values='persons'); nm=m.drop_duplicates('geoid').set_index('geoid').county.str.strip(); g=lambda s:P.loc[s+'-01']
A=P.drop(pd.Timestamp('2019-02-01')).groupby(lambda t:t.year).mean(); one=L[L.span==1].set_index(['geoid','year']); five=L[L.span==5].set_index(['geoid','year']); o=[]
for c in ['06']+sorted(x for x in P if x!='06'):
    R=dict(area='California' if c=='06' else nm[c],persons_oct_2026=g('2026-10')[c]); 
    for n,a in(('since_jun_2025','2025-06'),('last_12_months','2025-10'),('last_6_months','2026-04')): R['pct_change_'+n]=round(100*(g('2026-10')[c]/g(a)[c]-1),1)
    if (c,2019) in one.index and (c,2025) in one.index:
        r=[]; 
        for y in(2019,2024,2025): l=one.loc[(c,y)]; v=100*A.loc[y,c]/l.low_income; r.append((v,v*l.moe/l.low_income/1.645))
        R.update(per_100_low_income_2019=round(r[0][0],1),per_100_low_income_2024=round(r[1][0],1),per_100_low_income_2025=round(r[2][0],1))
        for k,b in(('2019',0),('2024',1)):
            d=r[2][0]-r[b][0]; z=d/np.hypot(r[2][1],r[b][1]); p=.5*(1+erf(z/2**.5)); R[f'reach_label_since_{k}']='rose' if p>=.8 and d>=2 else 'fell' if p<=.2 and d<=-2 else 'unclear'
    o.append(R)
o=pd.DataFrame(o); o.to_csv(f'{OUT}/status_calfresh.csv',index=False); print(o.iloc[0].to_string()); c=o[1:]
for k in('pct_change_since_jun_2025','pct_change_last_12_months'): print(k,'fell',(c[k]<0).sum(),'fell>=5%',(c[k]<=-5).sum(),'rose',c[c[k]>0].area.tolist()); print(c.nsmallest(6,k)[['area',k,'persons_oct_2026']].values.tolist()); print('large',c[c.persons_oct_2026>50000].nsmallest(6,k)[['area',k]].values.tolist())
for k in('2019','2024'): print(k,c['reach_label_since_'+k].value_counts().to_dict())
q=c.dropna(subset=['per_100_low_income_2025']); print('low',q.nsmallest(6,'per_100_low_income_2025')[['area','per_100_low_income_2025']].values.tolist(),'high',q.nlargest(4,'per_100_low_income_2025')[['area','per_100_low_income_2025']].values.tolist())
