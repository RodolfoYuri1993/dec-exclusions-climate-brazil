import pandas as pd, numpy as np, statsmodels.formula.api as smf, json
b=pd.read_csv('../data/panel_enel_sp_rj_2019_2025.csv',encoding='utf-8')
d=b[b.ano<=2025].copy()
d['mes']=d.ano_mes.str[5:7].astype(int); d['t']=(d.ano-2019)*12+d.mes
d['rj']=(d.distribuidora=='Enel RJ').astype(int)
d['dec_exp']=d.decine.fillna(0)+d.decinc.fillna(0)
d['fec_exp']=d.fecine.fillna(0)+d.fecinc.fillna(0)
d=d.rename(columns={'precip_acumulada_mm':'precip','rajada_max_ms':'gust','temp_max_c':'tmax','dec_apurado_mensal':'dec','dec_total_mensal':'dectot','fec_apurado_mensal':'fec','fec_total_mensal':'fectot'})
d['precip100']=d.precip/100
OUT={}
# ---------- 1. descritivas
desc={}
for dist,g in d.groupby('distribuidora'):
    tot=g.dectot.sum(); exp=g.dec_exp.sum()
    gs=g.sort_values('dec_exp',ascending=False)
    top5=gs.head(5).dec_exp.sum()/exp
    top10pct=gs.head(int(np.ceil(len(g)*0.10))).dec_exp.sum()/exp
    desc[dist]=dict(dec_apur=g.dec.sum(),dec_exp=exp,dec_tot=tot,share_exp=exp/tot,
        fec_apur=g.fec.sum(),fec_exp=g.fec_exp.sum(),share_fec_exp=g.fec_exp.sum()/g.fectot.sum(),
        share_ine=g.decine.sum()/exp,top5_share=top5,top10pct_share=top10pct,
        months_exp_gt_apur=int((g.dec_exp>g.dec).sum()),
        max_month=gs.iloc[0].ano_mes,max_exp=gs.iloc[0].dec_exp,max_apur=gs.iloc[0].dec,
        mean_apur=g.dec.mean(),sd_apur=g.dec.std(),mean_tot=g.dectot.mean(),sd_tot=g.dectot.std(),
        cv_apur=g.dec.std()/g.dec.mean(),cv_tot=g.dectot.std()/g.dectot.mean(),
        annual_dec_apur=g.groupby('ano').dec.sum().round(2).to_dict(),annual_dec_exp=g.groupby('ano').dec_exp.sum().round(2).to_dict(),
        annual_share=(g.groupby('ano').dec_exp.sum()/g.groupby('ano').dectot.sum()).round(3).to_dict(),
        clim=dict(precip_mean=g.precip.mean(),gust_mean=g.gust.mean(),gust_max=g.gust.max(),tmax_mean=g.tmax.mean()))
OUT['desc']=desc
# ---------- 2. modelos principais (EF mês + EF ano, NW 3)
def fit(f,data,cov='HAC',groups=None,lags=3):
    m=smf.ols(f,data=data)
    return m.fit(cov_type='HAC',cov_kwds={'maxlags':lags}) if cov=='HAC' else m.fit(cov_type='cluster',cov_kwds={'groups':groups})
def rows(r,vs): return {v:dict(coef=float(r.params[v]),se=float(r.bse[v]),p=float(r.pvalues[v]),lo=float(r.conf_int().loc[v,0]),hi=float(r.conf_int().loc[v,1])) for v in vs if v in r.params}
CL=['precip100','gust','tmax']
main={}
for y in ['dec','dec_exp','dectot','fec','fec_exp','fectot']:
    for dist,g in d.groupby('distribuidora'):
        r=fit(f'{y} ~ precip100 + gust + tmax + C(mes) + C(ano)',g)
        main[f'{y}|{dist}']=dict(rows=rows(r,CL),r2=r.rsquared,n=int(r.nobs),mean_y=float(g[y].mean()))
