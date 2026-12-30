"""Download and build poverty (B17001) and unemployment (B23025; B23001 before 2011) county data.
usage: python -I 08_factors.py RAW DATA    Output columns match rent_burden_all.csv."""
import sys, os, re, zipfile, subprocess, importlib.util, csv
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
RAW,OUT=sys.argv[1:3]; B='https://www2.census.gov/programs-surveys/acs/summary_file'
def get(u,f):
    p=f'{RAW}/{f}'
    if not(os.path.exists(p) and os.path.getsize(p)): subprocess.run(['curl','-sf','--retry','3','-m','300','-o',p,f'{B}/{u}'],check=True)
def lookup(y,t,five=False):
    """sequence number and 1-based start column"""
    if y<2010 and not five:
        for d in pd.read_excel(f'{RAW}/lk{y}.xls',sheet_name=None,header=None).values():
            if not len(d): continue
            m=d[d[1].astype(str).str.strip()==t]
            if len(m): return int(m.iloc[0,2]),7   # every table used here before 2010 starts at column 7
    for f in csv.reader(open(f'{RAW}/lk{"5_" if five else ""}{y}.txt',encoding='latin-1')):
        if f[1].strip()==t: return int(f[2]),int(f[4])
def lab():
    r=[f for f in csv.reader(open(f'{RAW}/lk2019.txt',encoding='latin-1')) if f[1]=='B23001' and f[3].strip().isdigit()]
    return ([int(f[3]) for f in r if f[7].strip()=='Unemployed'],[int(f[3]) for f in r if f[7].strip()=='Employed'])
UN,EM=lab(); assert len(UN)==len(EM)==26,(len(UN),len(EM))
def urls(y,seq,five):
    if five: return [(f'{y}/data/5_year_seq_by_state/California/All_Geographies_Not_Tracts_Block_Groups/{y}5ca{seq:04}000.zip',f's5_{y}_{seq}_ca.zip','ca')]
    r=[]
    for L,U,l in(('California','CA','ca'),('UnitedStates','US','us')):
        d={2005:f'2005/data/{"0UnitedStates" if l=="us" else L}',2006:f'2006/data/{L}',2007:f'2007/data/1_year/{L}',2008:f'2008/data/1_year/{L}',2009:f'2009/data/1_year_seq_by_state/{U}'}.get(y,f'{y}/data/1_year_seq_by_state/{L}')
        r.append((f'{d}/'+(f'{l}000{seq:04}.2005-1yr.zip' if y==2005 else f'{y}1{l}{seq:04}000.zip'),f's_{y}_{seq}_{l}.zip',l))
    return r
def geo(path):
    r={}
    for line in open(path,encoding='latin-1'):
        m=re.search(r'(01000US|04000US\d\d|05000US\d{5})\s',line)
        if m and line[8:11] in('010','040','050') and line[11:13]=='00': r[line[13:20]]=m.group(1).split('US')[1] or 'US'
    return r
def readseq(f,g,pos,n):
    z=zipfile.ZipFile(f'{RAW}/{f}'); G=geo(f'{RAW}/{g}'); o={}
    for k in 'em':
        nm=[x for x in z.namelist() if re.search(rf'(^|/){k}\d|\d{{7}}{k}\.',x)]; assert len(nm)==1
        for line in z.read(nm[0]).decode('latin-1').splitlines():
            c=line.split(',')
            if c[5] in G: o.setdefault(G[c[5]],{})[k]=np.array([float(x) if x.strip() not in('','.') else np.nan for x in c[pos-1:pos-1+n]])
    return o
def prop(num,mn,den,md):
    p=num/den; q=mn**2-p**2*md**2; q=q if q>0 else mn**2+p**2*md**2
    return 100*p,100*np.sqrt(q)/den
clean=lambda m:np.where(np.isnan(m)|(m<0),0,m)
def rate(t,e,m):
    m=clean(m)
    if t=='B17001': return (*prop(e[1],m[1],e[0],m[0]),e[0])
    if t=='B23025': return (*prop(e[4],m[4],e[2],m[2]),e[2])
    u=[i-1 for i in UN]; a=u+[i-1 for i in EM]      # B23001: add cells; one zero-cell margin only (Census advice)
    def s(ix): nz=[i for i in ix if e[i]>0]; z=[m[i] for i in ix if e[i]==0]; return e[ix].sum(),np.sqrt((m[nz]**2).sum()+(max(z)**2 if z else 0))
    n,mn=s(u); d,md=s(a); return (*prop(n,mn,d,0),d)
