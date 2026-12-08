import json,pandas as pd,numpy as np,matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, matplotlib.dates as mdates
R=json.load(open('../output/resultados_artigo.json'))
BLUE,ORANGE,GREY='#2a78d6','#eb6834','#666666'
plt.rcParams.update({'font.size':9,'font.family':'DejaVu Sans','axes.edgecolor':'#999','axes.spines.top':False,'axes.spines.right':False})
b=pd.read_csv('../data/panel_enel_sp_rj_2019_2025.csv',encoding='utf-8')
b=b[b.ano<=2025].copy(); b['d']=pd.to_datetime(b.ano_mes+'-01'); b['exp']=b.decine.fillna(0)+b.decinc.fillna(0)
# Fig 1
fig,axs=plt.subplots(2,1,figsize=(9,5.4),dpi=220,sharex=True,sharey=True)
for ax,(d,lab) in zip(axs,[('Enel SP','Enel São Paulo'),('Enel RJ','Enel Rio')]):
    s=b[b.distribuidora==d]
    ax.bar(s.d,s.dec_apurado_mensal,width=24,color=BLUE,label='Regulatory DEC (counted against limits)')
    ax.bar(s.d,s.exp,bottom=s.dec_apurado_mensal,width=24,color=ORANGE,edgecolor='white',linewidth=.6,label='Excluded DEC (emergency situation + critical day)')
    ax.set_title(lab,loc='left',fontsize=10); ax.set_ylabel('hours per month'); ax.grid(axis='y',color='#e5e5e5',lw=.6); ax.set_axisbelow(True)
    for _,r in s.assign(t=s.dec_apurado_mensal+s.exp).nlargest(3 if d=='Enel SP' else 2,'t').iterrows():
        ax.annotate(r.d.strftime('%b %Y'),(r.d,r.dec_apurado_mensal+r.exp),xytext=(4,-2),textcoords='offset points',fontsize=8,color='#444')
axs[1].xaxis.set_major_locator(mdates.YearLocator()); axs[1].xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
h,l=axs[0].get_legend_handles_labels(); fig.legend(h,l,loc='upper center',ncol=2,frameon=False,fontsize=8.5)
fig.tight_layout(rect=(0,0,1,.94)); fig.savefig('../output/fig1.png'); plt.close()
# Fig 2 coefficients
M=R['main']; vars_=[('precip100','Precipitation\n(h per +100 mm)'),('gust','Maximum wind gust\n(h per +1 m/s)'),('tmax','Maximum temperature\n(h per +1 °C)')]
fig,axs=plt.subplots(1,3,figsize=(9.5,3.4),dpi=220)
for ax,(v,lab) in zip(axs,vars_):
    ys=[];labs=[]
    for i,(d,dl) in enumerate([('Enel SP','SP'),('Enel RJ','RJ')]):
        for j,(y,yl,c) in enumerate([('dec','regulatory',BLUE),('dectot','total',ORANGE)]):
            r=M[f'{y}|{d}']['rows'][v]; pos=i*2.6+j
            ax.errorbar(r['coef'],pos,xerr=[[r['coef']-r['lo']],[r['hi']-r['coef']]],fmt='o',color=c,ms=6,capsize=0,lw=2)
            ys.append(pos); labs.append(f'{dl} – {yl}')
    ax.axvline(0,color=GREY,lw=.8); ax.set_yticks(ys); ax.set_yticklabels(labs if v=='precip100' else ['']*4); ax.invert_yaxis()
    ax.set_title(lab,fontsize=9); ax.grid(axis='x',color='#e5e5e5',lw=.6); ax.set_axisbelow(True)
fig.tight_layout(); fig.savefig('../output/fig2.png'); plt.close()
# Fig 3 annual vs limit
A=pd.DataFrame(R['annual'])
fig,axs=plt.subplots(1,2,figsize=(9.5,3.6),dpi=220,sharey=True)
for ax,(d,dl) in zip(axs,[('Enel SP','Enel São Paulo'),('Enel RJ','Enel Rio')]):
    s=A[A.distribuidora==d]; x=s.ano.values
    ax.bar(x,s.anual,color=BLUE,width=.6,label='Regulatory DEC (annual)')
    ax.bar(x,s.exp,bottom=s.anual,color=ORANGE,width=.6,edgecolor='white',lw=.6,label='Excluded DEC (annual)')
    ax.plot(x,s.lim,color='#222',marker='_',ms=22,lw=0,mew=2.2,label='Regulatory limit')
    ax.set_title(dl,loc='left',fontsize=10); ax.set_xticks(x); ax.grid(axis='y',color='#e5e5e5',lw=.6); ax.set_axisbelow(True)
axs[0].set_ylabel('hours per year')
h,l=axs[0].get_legend_handles_labels(); fig.legend(h,l,loc='upper center',ncol=3,frameon=False,fontsize=8.5)
fig.tight_layout(rect=(0,0,1,.9)); fig.savefig('../output/fig3.png'); plt.close()
print('ok')
