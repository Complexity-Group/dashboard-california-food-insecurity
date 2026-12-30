"""Official county unemployment (LAUS, not seasonally adjusted) published by California EDD on data.ca.gov.
usage: python -I 12_official_unemployment.py RAW DATA"""
import sys,os,subprocess,numpy as np,pandas as pd
RAW,D=sys.argv[1:3]; p=f'{RAW}/laus/edd_monthly.csv'; os.makedirs(f'{RAW}/laus',exist_ok=True)
if not os.path.exists(p): subprocess.run(['curl','-sfL','-m','300','-o',p,'https://data.ca.gov/datastore/dump/b4bc4656-7866-420f-8d87-4eda4c9996ed'],check=True)
d=pd.read_csv(p); d.columns=[c.strip() for c in d.columns]; d=d[(d['seasonally_adjusted_y_n_']=='N')&d['Area Type'].isin(['State','County'])]
d['month']=d.Month.map({m:i+1 for i,m in enumerate('January February March April May June July August September October November December'.split())})
d=d.rename(columns={'Year':'year','Labor Force':'lf','Unemployment':'u','Area Name':'area'}); d['area']=d.area.str.strip()
nm=pd.read_csv(f'{D}/rent_burden_all.csv',dtype={'geoid':str}); nm=nm[nm.level=='county'].dropna(subset='name').drop_duplicates('geoid'); g=dict(zip(nm.name.str.replace(', California',''),nm.geoid)); g['California']='06'
d['geoid']=d.area.map(g); assert d.geoid.notna().all(),d[d.geoid.isna()].area.unique(); assert not d.duplicated(['geoid','year','month']).any()
d=d[d.year>=1990][['geoid','area','year','month','lf','u']].sort_values(['geoid','year','month']); d.to_csv(f'{D}/unemployment_official_monthly.csv',index=False)
n=d.groupby(['geoid','year']).size().unstack(0); print('months per year not 12:',{y:sorted(set(r)) for y,r in n.iterrows() if set(r)!={12}},'areas',d.geoid.nunique())
def agg(x,yr,name):
    a=x.groupby(['geoid','area',yr]).agg(u=('u','sum'),lf=('lf','sum'),months=('u','size')).reset_index().rename(columns={yr:'year'}); a['value']=100*a.u/a.lf; a['labor_force']=a.lf/a.months; a=a.drop(columns=['u','lf']); a.round(4).to_csv(f'{D}/{name}.csv',index=False); return a
a=agg(d,'year','unemployment_official_annual'); d['yn']=d.year+(d.month==12); b=agg(d[d.yn>1990],'yn','unemployment_official_to_nov')
s=a[a.geoid=='06'].set_index('year').value; print(s.round(1).to_dict()); print('12 months to Nov',b[b.geoid=='06'].set_index('year').value.tail(5).round(2).to_dict())
c=pd.read_csv(f'{D}/unemployment_all.csv',dtype={'geoid':str}); c=c[c.span==1]; m=c.merge(a,on=['geoid','year']); q=m[m.level=='state'].set_index('year'); print('survey minus official',(q.value_x-q.value_y).round(1).to_dict())
for t,y0,y1 in((a,2019,2025),(a,2022,2025),(b,2025,2026),(b,2019,2026)):
    z=t.pivot(index='geoid',columns='year',values='value').drop('06'); x=(z[y1]-z[y0]); print(y0,y1,'worse',(x>=.5).sum(),'better',(x<=-.5).sum(),'median',x.median().round(2),'CA',(t[(t.geoid=='06')].set_index('year').value[y1]-t[(t.geoid=='06')].set_index('year').value[y0]).round(2))