def table(t,y,five):
    n={'B17001':59,'B23025':7,'B23001':173}[t]
    if y>=2021:
        sp='5' if five else '1'; f=f't{sp}_{y}_{t}.dat'; get(f'{y}/table-based-SF/data/{sp}YRData/acsdt{sp}y{y}-{t.lower()}.dat',f)
        keep=[]; 
        for ch in pd.read_csv(f'{RAW}/{f}',sep='|',dtype={'GEO_ID':str},chunksize=50000): keep.append(ch[ch.GEO_ID.str.match(r'^(0100000US|0400000US\d\d|0500000US06\d{3})$')])
        d=pd.concat(keep); return {(g.split('US')[1] or 'US'):(r[[f'{t}_E{i:03}' for i in range(1,n+1)]].to_numpy(float),r[[f'{t}_M{i:03}' for i in range(1,n+1)]].to_numpy(float)) for g,(_,r) in zip(d.GEO_ID,d.iterrows())}
    seq,pos=lookup(y,t,five); o={}
    for u,f,l in urls(y,seq,five):
        get(u,f); o.update({g:(v['e'],v['m']) for g,v in readseq(f,f'geo{"5" if five else ""}_{y}_{l}.txt',pos,n).items() if len(v)==2})
    return o
def job(a):
    name,t,y,five=a; r=[]
    for g,(e,m) in table(t,y,five).items():
        need=e[:2] if t=='B17001' else e
        if np.isnan(need).any(): continue
        v,mo,d=rate(t,e,m); r.append((name,t,g,y,5 if five else 1,v,mo,d))
    return r
J=[]
for y in list(range(2005,2020))+list(range(2021,2026)): J+=[('poverty','B17001',y,False),('unemployment','B23001' if y<2011 else 'B23025',y,False)]
for y in(2009,2014,2019,2024): J+=[('poverty','B17001',y,True),('unemployment','B23001' if y==2009 else 'B23025',y,True)]
J+=[('chk','B23001',2012,False),('chk','B23001',2019,False)]
with ThreadPoolExecutor(4) as ex: R=[x for r in ex.map(job,J) for x in r]
d=pd.DataFrame(R,columns='factor table geoid year span value moe households'.split()).drop_duplicates(['factor','geoid','year','span'])
nm=pd.read_csv(f'{OUT}/rent_burden_all.csv',dtype={'geoid':str}).dropna(subset='name').drop_duplicates('geoid').set_index('geoid').name
d['name']=d.geoid.map(nm); d['level']=np.where(d.geoid=='US','us',np.where(d.geoid.str.len()==2,'state','county')); d=d[(d.level!='county')|d.geoid.str.startswith('06')]
k=d[d.factor=='chk'].merge(d[d.factor=='unemployment'],on=['geoid','year','span']); k=k[k.level_x=='county']; K=(k.moe_y/k.moe_x).median()
print('B23001 vs B23025: max rate gap',abs(k.value_x-k.value_y).max().round(4),'margin ratio',round(K,3)); d.loc[(d.factor=='unemployment')&(d.table=='B23001'),'moe']*=K
for f in('poverty','unemployment'):
    x=d[d.factor==f].drop(columns=['factor']).sort_values(['level','geoid','span','year']).round(4); x.to_csv(f'{OUT}/{f}_all.csv',index=False)
    c=x[(x.level=='county')&(x.span==1)]; c.assign(county=c.name.str.replace(' County, California',''))[['county','year','value','moe','households']].to_csv(f'{OUT}/{f}_model_input.csv',index=False)
    ag=c.groupby('year').apply(lambda q:(q.value*q.households).sum()/q.households.sum()); s=x[(x.span==1)].pivot(index='year',columns='geoid',values='value')[['06','US']]; s['counties']=ag; s['moeCA']=x[(x.geoid=='06')&(x.span==1)].set_index('year').moe
    print(f,'median county moe',c.moe.median().round(2),c.groupby('year').size().unique(),'5yr n',x[(x.span==5)&(x.level=='county')].groupby('year').size().tolist()); print(s.round(2).to_string())
