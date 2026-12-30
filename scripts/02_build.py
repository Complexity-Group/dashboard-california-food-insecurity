"""Build tidy rent-burden CSVs from the raw Census summary files (ACS table B25070).

value  = 100 * renters paying >=30% of income / renters with a computable ratio
moe    = 90% margin of error, Census approximation for a derived proportion
Usage: python -I 02_build.py RAW_DIR OUT_DIR
"""
import sys, re, zipfile
import numpy as np, pandas as pd
RAW, OUT = sys.argv[1], sys.argv[2]
POS = {2005:85,2006:58,2007:47,2008:47,2009:58,2010:107,2011:107,2012:58}
def startpos(y, pre='lk'):
    if pre=='lk' and y in POS and y<2010: return POS[y]
    for line in open(f'{RAW}/{pre}{"" if pre=="lk" else "_"}{y}.txt', encoding='latin-1'):
        f=[x.strip() for x in line.replace('"','').split(',')]
        if f[1]=='B25070': return int(f[4])
def geo(path):
    r={}
    for line in open(path, encoding='latin-1'):
        # keep total-geography component (00) only
        m=re.search(r'(01000US|04000US\d\d|05000US\d{5})\s+(.*?)\s*$', line)
        if m and line[8:11] in('010','040','050') and line[11:13]=='00':
            r[line[13:20]]=(m.group(1),re.split(r'\s{3,}',m.group(2))[0])
    return r
def seq(zp, gp, pos):
    G=geo(gp); z=zipfile.ZipFile(zp); out={}
    for kind in 'em':
        n=[n for n in z.namelist() if re.search(rf'(^|/){kind}\d|\d{{7}}{kind}\.',n)]
        assert len(n)==1,(zp,n)
        for line in z.read(n[0]).decode('latin-1').splitlines():
            f=line.split(',')
            if f[5] in G:
                out.setdefault(f[5],{})[kind]=[float(x) if x.strip() not in('','.') else np.nan for x in f[pos-1:pos+10]]
    return [(G[k][0].replace('01000US','US')[-5:] if G[k][0].startswith('05') else ('US' if G[k][0]=='01000US' else G[k][0][-2:]),G[k][1],v['e'],v['m']) for k,v in out.items()]
def dat(p):
    d=pd.read_csv(p,sep='|',dtype={'GEO_ID':str}); d=d[d.GEO_ID.str.match(r'^(0100000US|0400000US\d\d|0500000US06\d{3})$')]
    return [((g.split('US')[1] or 'US'),None,[r[f'B25070_E{i:03}'] for i in range(1,12)],[r[f'B25070_M{i:03}'] for i in range(1,12)]) for g,r in zip(d.GEO_ID,d.to_dict('records'))]
def tidy(rows,year,span):
    o=[]
    for g,n,e,m in rows:
        e=np.array(e,float); m=np.array(m,float)
        if np.isnan(e).any() or e[0]<=0: continue
        assert abs(e[1:].sum()-e[0])<3,(year,g,e)
        m=np.where((m<0)|np.isnan(m),0,m)
        num,den=e[6:10].sum(),e[0]-e[10]; mn=np.sqrt((m[6:10]**2).sum()); md=np.hypot(m[0],m[10]); p=num/den
        q=mn**2-p**2*md**2; q=q if q>0 else mn**2+p**2*md**2
        o.append(dict(geoid=g,name=n,year=year,span=span,value=100*p,moe=100*np.sqrt(q)/den,households=den,severe=100*e[9]/den))
    return o
one=[]
for y in range(2005,2026):
    if y==2020: continue
    if y<2020:
        for s in('ca','us'): one+=tidy(seq(f'{RAW}/seq_{y}_{s}.zip',f'{RAW}/geo_{y}_{s}.txt',startpos(y)),y,1)
    else: one+=tidy(dat(f'{RAW}/t1_{y}.dat'),y,1)
five=[]
for y in(2009,2014,2019): five+=tidy(seq(f'{RAW}/seq5_{y}_ca.zip',f'{RAW}/geo5_{y}_ca.txt',startpos(y,'lk5')),y,5)
five+=tidy(dat(f'{RAW}/t5_2024.dat'),2024,5)
d=pd.DataFrame(one+five).drop_duplicates(['geoid','year','span'])
nm=d.dropna(subset='name').drop_duplicates('geoid',keep='last').set_index('geoid').name; d['name']=d.geoid.map(nm)
d['level']=d.geoid.map(lambda g:'us' if g=='US' else 'state' if len(g)==2 else 'county')
d=d[(d.level!='county')|d.geoid.str.startswith('06')]
d.sort_values(['level','geoid','span','year']).round(4).to_csv(f'{OUT}/rent_burden_all.csv',index=False)
c=d[(d.level=='county')&(d.span==1)]; 
c.assign(county=c.name.str.replace(' County, California',''))[['county','year','value','moe','households']].round(3).to_csv(f'{OUT}/rent_burden_model_input.csv',index=False)
print(c.groupby('year').size().to_dict()); print(c.groupby('geoid').size().value_counts())
print(d[(d.span==5)&(d.level=='county')].groupby('year').size())
s=d[(d.span==1)].copy(); st=s[s.geoid.isin(['06','US'])].pivot(index='year',columns='geoid',values=['value','moe']); 
agg=c.groupby('year').apply(lambda x:(x.value*x.households).sum()/x.households.sum()); st['ctysum']=agg
st['cov']=c.groupby('year').households.sum()/s[s.geoid=='06'].set_index('year').households
print(st.round(2)); print(c.moe.describe())
