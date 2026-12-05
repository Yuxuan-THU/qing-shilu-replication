# -*- coding: utf-8 -*-
"""02 省级旱涝指数：把 MADA 夏季 PDSI 树轮格点聚合到 1911 年省界。

输入
    data/external/jja-mada.txt         MADA 夏季（JJA）PDSI 格点重建，1800—1911
    data/external/jja-mada-xy.txt      格点经纬度
    data/external/chgis_1911_provinces.geojson  CHGIS 1911 年省界
输出
    work/pdsi_province_year.csv        prov, year, pdsi, ngrid, drought, flood, absp
"""
import numpy as np
import pandas as pd
import geopandas as gpd
from shapely.geometry import Point

from common import *

xy = pd.read_csv(EXT / 'mada_grid_xy.txt', sep=r'\s+', header=None, names=['lon', 'lat'])
P = pd.read_csv(EXT / 'mada_pdsi_jja.txt', sep=r'\s+')
P = P[(P.year >= 1800) & (P.year <= 1911)].set_index('year')
P.columns = range(len(P.columns))

pv = gpd.read_file(EXT / 'chgis_1911_provinces.geojson')
PY = {'Zhili': '直隶', 'Shandong': '山东', 'Shanxi': '山西', 'Henan': '河南', 'Jiangsu': '江苏', 'Anhui': '安徽',
      'Jiangxi': '江西', 'Zhejiang': '浙江', 'Fujian': '福建', 'Hubei': '湖北', 'Hunan': '湖南', 'Guangdong': '广东',
      'Guangxi': '广西', 'Sichuan': '四川', 'Yunnan': '云南', 'Guizhou': '贵州', 'Shaanxi': '陕西', 'Gansu': '甘肃',
      'Fengtian': '奉天', 'Jilin': '吉林', 'Heilongjiang': '黑龙江', 'Xinjiang': '新疆'}
pv['prov'] = pv.NAME_PY.map(PY)
pv = pv[pv.prov.notna()].dissolve('prov').reset_index()

pts = gpd.GeoDataFrame(xy, geometry=[Point(a, b) for a, b in zip(xy.lon, xy.lat)], crs=4326)
out = []
for r in pv.itertuples():
    inside = pts.index[pts.within(r.geometry.buffer(0))].tolist()
    if len(inside) < 2:                      # 面积小的省份：取质心最近的 4 个格点
        c = r.geometry.centroid
        inside = ((xy.lon - c.x) ** 2 + (xy.lat - c.y) ** 2).nsmallest(4).index.tolist()
    s = P[inside].replace(-99.999, np.nan).mean(axis=1)
    out.append(pd.DataFrame({'prov': r.prov, 'year': s.index, 'pdsi': s.values, 'ngrid': len(inside)}))
Q = pd.concat(out)
Q = Q[Q.year >= 1838]
Q['drought'] = (Q.pdsi <= -2).astype(int)
Q['flood'] = (Q.pdsi >= 2).astype(int)
Q['absp'] = Q.pdsi.abs()
Q.to_csv(WORK / 'pdsi_province_year.csv', index=False, encoding='utf-8-sig')

print(Q.groupby('prov').agg(格点=('ngrid', 'first'), 均值=('pdsi', 'mean'), 标准差=('pdsi', 'std'),
                            重旱比=('drought', 'mean'), 重涝比=('flood', 'mean')).round(2).to_string())
print(Q[Q.year.isin([1876, 1877, 1878])].pivot(index='prov', columns='year', values='pdsi').round(1)
      .loc[['山西', '河南', '陕西', '直隶', '山东', '江苏', '广东']])