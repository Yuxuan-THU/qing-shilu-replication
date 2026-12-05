# -*- coding: utf-8 -*-
"""公共模块：路径、数据读写、中文图形风格、三线表输出。

所有脚本都以 `from common import *` 引入本模块。
"""
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from pathlib import Path

# ---------------- 路径 ----------------
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
EXT = DATA / 'external'
WORK = ROOT / 'work'
OUT = ROOT / 'output'
FIG, TAB, RES = OUT / 'figures', OUT / 'tables', OUT / 'results'
for _p in (WORK, FIG, TAB, RES):
    _p.mkdir(parents=True, exist_ok=True)

# ---------------- 颜色与图形风格（中文期刊体例） ----------------
INK, RED, BLUE, GREY, LIGHT = '#222222', '#9c2f1f', '#1f3a5f', '#8a8a8a', '#d9d9d9'
plt.rcParams.update({'font.family': ['Noto Serif SC', 'SimSun'], 'axes.unicode_minus': False, 'font.size': 10.5,
                     'axes.spines.top': False, 'axes.spines.right': False, 'axes.edgecolor': INK, 'axes.linewidth': 0.8,
                     'xtick.direction': 'in', 'ytick.direction': 'in', 'xtick.major.width': 0.8, 'ytick.major.width': 0.8,
                     'legend.frameon': False, 'figure.dpi': 110, 'savefig.dpi': 220, 'savefig.bbox': 'tight',
                     'axes.titlesize': 11, 'axes.titleweight': 'bold', 'axes.labelsize': 10.5})

# ---------------- 省份 ----------------
P18 = ['直隶', '山东', '山西', '河南', '江苏', '安徽', '江西', '浙江', '福建', '湖北',
       '湖南', '广东', '广西', '四川', '云南', '贵州', '陕西', '甘肃']          # 关内 18 省
P22 = P18 + ['奉天', '吉林', '黑龙江', '新疆']                                  # 22 省区

# ---------------- 数据读取 ----------------
_BOOL = ['is_yu', 'zhi', 'dianji', 'court_letter', 'open_edict', 'memorial', 'mem_local', 'mem_censor',
         'mem_central', 'gov_mem', 'discretion', 'command', 'threat', 'reprimand', 'qingzhi', 'approve',
         'reject', 'inform', 'refer', 'distort', 'delay', 'verify', 'youren', 'xunzou', 'fiscal',
         'military', 'disaster', 'personnel', 'river', 'foreign', 'cuijie', 'jielie', 'shishou',
         'dismiss', 'tele', 'civil', 'relief', 'appoint', 'punish_e', 'await_order', 'exhort',
         'investigate', 'leap']

ENTRIES = DATA / 'entries_qing_shilu_1840_1911.csv.gz'


def load_entries():
    """读入条目级数据集（分类结果），返回 DataFrame。"""
    d = pd.read_csv(ENTRIES, dtype={'eid': str, 'juan': str, 'gz': str, 'mlab': str, 'tag': str,
                                    'yu_type': str, 'prov1': str}, parse_dates=['date'])
    for c in _BOOL:
        d[c] = d[c].eq('True') if d[c].dtype == object else d[c].astype(bool)
    return d


def load_analytic():
    """读入 04 步生成的分析样本（含信息时滞与省级静态变量）。"""
    return pd.read_pickle(WORK / 'entries_analytic.pkl')


def load_panel():
    """读入 05 步生成的省—年面板。"""
    return pd.read_pickle(WORK / 'panel.pkl')


def load_static():
    """读入 01 步生成的省级静态变量表。"""
    return pd.read_csv(WORK / 'province_static.csv')


def load_investigation():
    """读入查办案件表（data/investigation_cases.csv）。"""
    return pd.read_csv(DATA / 'investigation_cases.csv')


# ---------------- 输出 ----------------
def save(fig, name):
    """保存图形到 output/figures。"""
    fig.savefig(FIG / f'{name}.png')
    plt.close(fig)


def star(p):
    return '***' if p < 0.01 else '**' if p < 0.05 else '*' if p < 0.1 else ''


def fmt(x, k=3):
    return ('%.' + str(k) + 'f') % x


def coef(m, v):
    """取模型的（系数、标准误、p 值）。"""
    t = m.tidy()
    return float(t.loc[v, 'Estimate']), float(t.loc[v, 'Std. Error']), float(t.loc[v, 'Pr(>|t|)'])


