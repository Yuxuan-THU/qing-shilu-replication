# -*- coding: utf-8 -*-
"""05 省—年面板：把条目汇总到“省份 × 年份”。

输入
    work/entries_analytic.pkl
    work/province_static.csv（04 步已追加战事暴露度）
    work/pdsi_province_year.csv
输出
    work/panel.pkl
"""
import pandas as pd

from common import *

d = load_analytic()
S = load_static()
PD = pd.read_csv(WORK / 'pdsi_province_year.csv')
x = d[d.prov.notna()].copy()


def agg(g, pre):
    """廷寄（寄各省谕旨）的年度汇总。"""
    return pd.Series({pre + 'n': len(g), pre + 'disc': g.discretion.mean(), pre + 'cmd': g.command.mean(),
                      pre + 'threat': g.threat.mean(), pre + 'repr': g.reprimand.mean(), pre + 'mil': g.military.mean(),
                      pre + 'len': g.n.mean(), pre + 'delay': g.delay.mean(), pre + 'distort': g.distort.mean(),
                      pre + 'verify': g.verify.mean(), pre + 'tele': g.tele.mean(), pre + 'fiscal': g.fiscal.mean(),
                      pre + 'cuijie': g.cuijie.mean(), pre + 'speed': (g.speed > 0).mean()})


idx = pd.MultiIndex.from_product([S.prov.tolist(), range(1840, 1912)], names=['prov', 'year'])
pan = pd.DataFrame(index=idx)
pan = pan.join(x[x.court_letter].groupby(['prov', 'year']).apply(agg, 'cl_'))
gm = x[x.gov_mem]
pan = pan.join(gm.groupby(['prov', 'year']).agg(
    gm_n=('n', 'size'), gm_approve=('approve', 'mean'), gm_reject=('reject', 'mean'), gm_inform=('inform', 'mean'),
    gm_refer=('refer', 'mean'), gm_qingzhi=('qingzhi', 'mean'), gm_mil=('military', 'mean'),
    gm_fiscal=('fiscal', 'mean'), gm_jielie=('jielie', 'mean')))
pan = pan.join(x.groupby(['prov', 'year']).agg(
    all_n=('n', 'size'), all_mil=('military', 'mean'), relief_n=('relief', 'sum'), disaster_n=('disaster', 'sum'),
    shishou_n=('shishou', 'sum'), cuijie_n=('cuijie', 'sum'), jielie_n=('jielie', 'sum'), youren_n=('youren', 'sum'),
    dismiss_n=('dismiss', 'sum'), distort_n=('distort', 'sum'), delay_n=('delay', 'sum'), fiscal_n=('fiscal', 'sum'),
    tele_n=('tele', 'sum'), lag_med=('lag_min', 'median'), lag_n=('lag_min', 'count')))
for c in [c for c in pan.columns if c.endswith('_n')]:
    pan[c] = pan[c].fillna(0)

pan = pan.reset_index().merge(S, on='prov').merge(
    PD[['prov', 'year', 'pdsi', 'drought', 'flood', 'absp']], on=['prov', 'year'], how='left')
pan = pan.merge(d.groupby('year').size().rename('tot_n'), on='year')
pan['post_tel'] = (pan.year >= pan.tel_year).astype(int)
pan['rel_tel'] = pan.year - pan.tel_year
pan['post_port'] = (pan.year >= pan.port_year).astype(int)
pan['postwar'] = (pan.year >= 1865).astype(int)

pan.to_pickle(WORK / 'panel.pkl')
print(pan.shape)
print(pan[['cl_n', 'gm_n', 'all_n', 'relief_n', 'cl_disc', 'cl_cmd', 'gm_approve', 'lag_n']].describe().round(3).T)
print(S[['prov', 'route_km', 'tel_year', 'war_n', 'war_share']].sort_values('war_share').round(3).to_string())