"""Monthly county CalFresh persons and households (CDSS dashboard raw data) and low-income residents (ACS C17002).
usage: python -I 15_calfresh_build.py RAW DATA"""
import sys,os,re,subprocess,zipfile,csv,numpy as np,pandas as pd
RAW,D=sys.argv[1:3]; p=f'{RAW}/calfresh/master.xlsx'; os.makedirs(f'{RAW}/calfresh',exist_ok=True); S='https://www.cdss.ca.gov/Portals/9/Additional-Resources/Research-and-Data/DSSDS'
if not os.path.exists(p): subprocess.run(['curl','-sfL','-m','200','-o',p,f'{S}/Master%20data%20PUBLIC%20ACCESSIBLE.xlsx'],check=True)
m=pd.read_excel(p,sheet_name='Monthly',header=1,usecols=['County','FIPS','Date','CalFresh Households','CalFresh Persons']); m.columns=['county','fips','date','households','persons']; m=m.dropna(subset=['county','date'])
m['geoid']=np.where(m.county.str.strip()=='Statewide','06',m.fips.astype(str).str[-5:]); m['date']=pd.to_datetime(m.date)
for c in('households','persons'): m[c]=pd.to_numeric(m[c],errors='coerce')
m.loc[m.persons<=0,['persons','households']]=np.nan; print('not reported (shown as 0):',m[m.persons.isna()&(m.date<='2026-10-01')][['county','date']].astype(str).values.tolist()); m=m.dropna(subset=['persons']); assert not m.duplicated(['geoid','date']).any(); m[['geoid','county','date','households','persons']].to_csv(f'{D}/calfresh_monthly.csv',index=False)
P=m.pivot(index='date',columns='geoid',values='persons'); print('months',len(P),P.index.min().date(),P.index.max().date(),'missing cells',int(P.isna().sum().sum()),'counties',P.shape[1]-1); print('max gap county sum vs statewide %',(100*(P.drop(columns='06').sum(axis=1)/P['06']-1)).abs().max().round(3))
# low-income residents: below 200% of the poverty level = C17002 cells 2-7 of 8
B='https://www2.census.gov/programs-surveys/acs/summary_file'
def get(u,f):
    q=f'{RAW}/{f}'
    if not(os.path.exists(q) and os.path.getsize(q)): subprocess.run(['curl','-sf','--retry','3','-m','300','-o',q,f'{B}/{u}'],check=True)
def geo(path):
    r={}
    for l in open(path,encoding='latin-1'):
        g=re.search(r'(04000US06|05000US06\d{3})\s',l)
        if g and l[8:11] in('040','050') and l[11:13]=='00': r[l[13:20]]=g.group(1).split('US')[1]
    return r
R=[]
def add(y,sp,g,e,mo):
    if np.isnan(e).any(): return
    mo=np.where(np.isnan(mo)|(mo<0),0,mo); R.append((g,y,sp,e[1:7].sum(),min(np.sqrt((mo[1:7]**2).sum()),np.hypot(mo[0],mo[7]) if mo[7]>0 else 9e9),e[0]))
def seq(y,five):
    for f in csv.reader(open(f'{RAW}/lk{"5_" if five else ""}{y}.txt',encoding='latin-1')):
        if f[1].strip()=='C17002': s,pos=int(f[2]),int(f[4]); break
    f=f's{"5" if five else ""}_{y}_{s}_ca.zip'; get(f'{y}/data/5_year_seq_by_state/California/All_Geographies_Not_Tracts_Block_Groups/{y}5ca{s:04}000.zip' if five else f'{y}/data/1_year_seq_by_state/California/{y}1ca{s:04}000.zip',f)
    G=geo(f'{RAW}/geo{"5" if five else ""}_{y}_ca.txt'); z=zipfile.ZipFile(f'{RAW}/{f}'); o={}
    for k in 'em':
        n=[x for x in z.namelist() if re.search(rf'(^|/){k}\d',x)][0]
        for l in z.read(n).decode('latin-1').splitlines():
            c=l.split(',')
            if c[5] in G: o.setdefault(G[c[5]],{})[k]=np.array([float(x) if x.strip() not in('','.') else np.nan for x in c[pos-1:pos+7]])
    for g,v in o.items(): add(y,5 if five else 1,g,v['e'],v['m'])
def tab(y,five):
    a='5' if five else '1'; f=f't{a}_{y}_C17002.dat'; get(f'{y}/table-based-SF/data/{a}YRData/acsdt{a}y{y}-c17002.dat',f); d=pd.read_csv(f'{RAW}/{f}',sep='|',dtype={'GEO_ID':str}); d=d[d.GEO_ID.str.match(r'^(0400000US06|0500000US06\d{3})$')]
    for _,r in d.iterrows(): add(y,int(a),r.GEO_ID.split('US')[1],r[[f'C17002_E{i:03}' for i in range(1,9)]].to_numpy(float),r[[f'C17002_M{i:03}' for i in range(1,9)]].to_numpy(float))
for y in range(2014,2020): seq(y,False)
for y in range(2021,2026): tab(y,False)
seq(2019,True); tab(2024,True)
L=pd.DataFrame(R,columns='geoid year span low_income moe population'.split()); L.to_csv(f'{D}/low_income_residents.csv',index=False)
a=m.assign(year=m.date.dt.year).groupby(['geoid','county','year']).agg(persons=('persons','mean'),months=('persons','size')).reset_index(); x=a.merge(L[L.span==1],on=['geoid','year']); x['per100']=100*x.persons/x.low_income; x['per100_moe']=x.per100*x.moe/x.low_income; x.round(3).to_csv(f'{D}/calfresh_reach.csv',index=False)
pri=pd.read_excel(p,sheet_name='PRI',header=1).iloc[:,[0,1,5,9]]; pri.columns=['c','f','year','pri']; pri['geoid']=np.where(pri.c.str.strip()=='Statewide','06',pri.f.astype(str).str[-5:]); x=x.merge(pri[['geoid','year','pri']],on=['geoid','year'],how='left')
print(x[x.geoid=='06'][['year','persons','low_income','per100','per100_moe','pri']].round(2).to_string()); q=x[(x.geoid!='06')&x.pri.notna()]; print('county corr with state PRI',q[['per100','pri']].astype(float).corr().iloc[0,1].round(2))
s=P['06']; print('peak',s.idxmax().date(),s.max(),'latest',s.iloc[-1],round(100*(s.iloc[-1]/s.max()-1),1)); print((100*s.pct_change()).tail(24).round(2).to_string()); h=m[m.geoid=='06'].set_index('date').households; print('FY25-26 avg households',h['2025-07':'2026-06'].mean().round(),'FY26-27 to date',h['2026-07':].mean().round())
c=P.drop(columns='06'); d=100*np.log(c).diff(); print('largest monthly county jumps'); z=d.stack(); print(z[z.abs()>12].round(1).to_string()[:2500]); print('avg by calendar month',(100*np.log(s).diff()).drop(s.index[(s.index>='2020-03')&(s.index<='2020-08')]).groupby(lambda t:t.month).mean().round(2).to_dict())
