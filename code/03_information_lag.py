# -*- coding: utf-8 -*-
"""03 信息时滞：条目正文中的事件日期 -> 距该条记事自身日期的天数。

正文有时写明事件或奏报的日期（“本月初二日”“于八月二十一日”），把农历换算为公历，
与该条记事的日期相减，即得“事件日至上谕（奏到）日”的天数。

输入  data/entries_qing_shilu_1840_1911.csv.gz
输出  work/information_lag.csv   eid, lag_min, lag_max, n_dates
"""
import re
import pandas as pd
from lunar_python import Lunar

from common import *

NUM = {'正': 1, '一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9,
       '十': 10, '十一': 11, '十二': 12, '冬': 11, '腊': 12}


def day(s):
    """农历日名 -> 日序。"""
    s = s.replace('廿', '二十').replace('卅', '三十')
    if s.startswith('初'):
        return NUM.get(s[1:], None)
    if s == '十':
        return 10
    if s == '二十':
        return 20
    if s == '三十':
        return 30
    if s.startswith('二十'):
        return 20 + NUM.get(s[2:], 0)
    if s.startswith('三十'):
        return None
    if s.startswith('十'):
        return 10 + NUM.get(s[1:], 0)
    return None


DAY = r'(初[一二三四五六七八九十]|二十[一二三四五六七八九]?|廿[一二三四五六七八九]?|三十|十[一二三四五六七八九]?)'
RX = re.compile(r'(?:(本月|上月|前月)|(?:(上年|去年|去岁|本年|今年)?(闰)?(正|十一|十二|[一二三四五六七八九十]|冬|腊)月))' + DAY + r'日?')

cache = {}


def solar(y, m, dd, leap):
    k = (y, m, dd, leap)
    if k not in cache:
        try:
            s = Lunar.fromYmd(y, -m if leap else m, dd).getSolar()
            cache[k] = pd.Timestamp(s.getYear(), s.getMonth(), s.getDay())
        except Exception:
            cache[k] = pd.NaT
    return cache[k]


d = load_entries()
rows = []
for r in d.itertuples():
    if pd.isna(r.date) or pd.isna(r.mnum):
        continue
    lags = []
    for m in RX.finditer(r.text):
        rel, yr, lp, mon, dy = m.groups()
        dd = day(dy)
        if not dd:
            continue
        if rel == '本月':
            ev = solar(r.year, int(r.mnum), dd, bool(r.leap))
        elif rel in ('上月', '前月'):
            ev = (r.date - pd.Timedelta(days=int(r.lday or 15)) - pd.Timedelta(days=max(0, 29 - dd) + 1)
                  if not pd.isna(r.lday) else pd.NaT)
        else:
            if yr in ('上年', '去年', '去岁'):
                continue
            ev = solar(r.year, NUM[mon], dd, bool(lp))
            if not pd.isna(ev) and ev > r.date + pd.Timedelta(days=3):
                ev = solar(r.year - 1, NUM[mon], dd, bool(lp))
        if pd.isna(ev):
            continue
        lag = (r.date - ev).days
        if 0 <= lag <= 240:
            lags.append(lag)
    if lags:
        rows.append((r.eid, min(lags), max(lags), len(lags)))

L = pd.DataFrame(rows, columns=['eid', 'lag_min', 'lag_max', 'n_dates'])
L.to_csv(WORK / 'information_lag.csv', index=False, encoding='utf-8-sig')
print(len(L), '条含可换算日期；', L.lag_min.describe().round(1).to_dict())

x = d.merge(L[['eid', 'lag_min']], on='eid')
g = x[(x.court_letter | x.memorial) & x.prov1.isin(P22) & (x.nprov <= 2)]
print(len(g), '条可归属到单一省份')
print(g.assign(per=pd.cut(g.year, [1839, 1883, 1911], labels=['pre', 'post']))
      .groupby(['prov1', 'per']).lag_min.agg(['median', 'count']).unstack().round(1).sort_values(('median', 'pre')).to_string())