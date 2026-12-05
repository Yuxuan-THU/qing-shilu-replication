# -*- coding: utf-8 -*-
"""04 条目级分析样本：并入信息时滞与省级静态变量。

输入
    data/entries_qing_shilu_1840_1911.csv.gz
    work/information_lag.csv
    work/province_static.csv
输出
    work/entries_analytic.pkl
    work/province_static.csv（追加战事暴露度、距京驿程对数三列）
"""
import numpy as np
import pandas as pd

from common import *

d = load_entries()
d = d[d.year.between(1840, 1911)].copy()

L = pd.read_csv(WORK / 'information_lag.csv')
d = d.merge(L[['eid', 'lag_min']], on='eid', how='left')

S = load_static()
d['prov'] = d.prov1.where(d.prov1.isin(S.prov.tolist()))       # 归入 22 省区，其余为缺失

# 战事暴露度：1851—1868 年该省“失守、克复”类条目占该省条目的比重（由语料自身度量）
w = d[d.year.between(1851, 1868) & d.shishou & d.prov.notna()].groupby('prov').size()
tot = d[d.year.between(1851, 1868) & d.prov.notna()].groupby('prov').size()
S['war_n'] = S.prov.map(w).fillna(0)
S['war_share'] = S.war_n / S.prov.map(tot)
S['ldist'] = np.log(S.route_km)
S['lgc'] = np.log(S.gc_km)
S.to_csv(WORK / 'province_static.csv', index=False, encoding='utf-8-sig')   # 回写战事暴露度供后续使用

d = d.merge(S[['prov', 'route_km', 'ldist', 'lgc', 'tel_year', 'port_year', 'war_n', 'war_share']],
            on='prov', how='left')
d['post_tel'] = (d.year >= d.tel_year).astype(float).where(d.prov.notna())
d['reign'] = pd.cut(d.year, [1839, 1850, 1861, 1874, 1908, 1911],
                    labels=['道光', '咸丰', '同治', '光绪', '宣统']).astype(str)

d.to_pickle(WORK / 'entries_analytic.pkl')
print(d.shape)
print(d[['lag_min', 'route_km', 'post_tel', 'war_share']].describe().round(3).T)
print('可归省比重', round(float(d.prov.notna().mean()), 3))