OUT['main']=main
# share of climate-associated duration captured by apurado
share={}
for dist in ['Enel SP','Enel RJ']:
    share[dist]={v:main[f'dec|{dist}']['rows'][v]['coef']/main[f'dectot|{dist}']['rows'][v]['coef'] for v in CL}
OUT['share_captured']=share
# ---------- 3. meses extremos: dummies p90 de rajada e precipitação (limiares por distribuidora)
ext={}
for dist,g in d.groupby('distribuidora'):
    g=g.copy()
    g['gust_p90']=(g.gust>=g.gust.quantile(0.9)).astype(int)
    g['prec_p90']=(g.precip>=g.precip.quantile(0.9)).astype(int)
    for y in ['dec','dec_exp','dectot']:
        r=fit(f'{y} ~ gust_p90 + prec_p90 + tmax + C(mes) + C(ano)',g)
        ext[f'{y}|{dist}']=dict(rows=rows(r,['gust_p90','prec_p90']),thr_gust=float(g.gust.quantile(0.9)),thr_prec=float(g.precip.quantile(0.9)))
OUT['extreme']=ext
# ---------- 4. diagnóstico: expurgo x eventos registrados (S2iD / CEMADEN alto-muito alto)
diag={}
for dist,g in d.groupby('distribuidora'):
    rec=(g.n_eventos_danos>0)|(g.n_alertas_alto_muitoalto>0)
    exp=g.dec_exp.sum()
    diag[dist]=dict(months_rec=int(rec.sum()),share_exp_in_rec=float(g.loc[rec,'dec_exp'].sum()/exp),
        mean_exp_rec=float(g.loc[rec,'dec_exp'].mean()),mean_exp_norec=float(g.loc[~rec,'dec_exp'].mean()),
        mean_apur_rec=float(g.loc[rec,'dec'].mean()),mean_apur_norec=float(g.loc[~rec,'dec'].mean()),
        # meses com expurgo alto (acima da mediana do expurgo) sem evento registrado
        n_highexp_norec=int(((g.dec_exp>g.dec_exp.quantile(0.75))&~rec).sum()),n_highexp=int((g.dec_exp>g.dec_exp.quantile(0.75)).sum()))
    # por período TCU RJ
    if dist=='Enel RJ':
        for per,mask in [('2019-2021',g.ano<=2021),('2022-2024',(g.ano>=2022)&(g.ano<=2024)),('2025',g.ano==2025)]:
            gg=g[mask]; rr=(gg.n_eventos_danos>0)|(gg.n_alertas_alto_muitoalto>0)
            diag[dist]['per_'+per]=dict(share_exp=float(gg.dec_exp.sum()/gg.dectot.sum()),share_exp_in_rec=float(gg.loc[rr,'dec_exp'].sum()/gg.dec_exp.sum()))
    if dist=='Enel SP':
        for per,mask in [('2019-2021',g.ano<=2021),('2022-2024',(g.ano>=2022)&(g.ano<=2024)),('2025',g.ano==2025)]:
            gg=g[mask]; rr=(gg.n_eventos_danos>0)|(gg.n_alertas_alto_muitoalto>0)
            diag[dist]['per_'+per]=dict(share_exp=float(gg.dec_exp.sum()/gg.dectot.sum()),share_exp_in_rec=float(gg.loc[rr,'dec_exp'].sum()/gg.dec_exp.sum()))
    # correlação mensal expurgo x rajada / precip
    diag[dist]['corr_exp_gust']=float(g.dec_exp.corr(g.gust)); diag[dist]['corr_exp_prec']=float(g.dec_exp.corr(g.precip))
    diag[dist]['corr_apur_gust']=float(g.dec.corr(g.gust)); diag[dist]['corr_apur_prec']=float(g.dec.corr(g.precip))