def regtable(models, heads, varlab, extra, title, note, name, depvar=None, k=3, groups=None):
    """输出三线回归表。

    models : pyfixest 模型列表
    heads  : 各列标题
    varlab : {变量名: 中文标签}，按呈现顺序
    extra  : [(行名, [各列取值]), ...]，如固定效应行
    name   : 输出文件名（不含扩展名），同时写 output/tables/{name}.html 与 .csv
    """
    nc = len(models)
    tids = [m.tidy() for m in models]
    h = [f'<table class="reg"><caption>{title}</caption><thead>']
    if groups:
        h.append('<tr><th></th>' + ''.join(f'<th colspan="{n}" class="grp">{g}</th>' for g, n in groups) + '</tr>')
    h.append('<tr><th></th>' + ''.join(f'<th>({i + 1})</th>' for i in range(nc)) + '</tr>')
    h.append('<tr class="hd"><th>' + (depvar or '') + '</th>' + ''.join(f'<th>{x}</th>' for x in heads) + '</tr></thead><tbody>')

    rows = []                                          # 供 CSV 输出
    for v, lab in varlab.items():
        r1, r2 = [f'<td class="l">{lab}</td>'], ['<td></td>']
        c1, c2 = [lab], ['']
        for t in tids:
            if v in t.index:
                b, se, p = t.loc[v, 'Estimate'], t.loc[v, 'Std. Error'], t.loc[v, 'Pr(>|t|)']
                r1.append(f'<td>{fmt(b, k)}<sup>{star(p)}</sup></td>')
                r2.append(f'<td>({fmt(se, k)})</td>')
                c1.append(f'{fmt(b, k)}{star(p)}')
                c2.append(f'({fmt(se, k)})')
            else:
                r1.append('<td></td>'); r2.append('<td></td>'); c1.append(''); c2.append('')
        h.append('<tr>' + ''.join(r1) + '</tr><tr class="se">' + ''.join(r2) + '</tr>')
        rows += [c1, c2]

    h.append('<tr class="mid"><td class="l">' + extra[0][0] + '</td>' + ''.join(f'<td>{x}</td>' for x in extra[0][1]) + '</tr>')
    rows.append([extra[0][0]] + list(extra[0][1]))
    for lab, vals in extra[1:]:
        h.append(f'<tr><td class="l">{lab}</td>' + ''.join(f'<td>{x}</td>' for x in vals) + '</tr>')
        rows.append([lab] + list(vals))

    ns = [f'{m._N:,}' for m in models]
    h.append('<tr><td class="l">观测值</td>' + ''.join(f'<td>{x}</td>' for x in ns) + '</tr>')
    rows.append(['观测值'] + ns)
    r2s = []
    for m in models:
        v = getattr(m, '_r2', None)
        if v is None or (isinstance(v, float) and np.isnan(v)):
            v = getattr(m, '_pseudo_r2', None)
        r2s.append('—' if v is None or (isinstance(v, float) and np.isnan(v)) else fmt(float(v), 3))
    if any(x != '—' for x in r2s):
        h.append('<tr><td class="l">R²</td>' + ''.join(f'<td>{x}</td>' for x in r2s) + '</tr>')
        rows.append(['R²'] + r2s)

    full_note = f'{note} *、**、*** 分别表示在 10%、5%、1% 的水平上显著。'
    h.append(f'</tbody><tfoot><tr><td colspan="{nc + 1}">注：{full_note}</td></tr></tfoot></table>')
    s = '\n'.join(h)
    (TAB / f'{name}.html').write_text(s, encoding='utf-8')
    rows.append(['注'] + [full_note])
    pd.DataFrame(rows, columns=['变量', '(1)'] + [f'({i})' for i in range(2, nc + 1)]).to_csv(
        TAB / f'{name}.csv', index=False, encoding='utf-8-sig')
    return s


def dftable(df, title, note, name, left=1):
    """输出描述性表格（HTML 三线表 + CSV）。"""
    h = [f'<table class="reg"><caption>{title}</caption><thead><tr class="hd">' + ''.join(f'<th>{c}</th>' for c in df.columns) + '</tr></thead><tbody>']
    for row in df.itertuples(index=False):
        h.append('<tr>' + ''.join(f'<td class="{"l" if i < left else ""}">{x}</td>' for i, x in enumerate(row)) + '</tr>')
    h.append(f'</tbody><tfoot><tr><td colspan="{df.shape[1]}">注：{note}</td></tr></tfoot></table>')
    s = '\n'.join(h)
    (TAB / f'{name}.html').write_text(s, encoding='utf-8')
    df.to_csv(TAB / f'{name}.csv', index=False, encoding='utf-8-sig')
    return s


class Res(dict):
    """结果登记：数值写入 output/results/{name}.json，便于核对正文数字。"""

    def dump(self, name):
        (RES / f'{name}.json').write_text(
            json.dumps(self, ensure_ascii=False, indent=1, default=float), encoding='utf-8')