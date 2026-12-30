"""Final fit on data to 2025, one factor per call. usage: 11_status.py FACTOR DATA OUT
Past change gets a label: probability >=80% AND average change at least MIN points. Future is a range only."""
import sys, os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd, arviz as az
F,D,OUT=sys.argv[1:4]; MIN={'rent_burden':1.0,'poverty':.5,'unemployment':.5}[F]
import model as M1, model2 as M2
M=M1 if F=='rent_burden' else M2
c,ca,us=M.load(f'{D}/{F}_all.csv'); r=M.fit(c,2025,5,seed=7,draws=1500 if F=='rent_burden' else 4000,tune=1000 if F=='rent_burden' else 1500,chains=4,cores=2)
v=['k','s_shared','phi','v_last','s_county','theta'] if M is M1 else ['k','s_shared','phi','v_last','s_county','eta']
s=az.summary(r['idata'],var_names=v,round_to=4); q=s[s.index.str.startswith(('eta','theta'))]; print('worst',s.r_hat.astype(float).idxmax(),'| path values: max rhat',q.r_hat.max(),'min ess',q.ess_bulk.min()); print(F,'div',int(r['idata'].sample_stats.diverging.sum()),'max rhat',s.r_hat.max(),'min ess',s.ess_bulk.min()); print(s.iloc[:4,:4].to_string())
w=c[(c.span==5)&(c.year==2024)].set_index('geoid').households.loc[r['ids']].to_numpy(); w=w/w.sum(); th=r['theta']; f=r['fut']; yr=set(c[(c.span==1)&(c.year==2025)].geoid); nm=c.dropna(subset='name').drop_duplicates('geoid').set_index('geoid').name.str.replace(' County, California','')
o=[]
def row(n,has,p,q):
    R=dict(factor=F,area=n,detail='yearly data' if has else 'low detail (5-year data only)',level_2025=round(p[20].mean(),1),level_lo=np.quantile(p[20],.05).round(1),level_hi=np.quantile(p[20],.95).round(1))
    for k,b in(('since_2022',17),('since_2019',14)):
        x=p[20]-p[b]; pr=(x>0).mean(); m=x.mean(); R[f'change_{k}']=m.round(1); R[f'p_worse_{k}']=pr.round(2); R[f'label_{k}']='worsened' if pr>=.8 and m>=MIN else 'improved' if pr<=.2 and m<=-MIN else 'unclear'
    for h in(1,3,5): R[f'{2025+h}_lo'],R[f'{2025+h}_hi']=np.quantile(q[h],[.05,.95]).round(1)
    o.append(R)
row('California',True,np.einsum('c,cts->ts',w,th),np.einsum('c,chs->hs',w,f))
for i,g in enumerate(r['ids']): row(nm[g],g in yr,th[i],f[i])
o=pd.DataFrame(o); o.to_csv(f'{OUT}/status_{F}.csv',index=False); print(o.iloc[0].to_dict())
for k in('since_2022','since_2019'): print(k,o[1:][f'label_{k}'].value_counts().to_dict(),'yearly-data counties',o[1:][o[1:].detail=='yearly data'][f'label_{k}'].value_counts().to_dict())
pub=ca[ca.span==1].set_index('year').value; S=np.einsum('c,cts->ts',w,th).mean(1); print('max gap to published state',max(abs(S[y-2005]-pub[y]) for y in pub.index).round(2)); u=us[us.span==1].set_index('year').value; print('US',u[2019],u[2022],u[2025]); print([(a,x) for a,x in zip(o.area,o.change_since_2019)][:0])
for k in('worsened','improved'): print(k,o[(o.label_since_2019==k)].area.tolist()[:45])
