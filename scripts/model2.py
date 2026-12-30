"""Shared-shock model for rates of any size (poverty, unemployment). Same structure as model.py, but the paths move on
the logit scale, so shocks scale with a county's level and rates stay between 0 and 100%. Survey error stays in points."""
import numpy as np, pandas as pd, pymc as pm, pytensor.tensor as pt
Y0=2005; sig=lambda x:100/(1+np.exp(-x))
def load(p):
    d=pd.read_csv(p,dtype={'geoid':str}); return d[d.level=='county'],d[d.geoid=='06'],d[d.geoid=='US']
def fit(c,T,H,draws=1000,tune=1000,chains=4,seed=1,cores=4):
    ids=np.sort(c.geoid.unique()); ix={g:i for i,g in enumerate(ids)}
    a=c[(c.span==1)&(c.year<=T)]; n1=a.groupby('geoid').year.count(); full=n1[n1>=8].index; a=a[a.geoid.isin(full)]; b=c[(c.span==5)&(c.year<=T)&~c.geoid.isin(full)]
    n=T-Y0+1; C=len(ids); m0=np.median(a.value)/100; se=lambda q:np.maximum(q.moe.to_numpy(),.1)/1.645
    with pm.Model():
        k=pm.TruncatedNormal('k',1,.05,lower=.5); mu=pm.Normal('mu',np.log(m0/(1-m0)),.5); ta=pm.HalfNormal('tau_a',.5); a0=pm.Normal('a0',0,1,shape=C)
        lm=pm.Normal('lm',np.log(.04),.7); lt=pm.HalfNormal('lt',.4); lz=pm.Normal('lz',0,1,shape=C); s=pm.Deterministic('s_county',pt.exp(lm+lt*lz))
        z=pm.Normal('z',0,1,shape=(C,n-1)); dev=pt.concatenate([pt.zeros((C,1)),pt.cumsum(z,axis=1)*s[:,None]],axis=1)
        sg=pm.HalfNormal('s_shared',.25); phi=pm.TruncatedNormal('phi',.3,.3,lower=-.95,upper=.95); e=pm.Normal('e',0,1,shape=n-1)
        v=[e[0]*sg/pt.sqrt(1-phi**2)]
        for t in range(1,n-1): v.append(phi*v[-1]+sg*e[t])
        v=pt.stack(v); pm.Deterministic('v_last',v[-1])
        eta=pm.Deterministic('eta',mu+ta*a0[:,None]+pt.concatenate([[0.],pt.cumsum(v)])[None,:]+dev); th=100*pm.math.sigmoid(eta)
        pm.Normal('y1',th[a.geoid.map(ix).to_numpy(),(a.year-Y0).to_numpy()],k*se(a),observed=a.value.to_numpy())
        if len(b):
            i5=b.geoid.map(ix).to_numpy(); t5=(b.year-Y0).to_numpy(); pm.Normal('y5',pt.stack([th[i5,t5-j] for j in range(5)]).mean(0),k*se(b),observed=b.value.to_numpy())
        idata=pm.sample(draws,tune=tune,chains=chains,cores=cores,nuts_sampler='nutpie',target_accept=.99,random_seed=seed,progressbar=False)
    P=idata['posterior'].to_dataset().stack(sample=('chain','draw')); g=lambda q:P[q].transpose(...,'sample').values
    rng=np.random.default_rng(seed); eta=g('eta'); N=eta.shape[-1]; f=np.empty((C,H+1,N)); f[:,0]=eta[:,-1]; vl=g('v_last').copy(); ph=g('phi'); sg=g('s_shared'); sc=g('s_county')
    for h in range(1,H+1): vl=ph*vl+sg*rng.normal(size=N); f[:,h]=f[:,h-1]+vl[None]+sc*rng.normal(size=(C,N))
    return dict(ids=ids,idata=idata,theta=sig(eta),fut=sig(f),k=g('k'),rng=rng)
