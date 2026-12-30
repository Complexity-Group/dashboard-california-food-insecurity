"""Food-at-home prices (CPI) against the income of lower-income households (ACS B19080, top of the bottom fifth). usage: python -I 19_food_affordability.py RAW DATA OUT
Prices: average of September and November of each year. LA, Riverside and San Diego index values are typed from the BLS news releases of Dec 2019, Dec 2025 and Dec 2026; SF, West and US come from FRED (BLS series)."""
import sys,os,re,csv,zipfile,subprocess,numpy as np,pandas as pd
from math import erf
RAW,D,OUT=sys.argv[1:4]
m=lambda *a:tuple((x+y)/2 for x,y in a)   # average of September and November (October 2025 was never collected); one month alone is noisy
P={'Los Angeles area':m((256.546,257.137),(331.752,332.560),(341.150,347.455)),'Riverside area':m((101.440,101.386),(134.212,133.512),(139.192,137.622)),'San Diego area':m((230.653,232.641),(299.215,292.086),(303.048,306.481))}
for n,s in(('San Francisco area','CUURA422SAF11'),('West region','CUUR0400SAF11'),('United States','CUUR0000SAF11')):
    x=pd.read_csv(f'{RAW}/cpi/{s}.csv',index_col=0).iloc[:,0]; P[n]=tuple((float(x[f'{y}-09-01'])+float(x[f'{y}-11-01']))/2 for y in(2019,2025,2026))
p=pd.DataFrame(P,index=['fall_2019','fall_2025','fall_2026']).T; p['change_2019_2025']=100*(p.fall_2025/p.fall_2019-1); p['change_2019_2026']=100*(p.fall_2026/p.fall_2019-1); p['change_last_12_months']=100*(p.fall_2026/p.fall_2025-1); p=p.round(3); p.to_csv(f'{OUT}/food_prices_metro.csv'); print(p.round(1).to_string())
AREA={**{c:'Los Angeles area' for c in('06037','06059')},**{c:'Riverside area' for c in('06065','06071')},'06073':'San Diego area',**{c:'San Francisco area' for c in('06001','06013','06041','06075','06081')}}
B='https://www2.census.gov/programs-surveys/acs/summary_file'
def get(u,f):
    q=f'{RAW}/{f}'
    if not(os.path.exists(q) and os.path.getsize(q)): subprocess.run(['curl','-sf','--retry','3','-m','200','-o',q,f'{B}/{u}'],check=True)
r=[f for f in csv.reader(open(f'{RAW}/lk2019.txt',encoding='latin-1')) if f[1]=='B19080'][0]; s,pos=int(r[2]),int(r[4]); V={}
for l,L in(('ca','California'),('us','UnitedStates')):
    get(f'2019/data/1_year_seq_by_state/{L}/20191{l}{s:04}000.zip',f's_2019_{s}_{l}.zip'); G={}
    for x in open(f'{RAW}/geo_2019_{l}.txt',encoding='latin-1'):
        m=re.search(r'(01000US|04000US06|05000US06\d{3})\s',x)
        if m and x[8:11] in('010','040','050') and x[11:13]=='00': G[x[13:20]]=m.group(1).split('US')[1] or 'US'
    z=zipfile.ZipFile(f'{RAW}/s_2019_{s}_{l}.zip')
    for k in 'em':
        for x in z.read([n for n in z.namelist() if re.search(rf'(^|/){k}\d',n)][0]).decode('latin-1').splitlines():
            c=x.split(',')
            if c[5] in G and c[pos-1].strip() not in('','.'): V[(G[c[5]],2019,k)]=float(c[pos-1])
get('2025/table-based-SF/data/1YRData/acsdt1y2025-b19080.dat','t1_2025_B19080.dat'); d=pd.read_csv(f'{RAW}/t1_2025_B19080.dat',sep='|',dtype={'GEO_ID':str}); d=d[d.GEO_ID.str.match(r'^(0100000US|0400000US06|0500000US06\d{3})$')]
for _,x in d.iterrows():
    g=x.GEO_ID.split('US')[1] or 'US'; V[(g,2025,'e')]=x.B19080_E001; V[(g,2025,'m')]=x.B19080_M001
nm=pd.read_csv(f'{D}/rent_burden_all.csv',dtype={'geoid':str}).dropna(subset='name').drop_duplicates('geoid').set_index('geoid').name; o=[]
for g in sorted({k[0] for k in V}):
    if not all((g,y,k) in V for y in(2019,2025) for k in 'em'): continue
    a,b=V[(g,2019,'e')],V[(g,2025,'e')]; ra,rb=V[(g,2019,'m')]/a/1.645,V[(g,2025,'m')]/b/1.645; ar='United States' if g=='US' else AREA.get(g,'West region'); pr=P[ar][1]/P[ar][0]; q=pr/(b/a); se=np.hypot(ra,rb); pw=.5*(1+erf(np.log(q)/se/2**.5)); ch=100*(q-1)
    o.append(dict(geoid=g,area='United States' if g=='US' else nm[g].replace(' County, California',''),price_area=ar,local_price='yes' if g in AREA else 'no',income_2019=a,income_2025=b,income_change=100*(b/a-1),price_change=100*(pr-1),burden_change=ch,p_worse=pw,label='worsened' if pw>=.8 and ch>=2 else 'improved' if pw<=.2 and ch<=-2 else 'unclear'))
o=pd.DataFrame(o).round(2); o.to_csv(f'{OUT}/food_affordability.csv',index=False); print(o[o.geoid.isin(['06','US'])].T.to_string()); c=o[o.geoid.str.len()==5]; print(len(c),c.label.value_counts().to_dict(),'local',c[c.local_price=='yes'][['area','burden_change','label']].values.tolist()); print('worsened',c[c.label=='worsened'].area.tolist())
