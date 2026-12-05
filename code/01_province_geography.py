# -*- coding: utf-8 -*-
"""01 省级地理与通信变量：省城距京驿程、电报通达年份、通商口岸开埠年份。

输入
    data/province_capitals.csv            督抚驻地经纬度、电报通达年份及依据（史料取值）
    data/external/courier_routes.geojson  清代驿路图层
    data/external/province_first_ports.csv 各省首个通商口岸开埠年份
输出
    work/province_static.csv
"""
import json, math
import numpy as np
import pandas as pd
import networkx as nx

from common import *

CAP = pd.read_csv(DATA / 'province_capitals.csv')
BJ = (116.40, 39.91)          # 北京（皇城）


def hav(a, b):
    """大圆距离（公里）。"""
    lo1, la1, lo2, la2 = map(math.radians, [a[0], a[1], b[0], b[1]])
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


# ---- 驿路网络：端点 12 公里内合并，边权为路段大圆距离 ----
g = json.load(open(EXT / 'courier_routes.geojson', encoding='utf-8'))
G = nx.Graph()
nodes = []


def nid(pt):
    for i, q in enumerate(nodes):
        if hav(pt, q) < 12:
            return i
    nodes.append(pt)
    return len(nodes) - 1


for f in g['features']:
    c = f['geometry']['coordinates']
    for a, b in zip(c[:-1], c[1:]):
        i, j = nid(tuple(a)), nid(tuple(b))
        if i != j:
            G.add_edge(i, j, w=hav(a, b))


def nearest(pt):
    ds = [hav(pt, q) for q in nodes]
    i = int(np.argmin(ds))
    return i, ds[i]


b, db = nearest(BJ)
rows = []
for r in CAP.itertuples():
    i, di = nearest((r.lon, r.lat))
    try:
        net = nx.shortest_path_length(G, b, i, weight='w') + di + db
    except Exception:
        net = np.nan
    rows.append(dict(prov=r.prov, capital=r.capital, lon=r.lon, lat=r.lat,
                     gc_km=hav(BJ, (r.lon, r.lat)), snap_km=di, route_km=net))
D = pd.DataFrame(rows)

# 驿路图层未覆盖（或吸附过远）的省份，用大圆距离乘全国平均绕行系数推算
ok = D.route_km.notna() & (D.snap_km < 80)
ratio = (D.route_km[ok] / D.gc_km[ok]).median()
D['route_imputed'] = ~ok
D.loc[~ok, 'route_km'] = D.gc_km[~ok] * ratio
print('绕行系数', round(ratio, 3), '；网络节点', len(nodes), '；连通分量', nx.number_connected_components(G))

# ---- 电报通达年份（史料取值）与口岸开埠年份 ----
D['tel_year'] = CAP.set_index('prov').tel_year.reindex(D.prov).values
ports = pd.read_csv(EXT / 'province_first_ports.csv')
ports['prov'] = ports.province.str.replace('省', '', regex=False)
D = D.merge(ports[['prov', 'open_year']].rename(columns={'open_year': 'port_year'}), on='prov', how='left')

D.to_csv(WORK / 'province_static.csv', index=False, encoding='utf-8-sig')
print(D.round(1).to_string())