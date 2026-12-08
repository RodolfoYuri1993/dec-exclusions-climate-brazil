import pandas as pd, numpy as np, statsmodels.formula.api as smf, json, warnings
warnings.filterwarnings('ignore')
b=pd.read_csv('../data/panel_enel_sp_rj_2019_2025.csv',encoding='utf-8')
d=b[b.ano<=2025].copy()
d['mes']=d.ano_mes.str[5:7].astype(int)
d['dec_exp']=d.decine.fillna(0)+d.decinc.fillna(0)
d=d.rename(columns={'precip_acumulada_mm':'precip','rajada_max_ms':'gust','temp_max_c':'tmax','dec_apurado_mensal':'dec','dec_total_mensal':'dectot','vento_max_ms':'wind'})
d['precip100']=d.precip/100
CL=['precip100','gust','tmax']
OUT={}
def ols(f,g,l=3): return smf.ols(f,data=g).fit(cov_type='HAC',cov_kwds={'maxlags':l})
def row(r,v): return dict(coef=float(r.params[v]),se=float(r.bse[v]),p=float(r.pvalues[v]))
rng=np.random.default_rng(42)
for dist,g in d.groupby('distribuidora'):
    g=g.sort_values('ano_mes').reset_index(drop=True)
    sd={v:g[v].std() for v in CL}
    f='{} ~ precip100 + gust + tmax + C(mes) + C(ano)'
    def ratios(gg):
        ra=smf.ols(f.format('dec'),data=gg).fit().params; rt=smf.ols(f.format('dectot'),data=gg).fit().params
        per={v:ra[v]/rt[v] for v in CL}
        comb=sum(ra[v]*sd[v] for v in CL)/sum(rt[v]*sd[v] for v in CL)
        return per,comb,{v:ra[v]*sd[v] for v in CL},{v:rt[v]*sd[v] for v in CL}
    per,comb,ea,et=ratios(g)
    # moving block bootstrap, block=12 months (keeps year structure), resample whole years
    years=sorted(g.ano.unique()); B=[];P={v:[] for v in CL}
    for _ in range(2000):
        ys=rng.choice(years,len(years),replace=True)
        gg=pd.concat([g[g.ano==y].assign(ano=f'{y}_{i}') for i,y in enumerate(ys)])
        try:
            p_,c_,_,_=ratios(gg); B.append(c_); [P[v].append(p_[v]) for v in CL]
        except Exception: pass
    B=np.array(B)
    OUT[dist]=dict(per=per,comb=comb,eff_sd_reg=ea,eff_sd_tot=et,sd=sd,
        comb_ci=[float(np.percentile(B,2.5)),float(np.percentile(B,97.5))],comb_p_gt50=float((B>0.5).mean()),nboot=len(B))
    # placebo: weather in t+1 (lead) and alt wind
    g2=g.copy()
    for v in CL: g2[v+'_lead']=g2[v].shift(-1)
    g2=g2.dropna(subset=[v+'_lead' for v in CL])
    pl={}
    for y in ['dec','dectot']:
        r=ols(f'{y} ~ precip100 + gust + tmax + precip100_lead + gust_lead + tmax_lead + C(mes) + C(ano)',g2)
        pl[y]={v:row(r,v+'_lead') for v in CL}
        pl[y]['F_leads_p']=float(r.f_test('precip100_lead = 0, gust_lead = 0, tmax_lead = 0').pvalue)
    OUT[dist]['placebo']=pl
    aw={}
    for y in ['dec','dectot']:
        r=ols(f'{y} ~ precip100 + wind + tmax + C(mes) + C(ano)',g); aw[y]=row(r,'wind')
    OUT[dist]['altwind']=aw
    print(dist, {k:round(v,3) for k,v in per.items()}, 'comb',round(comb,3), OUT[dist]['comb_ci'], len(B))
    print(' placebo F p:',{y:round(pl[y]['F_leads_p'],3) for y in pl}, ' altwind:',{y:(round(aw[y]['coef'],3),round(aw[y]['p'],3)) for y in aw})
json.dump(OUT,open('../output/extra.json','w'),indent=1)
