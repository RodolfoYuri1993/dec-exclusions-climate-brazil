# Data and code for: "What the reliability index does not see: exclusion rules and the hidden climate signal in Brazilian electricity distribution"

Authors: Rodolfo Yuri de Almeida Fontana¹, Felipe Fabbri Ceccato¹, André Luiz Veiga Gimenes¹, Murilo Miceno Frigo², Fernando de Lima Caneppele³
Contact: rodolfoyuri@usp.br · ORCID 0009-0003-9501-2652
¹ Universidade de São Paulo (USP), São Paulo, SP, Brazil · ² Instituto Federal de Mato Grosso do Sul (IFMS), Três Lagoas, MS, Brazil · ³ Universidade de São Paulo (USP), Pirassununga, SP, Brazil

This package reproduces all tables and figures of the article.

## Contents

```
data/
  panel_enel_sp_rj_2019_2025.csv      monthly panel, standard CSV (comma separator, dot decimal)
  panel_enel_sp_rj_2019_2025_BR.csv   same data, Brazilian format (semicolon separator, comma decimal)
code/
  analises.py   descriptive statistics, main regressions, extreme months, corroboration, robustness, annual DEC vs limit
  extra.py      combined share with block-bootstrap confidence intervals, placebo test (next-month weather), alternative wind measure
  figs.py       Figures 1–3
output/         results (JSON) and figures produced by the scripts
requirements.txt
```

## Panel

Unit of observation: utility-month. Enel São Paulo (Eletropaulo) and Enel Rio (Ampla), January 2019 to December 2025; 84 months per utility, 168 observations.

| Column | Description | Source |
|---|---|---|
| distribuidora | Utility (Enel SP or Enel RJ) | – |
| ano, ano_mes | Year; year-month (YYYY-MM) | – |
| dec_apurado_mensal, fec_apurado_mensal | Regulatory DEC (hours) and FEC (interruptions), as published | ANEEL |
| decxp, fecxp, decxn, fecxn, decip, fecip, decind, fecind | Non-excluded components of DEC/FEC by interruption category | ANEEL |
| decine, fecine | Excluded component: interruptions in an Emergency Situation | ANEEL |
| decinc, fecinc | Excluded component: interruptions on a Critical Day | ANEEL |
| decino, fecino | Other component reported by ANEEL (not used in this study) | ANEEL |
| dec_total_mensal, fec_total_mensal | Total index = regulatory + Emergency Situation + Critical Day | computed |
| dec_apurado_anual, fec_apurado_anual | Annual regulatory DEC and FEC | ANEEL |
| dec_limite_anual, fec_limite_anual | Annual regulatory limits | ANEEL |
| qtd_unidades_consumidoras | Number of consumer units | ANEEL |
| precip_acumulada_mm | Monthly accumulated precipitation (mm), state aggregate | INMET automatic stations |
| vento_max_ms | Monthly maximum of mean wind speed (m/s), state aggregate | INMET |
| rajada_max_ms | Monthly maximum wind gust (m/s), state aggregate | INMET |
| temp_max_c, temp_media_c | Monthly maximum and mean temperature (°C), state aggregate | INMET |
| n_eventos_danos | Number of disaster damage records in the concession's municipalities | S2iD |
| n_alertas_cemaden | Number of CEMADEN early-warning alerts in the concession's municipalities | CEMADEN |
| n_alertas_alto_muitoalto | Number of CEMADEN alerts at high or very high level | CEMADEN |

Excluded DEC used in the paper = decine + decinc.

## How to run

Python 3.11 or later.

```
pip install -r requirements.txt
cd code
python analises.py
python extra.py
python figs.py
```

Results are written to `output/`. The bootstrap in `extra.py` uses a fixed random seed (42) and 2,000 replications.

## Sources

- ANEEL – Agência Nacional de Energia Elétrica: monthly continuity indicators (DEC/FEC) by component and annual limits.
- INMET – Instituto Nacional de Meteorologia: automatic weather stations in the states of São Paulo and Rio de Janeiro.
- S2iD – Sistema Integrado de Informações sobre Desastres (Ministry of Integration and Regional Development): disaster damage records.
- CEMADEN – Centro Nacional de Monitoramento e Alertas de Desastres Naturais: hydrological and geological alerts, obtained through a public information request (Lei de Acesso à Informação). Only monthly counts of alerts per concession are included; no personal data or record-level information is distributed.

## License

Data: Creative Commons Attribution 4.0 International (CC BY 4.0). Code: MIT License (see LICENSE).

## Citation

Please cite the article [reference to be added after publication] and this dataset: https://doi.org/10.5281/zenodo.24466079
