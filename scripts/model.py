"""Rent burden model v1 (PyMC).

observed county estimate = true value + survey noise (known size, one calibration factor k)
true value = county level + shared California path + county-specific path
shared path  : yearly change = phi * last year's change + shock   (phi learned: momentum or none)
county path  : random walk, step size learned per county with pooling
ACS 5-year estimates (non-overlapping windows) inform counties without yearly data.
"""
import numpy as np, pandas as pd, pymc as pm, pytensor.tensor as pt
Y0=2005
def load(p):
    d=pd.read_csv(p,dtype={'geoid':str}); return d[d.level=='county'],d[d.geoid=='06'],d[d.geoid=='US']
def prep(c,T):
    """Data visible at the end of year T."""
    a=c[(c.span==1)&(c.year<=T)]; have=a.groupby('geoid').year.count(); full=have[have>=8].index
    a=a[a.geoid.isin(full)]; b=c[(c.span==5)&(c.year<=T)&~c.geoid.isin(full)]
    return a,b
def fit(c,T,H,shared=True,draws=1000,tune=1000,chains=4,seed=1,cores=4):
    ids=np.sort(c.geoid.unique()); ix={g:i for i,g in enumerate(ids)}; a,b=prep(c,T); n=T-Y0+1; C=len(ids)
    if not shared:                     # handoff-style model has no information on counties without yearly data
        pass
    with pm.Model() as m:
        k=pm.TruncatedNormal('k',.87,.04,lower=.5)
        mu=pm.Normal('mu',54,5); ta=pm.HalfNormal('tau_a',6); a0=pm.Normal('a0',0,1,shape=C)
        lm=pm.Normal('lm',np.log(.8),.6); lt=pm.HalfNormal('lt',.4); lz=pm.Normal('lz',0,1,shape=C); s=pm.Deterministic('s_county',pt.exp(lm+lt*lz))
        z=pm.Normal('z',0,1,shape=(C,n-1)); dev=pt.concatenate([pt.zeros((C,1)),pt.cumsum(z,axis=1)*s[:,None]],axis=1)
        if shared:
            sg=pm.HalfNormal('s_shared',1.5); phi=pm.TruncatedNormal('phi',.3,.3,lower=-.95,upper=.95); e=pm.Normal('e',0,1,shape=n-1)
            v=[e[0]*sg/pt.sqrt(1-phi**2)]
            for t in range(1,n-1): v.append(phi*v[-1]+sg*e[t])
            v=pt.stack(v); pm.Deterministic('v_last',v[-1]); path=pt.concatenate([[0.],pt.cumsum(v)])
            th=mu+ta*a0[:,None]+path[None,:]+dev
        else:                          # county random walk with drift, no shared shock
            dm=pm.Normal('dm',0,.5); dt=pm.HalfNormal('dt',.3); dr=pm.Deterministic('drift',dm+dt*pm.Normal('dz',0,1,shape=C))
            th=mu+ta*a0[:,None]+dr[:,None]*np.arange(n)[None,:]+dev
        th=pm.Deterministic('theta',th)
        i=a.geoid.map(ix).to_numpy(); t=(a.year-Y0).to_numpy()
        pm.Normal('y1',th[i,t],k*np.maximum(a.moe.to_numpy(),.3)/1.645,observed=a.value.to_numpy())
        if len(b):
            i5=b.geoid.map(ix).to_numpy(); t5=(b.year-Y0).to_numpy(); av=pt.stack([th[i5,t5-j] for j in range(5)]).mean(0)
            pm.Normal('y5',av,k*np.maximum(b.moe.to_numpy(),.3)/1.645,observed=b.value.to_numpy())
        idata=pm.sample(draws,tune=tune,chains=chains,cores=cores,nuts_sampler='nutpie',target_accept=.99,random_seed=seed,progressbar=False)
    P=idata['posterior'].to_dataset().stack(sample=('chain','draw')); g=lambda q:P[q].transpose(...,'sample').values
    rng=np.random.default_rng(seed); th=g('theta'); N=th.shape[-1]; fut=np.empty((C,H+1,N)); fut[:,0]=th[:,-1]; sc=g('s_county')
    if shared: vl=g('v_last').copy(); ph=g('phi'); sg=g('s_shared')
    for h in range(1,H+1):
        step=sc*rng.normal(size=(C,N))
        if shared: vl=ph*vl+sg*rng.normal(size=N); step=step+vl[None,:]
        else: step=step+g('drift')
        fut[:,h]=fut[:,h-1]+step
    return dict(ids=ids,idata=idata,theta=th,fut=fut,k=g('k'),rng=rng)