OUT['diag']=diag
# ---------- 5. robustez
rob={}
for dist,g in d.groupby('distribuidora'):
    for y in ['dec','dectot']:
        r=fit(f'{y} ~ precip100 + gust + tmax + C(mes) + t',g); rob[f'trend|{y}|{dist}']=rows(r,CL)
        r=fit(f'{y} ~ precip100 + gust + tmax + C(mes) + C(ano)',g,lags=6); rob[f'nw6|{y}|{dist}']=rows(r,CL)
        g2=g[g[y]>0].copy(); g2['ly']=np.log(g2[y])
        r=fit(f'ly ~ precip100 + gust + tmax + C(mes) + C(ano)',g2); rob[f'log|{y}|{dist}']=rows(r,CL)
        if dist=='Enel RJ':
            g3=g[~g.ano.between(2022,2024)]
            r=fit(f'{y} ~ precip100 + gust + tmax + C(mes) + C(ano)',g3); rob[f'notcu|{y}|{dist}']=rows(r,CL); rob[f'notcu_n|{y}|{dist}']=int(r.nobs)
# pooled with interactions (cluster by month)
for y in ['dec','dectot']:
    r=fit(f'{y} ~ rj + precip100 + gust + tmax + rj:precip100 + rj:gust + rj:tmax + C(mes) + C(ano)',d,cov='cluster',groups=pd.factorize(d.ano_mes)[0])
    rob[f'pooled|{y}']=rows(r,['rj','precip100','gust','tmax','rj:precip100','rj:gust','rj:tmax'])
OUT['rob']=rob

# ---------- 6. annual regulatory DEC vs limit (Table 4, Fig. 3)
ann=[]
for dist,g in d.groupby('distribuidora'):
    for ano,gg in g.groupby('ano'):
        anual=float(gg.dec_apurado_anual.dropna().iloc[-1]) if gg.dec_apurado_anual.notna().any() else float(gg.dec.sum())
        lim=float(gg.dec_limite_anual.dropna().iloc[-1]); exp=float(gg.dec_exp.sum())
        ann.append(dict(distribuidora=dist,ano=int(ano),soma_mensal=round(float(gg.dec.sum()),4),anual=round(anual,4),lim=round(lim,4),exp=round(exp,4),gap=round(lim-anual,4),share=round(exp/float(gg.dectot.sum()),4)))
OUT['annual']=ann
# ---------- 7. corroboration with meteorological extremes (Section 5.4)
dm={}
for dist,g in d.groupby('distribuidora'):
    met=(g.gust>=g.gust.quantile(0.9))|(g.precip>=g.precip.quantile(0.9))
    adm=(g.n_eventos_danos>0)|(g.n_alertas_alto_muitoalto>0)
    e=g.dec_exp.sum()
    dm[dist]=dict(n_met=int(met.sum()),share_exp_met=float(g.loc[met,'dec_exp'].sum()/e),share_exp_met_or_adm=float(g.loc[met|adm,'dec_exp'].sum()/e),n_met_or_adm=int((met|adm).sum()),share_months_met=float(met.mean()))
OUT['diag_met']=dm
json.dump(OUT,open('../output/resultados_artigo.json','w'),indent=1,default=float)
# print summary
for k,v in desc.items(): print(k,{x:(round(y,3) if isinstance(y,float) else y) for x,y in v.items() if not isinstance(y,dict)})
for k,v in main.items():
    print(k,'R2 %.2f'%v['r2'],' '.join('%s %.3f(%.3f)p%.3f'%(a,b['coef'],b['se'],b['p']) for a,b in v['rows'].items()))
print('share captured',share)
for k,v in ext.items(): print(k,' '.join('%s %.3f(%.3f)p%.3f'%(a,b['coef'],b['se'],b['p']) for a,b in v['rows'].items()),'thr',round(v['thr_gust'],1),round(v['thr_prec'],1))
for k,v in diag.items(): print(k,v)
for k,v in rob.items():
    if isinstance(v,dict): print(k,' '.join('%s %.3f p%.3f'%(a,b['coef'],b['p']) for a,b in v.items()))
