"""usage: 14_status_official.py DATA OUT   labels for past change (size only, no survey error) and ranges from the 12 months to Nov 2026"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,pandas as pd,model3 as M,arviz as az
D,OUT=sys.argv[1:3]; r=lambda n:pd.read_csv(f'{D}/{n}.csv',dtype={'geoid':str}); a,b,m=r('unemployment_official_annual'),r('unemployment_official_to_nov'),r('unemployment_official_monthly')
P=lambda t,v:t.pivot(index='year',columns='geoid',values=v); B=P(b,'value'); A=P(a,'value'); Y=B.drop(columns='06'); w=P(b,'labor_force').drop(columns='06').loc[2026].to_numpy(); w=w/w.sum()
id_,f=M.fit(Y,3,draws=2000,tune=1500,cores=4); s=az.summary(id_,round_to=4); print('div',int(id_.sample_stats.diverging.sum()),'rhat',s.r_hat.max(),'ess',s.ess_bulk.min()); print(s.loc[['phi','s_shared','nu','lm','lt']].iloc[:,:4])
nm=a.drop_duplicates('geoid').set_index('geoid').area; F={'06':np.einsum('c,chs->hs',w,f),**{g:f[i] for i,g in enumerate(Y)}}; o=[]
lab=lambda x:'worsened' if x>=.5 else 'improved' if x<=-.5 else 'little change'
for g in ['06']+list(Y):
    R=dict(factor='unemployment (official)',area=nm[g].replace(' County',''),level_2019=A[g][2019],level_2025=A[g][2025],level_to_nov_2026=B[g][2026])
    for n,x in(('2019_to_2025',A[g][2025]-A[g][2019]),('2022_to_2025',A[g][2025]-A[g][2022]),('last_12_months',B[g][2026]-B[g][2025])): R['change_'+n]=x; R['label_'+n]=lab(x)
    for h in(1,3): R[f'to_nov_{2026+h}_lo'],R[f'to_nov_{2026+h}_hi']=np.quantile(F[g][h],[.05,.95])
    R['p_worse_next_12_months']=(F[g][1]>F[g][0]).mean(); o.append(R)
o=pd.DataFrame(o).round(2); o.to_csv(f'{OUT}/status_unemployment_official.csv',index=False); print(o.iloc[0].to_string()); c=o[1:]
for k in('2019_to_2025','2022_to_2025','last_12_months'): print(k,c['label_'+k].value_counts().to_dict(),c[c['label_'+k]=='improved'].area.tolist(),c[c['label_'+k]=='little change'].area.tolist()[:9])
S=pd.read_csv(f'{OUT}/status_unemployment.csv').set_index('area'); print('same 2019 label as survey',(S.loc[c.area,'label_since_2019'].replace('unclear','little change').to_numpy()==c['label_2019_to_2025'].to_numpy()).sum()); print('p>=.8 or <=.2 next yr',((c.p_worse_next_12_months>=.8)|(c.p_worse_next_12_months<=.2)).sum())
