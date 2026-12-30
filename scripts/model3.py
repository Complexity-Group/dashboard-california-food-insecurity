"""Shared-shock model for a series published without survey error (official unemployment). Logit-scale yearly change of
county c = shared change (AR(1) around a small mean) + county change. No measurement model: the published value is taken as given."""
import numpy as np,pandas as pd,pymc as pm,pytensor.tensor as pt
lg=lambda v:np.log(v/(100-v)); sig=lambda x:100/(1+np.exp(-x))
def fit(Y,H,link="logit",draws=1000,tune=1000,chains=4,seed=1,cores=4):
    """Y: DataFrame years x counties (%), complete. Returns county forecasts [county, 0..H, draw] in %."""
    X=(lg if link=="logit" else np.log)(Y.to_numpy(float)); d=np.diff(X,axis=0); n,C=d.shape
    with pm.Model():
        phi=pm.TruncatedNormal('phi',.3,.3,lower=-.95,upper=.95); sg=pm.HalfNormal('s_shared',.3); nu=pm.Gamma('nu',2,.1)
        V=pm.Flat('V',shape=n); pm.Potential('v0',pm.logp(pm.Normal.dist(0,.3),V[0])); pm.Potential('ar',pm.logp(pm.StudentT.dist(nu=nu+2,mu=0,sigma=sg),V[1:]-phi*V[:-1]).sum())
        lm=pm.Normal('lm',np.log(.05),.7); lt=pm.HalfNormal('lt',.5); s=pm.LogNormal('s_county',lm,lt,shape=C)
        pm.Normal('d',V[:,None],s[None,:],observed=d)
        idata=pm.sample(draws,tune=tune,chains=chains,cores=cores,nuts_sampler='nutpie',target_accept=.95,random_seed=seed,progressbar=False)
    P=idata['posterior'].to_dataset().stack(sample=('chain','draw')); g=lambda q:P[q].transpose(...,'sample').values
    rng=np.random.default_rng(seed); ph,S,sc,nn=g('phi'),g('s_shared'),g('s_county'),g('nu')+2; vl=g('V')[-1]; N=len(ph); f=np.empty((C,H+1,N)); f[:,0]=X[-1][:,None]
    for h in range(1,H+1): vl=ph*vl+S*rng.standard_t(nn); f[:,h]=f[:,h-1]+vl+sc*rng.normal(size=(C,N))
    return idata,(sig if link=="logit" else np.exp)(f)
