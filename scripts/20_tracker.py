"""One row per county and factor status. usage: python -I 20_tracker.py DATA OUT"""
import sys,json,numpy as np,pandas as pd
D,OUT=sys.argv[1:3]; r=lambda f:pd.read_csv(f'{OUT}/{f}.csv').set_index('area'); rb,pv,un,cf,fa=r('status_rent_burden'),r('status_poverty'),r('status_unemployment_official'),r('status_calfresh'),r('food_affordability'); o=[]
for a in ['California']+sorted(x for x in rb.index if x!='California'):
    c=cf.loc[a]; f=fa.loc[a] if a in fa.index else None; lab=c.get('reach_label_since_2019'); l24=c.get('reach_label_since_2024'); M={'rose':'improved','fell':'worsened','unclear':'unclear'}
    R=dict(area=a,small_county_low_detail=rb.loc[a,'detail']!='yearly data')
    for k,t in(('rent_burden',rb),('poverty',pv)): R[k+'_2025']=t.loc[a,'level_2025']; R[k+'_change_since_2019']=t.loc[a,'change_since_2019']; R[k]=t.loc[a,'label_since_2019']
    u=un.loc[a]; R.update(unemployment_2025=round(u.level_2025,1),unemployment_change_since_2019=round(u.change_2019_to_2025,1),unemployment={'little change':'unclear'}.get(u.label_2019_to_2025,u.label_2019_to_2025),unemployment_to_nov_2026=round(u.level_to_nov_2026,1))
    R.update(calfresh_per_100_low_income_2025=c.per_100_low_income_2025,calfresh_reach_change_since_2019=round(c.per_100_low_income_2025-c.per_100_low_income_2019,1),calfresh_reach=M.get(lab,'no data'),calfresh_people_change_12_months_pct=c.pct_change_last_12_months)
    R.update(food_cost_vs_income_change_pct=None if f is None else round(f.burden_change,1),food_affordability='no data' if f is None else f.label,food_price_source=None if f is None else ('own metro area' if f.local_price=='yes' else 'West region average'))
    K=['rent_burden','poverty','unemployment','calfresh_reach','food_affordability']; R['factors_worsened']=sum(R[k]=='worsened' for k in K); R['factors_improved']=sum(R[k]=='improved' for k in K); R['factors_with_data']=sum(R[k]!='no data' for k in K); o.append(R)
o=pd.DataFrame(o); o.to_csv(f'{OUT}/county_tracker.csv',index=False); c=o[1:]; print(o.iloc[0].to_string())
for k in K: print(k,c[k].value_counts().to_dict())
q=c[c.factors_with_data==5]; print(len(q),'most worsened',q[q.factors_worsened>=4].area.tolist(),q.factors_worsened.value_counts().to_dict(), 'any missing',c[c.isna().any(axis=1)].shape)
json.dump(json.loads(o.to_json(orient='records')),open(f'{OUT}/tracker.json','w'))
