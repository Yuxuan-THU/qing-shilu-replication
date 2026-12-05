# -*- coding: utf-8 -*-
"""Generate grayscale/black-and-white figures into output/latex/figures/."""
import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mp
import matplotlib.lines as ml
import matplotlib.patheffects as pe
import geopandas as gpd
import pyfixest as pf

REP = Path(__file__).resolve().parents[1]
OUT_FIG = REP / "output" / "latex" / "figures"
OUT_FIG.mkdir(parents=True, exist_ok=True)

DATA = REP / 'data'
EXT = DATA / 'external'
WORK = REP / 'work'

# Monochrome palette for C-journal print (black, dark grey, mid grey, light grey, white)
BLACK = '#111111'
DARK = '#444444'
MID = '#777777'
GREY = '#aaaaaa'
LIGHT = '#d8d8d8'
PALE = '#efefef'

plt.rcParams.update({
    'font.family': ['SimSun', 'Noto Serif SC'],
    'axes.unicode_minus': False,
    'font.size': 10.5,
    'axes.spines.top': False,
    'axes.spines.right': False,
    'axes.edgecolor': BLACK,
    'axes.linewidth': 0.8,
    'xtick.direction': 'in',
    'ytick.direction': 'in',
    'xtick.major.width': 0.8,
    'ytick.major.width': 0.8,
    'legend.frameon': False,
    'figure.dpi': 150,
    'savefig.dpi': 300,
    'savefig.bbox': 'tight',
    'axes.titlesize': 10.5,
    'axes.titleweight': 'bold',
    'axes.labelsize': 10
})

P18 = ['直隶', '山东', '山西', '河南', '江苏', '安徽', '江西', '浙江', '福建', '湖北',
       '湖南', '广东', '广西', '四川', '云南', '贵州', '陕西', '甘肃']

d = pd.read_pickle(WORK / 'entries_analytic.pkl')
pan = pd.read_pickle(WORK / 'panel.pkl')
S = pd.read_csv(WORK / 'province_static.csv')
I0 = pd.read_csv(DATA / 'investigation_cases.csv')

def save(fig, name):
    fig.savefig(OUT_FIG / f'{name}.pdf')
    fig.savefig(OUT_FIG / f'{name}.png')
    plt.close(fig)

def coef(m, v):
    t = m.tidy()
    return float(t.loc[v, 'Estimate']), float(t.loc[v, 'Std. Error']), float(t.loc[v, 'Pr(>|t|)'])

def star(p):
    return '***' if p < 0.01 else '**' if p < 0.05 else '*' if p < 0.1 else ''

# ---------------- Fig 1: Corpus & Court Letter Trends ----------------
d['kind'] = np.where(d.court_letter, '廷寄（寄信上谕）',
                     np.where(d.open_edict, '明发上谕',
                              np.where(d.mem_local, '地方奏报及批答',
                                       np.where(d.memorial, '京官奏议及批答', '其他记事'))))
order = ['廷寄（寄信上谕）', '明发上谕', '地方奏报及批答', '京官奏议及批答', '其他记事']
ct = d.groupby(['year', 'kind']).size().unstack(fill_value=0)[order]

fig, ax = plt.subplots(1, 2, figsize=(11.2, 4.0), gridspec_kw={'width_ratios': [1.35, 1]})
cols = [BLACK, '#555555', '#888888', '#bbbbbb', '#e6e6e6']
ax[0].stackplot(ct.index, ct.T.values, labels=order, colors=cols, edgecolor='white', linewidth=0.2)
for x, lab in [(1851, '咸丰'), (1862, '同治'), (1875, '光绪'), (1909, '宣统')]:
    ax[0].axvline(x, color=BLACK, lw=0.6, ls=':')
    ax[0].text(x + 0.5, ct.sum(1).max() * 1.02, lab, fontsize=8.8, color=BLACK)
ax[0].text(1840.5, ct.sum(1).max() * 1.02, '道光', fontsize=8.8, color=BLACK)
ax[0].set_xlim(1840, 1911)
ax[0].tick_params(axis='x', pad=6)
ax[0].set_ylabel('记事条目数')
ax[0].set_title('(a) 1840年至1911年清实录条目构成', pad=15)
ax[0].legend(loc='upper center', bbox_to_anchor=(0.5, -0.11), ncol=3, fontsize=8.5, handlelength=1.2, columnspacing=0.9)

cl = d[d.court_letter]
a = cl.groupby('year').agg(dj=('dianji', 'mean'), disc=('discretion', 'mean'))
ax[1].plot(a.index, a.disc.rolling(3, center=True, min_periods=1).mean() * 100, color=BLACK, lw=1.6, ls='-',
           label='含授权语廷寄占比')
ax[1].plot(a.index, a.dj.rolling(3, center=True, min_periods=1).mean() * 100, color=DARK, lw=1.6, ls='--',
           label='电寄谕旨占比')
ax[1].set_xlim(1840, 1911)
ax[1].set_ylabel('占当年廷寄比重（%）')
ax[1].set_title('(b) 廷寄授权语与电寄占比变化（三年移动平均）', pad=15)
ax[1].legend(loc='upper center', bbox_to_anchor=(0.5, -0.11), ncol=1, fontsize=8.5)
save(fig, 'fig1_corpus')

# ---------------- Fig 2: Map (Monochrome) ----------------
pv = gpd.read_file(EXT / 'chgis_1911_provinces.geojson').to_crs(4326)
pv['prov'] = pv.NAME_PY.map({
    'Zhili': '直隶', 'Shandong': '山东', 'Shanxi': '山西', 'Henan': '河南', 'Jiangsu': '江苏', 'Anhui': '安徽',
    'Jiangxi': '江西', 'Zhejiang': '浙江', 'Fujian': '福建', 'Hubei': '湖北', 'Hunan': '湖南', 'Guangdong': '广东',
    'Guangxi': '广西', 'Sichuan': '四川', 'Yunnan': '云南', 'Guizhou': '贵州', 'Shaanxi': '陕西', 'Gansu': '甘肃',
    'Fengtian': '奉天', 'Jilin': '吉林', 'Heilongjiang': '黑龙江', 'Xinjiang': '新疆'})
pv = pv.merge(S[['prov', 'tel_year', 'route_km', 'lon', 'lat', 'capital']], on='prov', how='left')
pv['geometry'] = pv.geometry.buffer(0).simplify(0.03)

bins = [(1881, 1883, '#525252', '1881至1883年'), (1884, 1886, '#878787', '1884至1886年'),
        (1887, 1890, '#bdbdbd', '1887至1890年'), (1891, 1897, '#e5e5e5', '1893至1897年')]
fig, ax = plt.subplots(figsize=(9.2, 6.3))
pv[pv.prov.isna()].plot(ax=ax, color='#f7f7f7', edgecolor='#cccccc', lw=0.4)
hs = []
for lo, hi, c, lab in bins:
    g = pv[pv.tel_year.between(lo, hi)]
    if len(g):
        g.plot(ax=ax, color=c, edgecolor=BLACK, lw=0.45)
    hs.append(mp.Patch(facecolor=c, edgecolor=BLACK, lw=0.4, label=lab))

gj = json.load(open(EXT / 'courier_routes.geojson', encoding='utf-8'))
for f in gj['features']:
    c = np.array(f['geometry']['coordinates'])
    ax.plot(c[:, 0], c[:, 1], color=BLACK, lw=0.75, ls='-', alpha=0.85)

OFF = {'直隶': (-27, -19), '山东': (7, -13), '山西': (-27, 2), '安徽': (-2, 7), '江苏': (6, 0), '浙江': (7, -4),
       '江西': (5, -15), '湖北': (-27, 3), '湖南': (-30, -4), '贵州': (-6, -20)}
for r in S.itertuples():
    ax.plot(r.lon, r.lat, 'o', ms=3.4, color=BLACK, markerfacecolor='white', markeredgewidth=1.0, zorder=5)
    ax.annotate(f'{r.prov}\n{r.route_km:,.0f}', (r.lon, r.lat), xytext=OFF.get(r.prov, (4, 3)), textcoords='offset points',
                fontsize=7.5, color=BLACK, linespacing=1.05,
                path_effects=[pe.withStroke(linewidth=2.3, foreground='white')], zorder=6)
ax.plot(116.40, 39.91, marker='*', ms=12, color=BLACK, markeredgecolor='white', markeredgewidth=0.6, zorder=7)
ax.annotate('北京', (116.40, 39.91), xytext=(-22, 6), textcoords='offset points', fontsize=9, fontweight='bold',
            path_effects=[pe.withStroke(linewidth=2.3, foreground='white')])
ax.set_xlim(73, 135.5)
ax.set_ylim(17.5, 54)
ax.set_aspect(1.2)
ax.axis('off')
hs += [ml.Line2D([], [], color=BLACK, lw=0.9, label='主要驿路'),
       ml.Line2D([], [], marker='o', ls='', color=BLACK, markerfacecolor='white', ms=4.5, label='督抚驻地及距京驿程（公里）')]
ax.legend(handles=hs, loc='lower left', title='督抚驻地电报通达年份', fontsize=8.3, title_fontsize=8.8)
save(fig, 'fig2_map')

# ---------------- Fig 3: Distance & Lag ----------------
L = d[d.lag_min.notna() & d.prov.notna() & (d.court_letter | d.memorial) & (d.nprov <= 2)].copy()
pre = L[L.post_tel == 0]
fig, ax = plt.subplots(1, 2, figsize=(11.0, 4.2), gridspec_kw={'width_ratios': [1.25, 1]})
g = pre.groupby('prov').agg(med=('lag_min', 'median'), n=('lag_min', 'size')).join(S.set_index('prov').route_km)
g = g[g.n >= 5]
ax[0].scatter(g.route_km, g.med, s=18 + g.n * 1.6, color=DARK, alpha=0.85, edgecolor=BLACK, lw=0.6, zorder=3)
OFF3 = {'直隶': (-8, 12), '江苏': (-12, -19), '湖北': (9, -4), '陕西': (9, -11), '安徽': (-30, -2), '浙江': (-6, -16),
        '江西': (-30, 3), '福建': (8, 4), '广西': (8, -6), '湖南': (2, -17), '广东': (9, -12), '贵州': (-9, 7),
        '四川': (-30, 2), '甘肃': (-34, 0), '奉天': (-14, 8), '河南': (-12, -17), '吉林': (9, 0),
        '黑龙江': (-4, -15), '山西': (8, -10), '云南': (9, -5), '新疆': (8, 3), '山东': (8, 4)}
for r in g.itertuples():
    ax[0].annotate(r.Index, (r.route_km, r.med), xytext=OFF3.get(r.Index, (6, 3)), textcoords='offset points', fontsize=8.4)
xs = np.linspace(np.log(150), np.log(3200), 50)
b = np.polyfit(np.log(g.route_km), np.log(g.med), 1, w=np.sqrt(g.n))
ax[0].plot(np.exp(xs), np.exp(b[1] + b[0] * xs), color=BLACK, lw=1.4, ls='--', zorder=2)
ax[0].set_xscale('log'); ax[0].set_yscale('log')
ax[0].set_xticks([200, 500, 1000, 2000, 3000]); ax[0].set_xticklabels(['200', '500', '1000', '2000', '3000'])
ax[0].set_yticks([5, 10, 20, 40]); ax[0].set_yticklabels(['5', '10', '20', '40'])
ax[0].minorticks_off()
ax[0].set_xlabel('省城距京驿程（公里，对数刻度）')
ax[0].set_ylabel('事件日至上谕日的中位天数（对数刻度）')
ax[0].set_title('(a) 通电报之前各省信息时滞')
ax[0].text(0.03, 0.93, f'拟合弹性 = {b[0]:.2f}（按条目数加权）\n圆点大小表示条目数',
           transform=ax[0].transAxes, fontsize=8.8, va='top', color=BLACK)

L['band'] = pd.cut(L.route_km, [0, 800, 1500, 4000],
                   labels=['近省\n（800公里以内）', '中距省\n（800至1500公里）', '远省\n（1500公里以上）'])
t = L.groupby(['band', 'post_tel'], observed=True).lag_min.agg(['median', 'size']).unstack()
x = np.arange(3); w = 0.36
ax[1].bar(x - w / 2, t[('median', 0.0)], w, color=DARK, edgecolor=BLACK, lw=0.7, label='通电报前')
ax[1].bar(x + w / 2, t[('median', 1.0)], w, color='white', edgecolor=BLACK, hatch='///', lw=0.9, label='通电报后')
for i in range(3):
    ax[1].text(x[i] - w / 2, t[('median', 0.0)].iloc[i] + 0.6,
               f"{t[('median', 0.0)].iloc[i]:.0f}天\n(n={t[('size', 0.0)].iloc[i]})", ha='center', fontsize=8.4)
    ax[1].text(x[i] + w / 2, t[('median', 1.0)].iloc[i] + 0.6,
               f"{t[('median', 1.0)].iloc[i]:.0f}天\n(n={t[('size', 1.0)].iloc[i]})", ha='center', fontsize=8.4)
ax[1].set_xticks(x); ax[1].set_xticklabels(t.index, fontsize=9)
ax[1].set_ylabel('中位天数'); ax[1].set_ylim(0, t['median'].values.max() * 1.25)
ax[1].set_title('(b) 通电报前后分组中位时滞')
ax[1].legend(loc='upper left', fontsize=8.8)
save(fig, 'fig3_lag')

# ---------------- Fig 4: Investigation outcomes ----------------
I = I0[I0.outcome != '未明'].copy()
I['rank2'] = I['rank'].fillna('不明')
g = I[I.is_gov == 1].copy()

fig, ax = plt.subplots(1, 3, figsize=(12.4, 3.8))
order = ['严惩', '轻处', '开脱']
cols4 = {'严惩': '#333333', '轻处': '#999999', '开脱': '#e5e5e5'}
lab4 = {'严惩': '严惩（革职、降调或治罪）', '轻处': '轻处（议处、申饬或撤差）', '开脱': '开脱（查无实据或毋庸议）'}

def stacked(a, tab, ttl, ns):
    left = np.zeros(len(tab))
    for o in order:
        a.barh(range(len(tab)), tab[o] * 100, left=left, color=cols4[o], edgecolor=BLACK, lw=0.5, label=lab4[o])
        for i, v in enumerate(tab[o] * 100):
            a.text(left[i] + v / 2, i, f'{v:.0f}', ha='center', va='center', fontsize=8.4,
                   color='white' if o == '严惩' else BLACK)
        left += tab[o].values * 100
    a.set_yticks(range(len(tab)))
    a.set_yticklabels([f'{k}\n(n={n})' for k, n in zip(tab.index, ns)], fontsize=8.6)
    a.invert_yaxis(); a.set_xlim(0, 100); a.set_xlabel('占比（%）'); a.set_title(ttl)

rk = I[I.rank2 != '不明'].copy()
rk['rk'] = rk.rank2.map({'司道': '司道', '府厅': '府厅', '州县': '州县', '武职': '武职', '绅吏': '绅衿胥吏'})
t1 = pd.crosstab(rk.rk, rk.outcome, normalize='index').loc[['司道', '府厅', '州县', '武职', '绅衿胥吏'], order]
stacked(ax[0], t1, '(a) 按被参者身份', rk.rk.value_counts().loc[t1.index])
g['tb'] = pd.cut(g.tenure, [-1, 1, 2, 4, 30], labels=['不满1年', '1至2年', '2至4年', '4年以上'])
t2 = pd.crosstab(g.tb, g.outcome, normalize='index')[order]
stacked(ax[1], t2, '(b) 按查办督抚在任时间', g.tb.value_counts().loc[t2.index])
I['pb'] = pd.cut(I.year, [1839, 1850, 1861, 1874, 1884, 1894, 1911],
                 labels=['1840至1850', '1851至1861', '1862至1874', '1875至1884', '1885至1894', '1895至1911'])
t3 = pd.crosstab(I.pb, I.outcome, normalize='index')[order]
stacked(ax[2], t3, '(c) 按时期', I.pb.value_counts().loc[t3.index])
h, l = ax[0].get_legend_handles_labels()
fig.legend(h, l, loc='lower center', ncol=3, fontsize=8.8, bbox_to_anchor=(0.5, -0.07))
fig.tight_layout()
save(fig, 'fig4_invest')

# ---------------- Fig 5: War & Delegation ----------------
cv = {'CRV1': 'prov'}
dw = d[d.prov.notna() & (d.prov != '新疆') & (d.year <= 1894)].copy()
ws = dw.drop_duplicates('prov').set_index('prov').war_share
med = ws.median()
dw['hi'] = (dw.war_share >= med).astype(int)
py = dw.groupby(['prov', 'year']).shishou.sum().rename('sh').reset_index()
dw = dw.merge(py, on=['prov', 'year'])
for c in ['discretion', 'approve', 'military', 'fiscal', 'foreign', 'personnel']:
    dw[c] = dw[c].astype(int)
clw = dw[dw.court_letter & (dw.nprov <= 3)]
gmw = dw[dw.gov_mem]
X2 = 'military + fiscal + foreign + personnel + loglen'
per = [('1851至1856', 1851, 1856), ('1857至1860', 1857, 1860), ('1861至1864', 1861, 1864), ('1865至1868', 1865, 1868),
       ('1869至1874', 1869, 1874), ('1875至1884', 1875, 1884), ('1885至1894', 1885, 1894)]
gw = gmw.copy()
for i, (lab, lo, hi) in enumerate(per):
    gw[f'h{i}'] = gw.hi * gw.year.between(lo, hi)
mw = pf.feols('approve ~ ' + ' + '.join(f'h{i}' for i in range(7)) + f' + {X2} | prov + year', data=gw, vcov=cv)
ew = np.array([coef(mw, f'h{i}') for i in range(7)])

fig, ax = plt.subplots(1, 3, figsize=(12.4, 3.8))
a = gmw.assign(grp=np.where(gmw.hi == 1, '重战区', '其他省份'),
               pb=pd.cut(gmw.year, [1839, 1850, 1856, 1860, 1864, 1868, 1874, 1884, 1894],
                         labels=['1840至\n1850'] + [x[0].replace('至', '至\n') for x in per])
               ).groupby(['pb', 'grp'], observed=True).approve.mean().unstack() * 100
ax[0].plot(range(8), a['重战区'], 'o-', color=BLACK, lw=1.5, ms=4.5, label='重战区省份')
ax[0].plot(range(8), a['其他省份'], 's--', color=DARK, markerfacecolor='white', lw=1.4, ms=4.5, label='其他省份')
ax[0].axvspan(0.5, 3.5, color=LIGHT, alpha=0.6, lw=0)
ax[0].text(2, a.values.max() * 1.02, '战时区间', ha='center', fontsize=8.6)
ax[0].set_xticks(range(8)); ax[0].set_xticklabels(a.index, fontsize=7.6)
ax[0].set_ylabel('督抚奏请获准比重（%）'); ax[0].set_title('(a) 两类省份奏请获准率')
ax[0].legend(fontsize=8.6, loc='lower right')

ax[1].axhline(0, color=BLACK, lw=0.6)
ax[1].axvspan(-0.5, 2.5, color=LIGHT, alpha=0.6, lw=0)
ax[1].errorbar(range(7), ew[:, 0] * 100, yerr=1.96 * ew[:, 1] * 100, fmt='o-', color=BLACK, ms=4.5, lw=1.2,
               capsize=3, elinewidth=0.9)
ax[1].set_xticks(range(7)); ax[1].set_xticklabels([x[0].replace('至', '至\n') for x in per], fontsize=7.6)
ax[1].set_ylabel('重战区减其他省份（百分点）'); ax[1].set_title('(b) 获准率差距分期估计')

b = clw.groupby(['prov', 'year']).agg(disc=('discretion', 'mean'), n=('discretion', 'size'), sh=('sh', 'first')).reset_index()
b = b[b.n >= 5]
b['sb'] = pd.cut(b.sh, [-1, 0, 2, 5, 15, 500], labels=['0', '1至2', '3至5', '6至15', '16以上'])
t = b.groupby('sb', observed=True).disc.agg(['mean', 'sem', 'size'])
ax[2].bar(range(5), t['mean'] * 100, color=MID, edgecolor=BLACK, lw=0.7, width=0.62)
ax[2].errorbar(range(5), t['mean'] * 100, yerr=1.96 * t['sem'] * 100, fmt='none', ecolor=BLACK, capsize=3, elinewidth=0.8)
for i in range(5):
    ax[2].text(i, 1.4, f'n={t["size"].iloc[i]}', ha='center', fontsize=8, color='white')
ax[2].set_xticks(range(5)); ax[2].set_xticklabels(t.index)
ax[2].set_xlabel('本省当年战事条目数'); ax[2].set_ylabel('廷寄含授权语比重（%）'); ax[2].set_title('(c) 战事强度与授权语比重')
fig.tight_layout()
save(fig, 'fig5_war')

# ---------------- Fig 6: Telegraph & Command ----------------
clt = d[d.court_letter & d.prov.notna() & (d.nprov <= 3)].copy()
for c in ['discretion', 'military', 'fiscal', 'foreign', 'dianji']:
    clt[c] = clt[c].astype(int)
clt['rel'] = clt.year - clt.tel_year
gmt = d[d.gov_mem & d.prov.notna()].copy()
for c in ['approve', 'military', 'fiscal', 'foreign', 'personnel', 'disaster']:
    gmt[c] = gmt[c].astype(int)
gmt['rel'] = gmt.year - gmt.tel_year
X1t = 'military + fiscal + foreign'
X2t = 'military + fiscal + foreign + personnel + disaster'
c2 = clt[clt.year >= 1884].copy()

def es(df, y, X):
    df = df.copy()
    df['bin'] = pd.cut(df.rel, [-99, -13, -9, -5, -1, 3, 7, 11, 99],
                       labels=['m4', 'm3', 'm2', 'm1', 'p0', 'p1', 'p2', 'p3']).astype(str)
    m = pf.feols(f'{y} ~ i(bin, ref="m1") + {X} | prov + year', data=df, vcov=cv)
    t = m.tidy()
    out = []
    for b in ['m4', 'm3', 'm2', 'm1', 'p0', 'p1', 'p2', 'p3']:
        k = [i for i in t.index if i.endswith(b) or f'[T.{b}]' in i or f'::{b}' in i]
        out.append((0, 0) if b == 'm1' else (t.loc[k[0], 'Estimate'], t.loc[k[0], 'Std. Error']))
    return np.array(out)

labs = ['≤-13', '-12至-9', '-8至-5', '-4至-1', '0至3', '4至7', '8至11', '≥12']
fig, ax = plt.subplots(1, 3, figsize=(12.4, 3.8))
for a, (df, y, X, ttl) in zip(ax[:2], [(clt, 'discretion', X1t, '(a) 廷寄含授权语概率'),
                                      (gmt, 'approve', X2t, '(b) 督抚奏请获准概率')]):
    e = es(df, y, X)
    x = np.arange(8)
    a.axhline(0, color=BLACK, lw=0.6); a.axvline(3.5, color=MID, lw=0.8, ls=':')
    a.errorbar(x, e[:, 0] * 100, yerr=1.96 * e[:, 1] * 100, fmt='o-', color=BLACK, ms=4.5, lw=1.2, capsize=3, elinewidth=0.9)
    a.set_xticks(x); a.set_xticklabels(labs, fontsize=8, rotation=30)
    a.set_xlabel('距电报通达年数'); a.set_ylabel('相对通达前1至4年（百分点）'); a.set_title(ttl)

mm = c2.groupby('dianji')[['discretion', 'await_order', 'verify']].mean() * 100
x = np.arange(3); w = 0.36
ax[2].bar(x - w / 2, mm.loc[0], w, color=DARK, edgecolor=BLACK, lw=0.7, label='驿递廷寄')
ax[2].bar(x + w / 2, mm.loc[1], w, color='white', edgecolor=BLACK, hatch='///', lw=0.9, label='电寄谕旨')
for i in range(3):
    ax[2].text(x[i] - w / 2, mm.loc[0].iloc[i] + 0.5, f'{mm.loc[0].iloc[i]:.1f}', ha='center', fontsize=8.6)
    ax[2].text(x[i] + w / 2, mm.loc[1].iloc[i] + 0.5, f'{mm.loc[1].iloc[i]:.1f}', ha='center', fontsize=8.6)
ax[2].set_xticks(x); ax[2].set_xticklabels(['授权语', '候旨语', '查核语'], fontsize=9)
ax[2].set_ylabel('占该类谕旨比重（%）'); ax[2].set_title('(c) 1884至1911年两类谕旨措辞')
ax[2].legend(fontsize=8.6)
fig.tight_layout()
save(fig, 'fig6_telegraph')

# ---------------- Fig 7: Relief & Climate ----------------
r = d[d.relief & d.prov.notna()].copy()
parts = pd.concat([r.groupby(['prov', 'year']).relief_county_n.sum().rename('relief_cty'),
                   (r.relief_county_n * r.relief_substantive).groupby([r.prov, r.year]).sum().rename('cty_sub')],
                  axis=1).reset_index()
pan = pan.merge(parts, on=['prov', 'year'], how='left')
pan[['relief_cty', 'cty_sub']] = pan[['relief_cty', 'cty_sub']].fillna(0)
pan = pan.sort_values(['prov', 'year'])
pan['dry'] = (-pan.pdsi).clip(lower=0); pan['wet'] = pan.pdsi.clip(lower=0)
for c in ['dry', 'wet', 'absp']:
    pan['L' + c] = pan.groupby('prov')[c].shift(1)
pan['shock'] = pan.absp + pan.Labsp
pan['dry2'] = pan.dry + pan.Ldry; pan['wet2'] = pan.wet + pan.Lwet
p = pan[pan.prov.isin(P18)].copy()

fig, ax = plt.subplots(1, 3, figsize=(12.4, 3.8))
p['ratio'] = p.relief_cty / p.groupby('prov').relief_cty.transform('mean')
p['pb'] = pd.cut(p.pdsi, [-9, -2, -1, -0.33, 0.33, 1, 2, 9],
                 labels=['≤-2\n重旱', '-2至-1', '-1至-0.3', '正常', '0.3至1', '1至2', '≥2\n重涝'])
t = p.groupby('pb', observed=True).ratio.agg(['mean', 'sem', 'size'])
bar_cols = ['#333333', '#666666', '#999999', '#e5e5e5', '#999999', '#666666', '#333333']
ax[0].bar(range(7), t['mean'], color=bar_cols, edgecolor=BLACK, lw=0.6)
ax[0].errorbar(range(7), t['mean'], yerr=1.96 * t['sem'], fmt='none', ecolor=BLACK, capsize=3, elinewidth=0.8)
ax[0].axhline(1, color=BLACK, lw=0.6, ls=':')
ax[0].set_xticks(range(7)); ax[0].set_xticklabels(t.index, fontsize=8)
ax[0].set_xlabel('当年夏季PDSI'); ax[0].set_ylabel('蠲赈州县数相对本省均值')
ax[0].set_title('(a) 旱涝程度与蠲赈规模')

per7 = [('1840至1864', 1840, 1864), ('1865至1884', 1865, 1884), ('1885至1911', 1885, 1911)]
est7 = np.array([coef(pf.fepois('relief_cty ~ shock | prov + year', data=p[p.year.between(lo, hi)], vcov=cv), 'shock')
                 for _, lo, hi in per7])
ax[1].axhline(0, color=BLACK, lw=0.6)
ax[1].errorbar(range(3), est7[:, 0], yerr=1.96 * est7[:, 1], fmt='s', color=BLACK, ms=6.5, capsize=4, elinewidth=1)
for i in range(3):
    ax[1].text(i + 0.08, est7[i, 0], f'{est7[i, 0]:.3f}{star(est7[i, 2])}', fontsize=8.8, va='center')
ax[1].set_xticks(range(3)); ax[1].set_xticklabels([x[0] for x in per7])
ax[1].set_xlim(-0.5, 2.6); ax[1].set_ylabel('旱涝冲击泊松系数'); ax[1].set_title('(b) 分时期蠲赈回应弹性')

a = p.groupby('year').agg(cty=('relief_cty', 'sum'), dis=('disaster_n', 'sum'))
ax[2].plot(a.index, a.cty.rolling(5, center=True, min_periods=1).mean(), color=BLACK, lw=1.6, ls='-', label='蠲赈州县数（左轴）')
ax[2].set_ylabel('州县数（十八省合计）')
a2 = ax[2].twinx()
a2.plot(a.index, a.dis.rolling(5, center=True, min_periods=1).mean(), color=DARK, lw=1.5, ls='--', label='灾赈议论条目数（右轴）')
a2.spines['right'].set_visible(True); a2.set_ylabel('条目数（十八省合计）')
h1, l1 = ax[2].get_legend_handles_labels(); h2, l2 = a2.get_legend_handles_labels()
ax[2].legend(h1 + h2, l1 + l2, fontsize=8.3, loc='upper left')
ax[2].set_xlim(1840, 1911); ax[2].set_ylim(0, 1250); a2.set_ylim(30, 175)
ax[2].set_title('(c) 蠲赈规模与灾情议论走势')
fig.tight_layout()
save(fig, 'fig7_relief')

# ---------------- Fig 8: Capacity Gap ----------------
BL = ['m3', 'm2', 'm1', 'p1', 'p2']
p['eb'] = pd.cut(p.rel_tel, [-99, -21, -11, -1, 9, 99], labels=BL).astype(str)
for b_ in BL:
    p['s_' + b_] = p.shock * (p.eb == b_)
me = pf.fepois('relief_cty ~ ' + ' + '.join('s_' + b_ for b_ in BL) + ' | prov + year', data=p, vcov=cv)
ev = np.array([coef(me, 's_' + b_) for b_ in BL])

pre_p, post_p = p[p.post_tel == 0], p[p.post_tel == 1]
dw_res = {lab: [coef(pf.fepois('relief_cty ~ dry2 + wet2 | prov + year', data=s, vcov=cv), v) for v in ('dry2', 'wet2')]
          for lab, s in [('pre', pre_p), ('post', post_p)]}

cl_u = d[d.court_letter & d.prov.notna() & (d.nprov <= 3) & (d.year >= 1884)].copy()
K = {'foreign': '外交', 'military': '军务', 'disaster': '灾赈', 'fiscal': '财政', 'river': '河工', 'investigate': '参劾查办'}
use_sh = {k: float(cl_u[cl_u[k] == 1].dianji.mean()) for k in K}
use_all = float(cl_u.dianji.mean())

fig, ax = plt.subplots(1, 3, figsize=(12.4, 3.8))
ax[0].axhline(0, color=BLACK, lw=0.6); ax[0].axvline(2.5, color=MID, lw=0.8, ls=':')
ax[0].errorbar(range(5), ev[:, 0], yerr=1.96 * ev[:, 1], fmt='o-', color=BLACK, ms=4.8, lw=1.2, capsize=3, elinewidth=0.9)
for i in range(5):
    ax[0].text(i + 0.1, ev[i, 0] + 0.012, f'{ev[i, 0]:.3f}', fontsize=8.4)
ax[0].set_xticks(range(5))
ax[0].set_xticklabels(['前21年\n以上', '前11至\n20年', '前1至\n10年', '后0至\n9年', '后10年\n以上'], fontsize=8.3)
ax[0].set_xlim(-0.4, 4.7); ax[0].set_ylabel('旱涝冲击泊松系数')
ax[0].set_title('(a) 距电报通达年数的蠲赈弹性')

x = np.arange(2); w = 0.36
a0, a1 = np.array(dw_res['pre']), np.array(dw_res['post'])
ax[1].axhline(0, color=BLACK, lw=0.6)
ax[1].bar(x - w / 2, a0[:, 0], w, color=DARK, edgecolor=BLACK, lw=0.7, label='通电报前')
ax[1].bar(x + w / 2, a1[:, 0], w, color='white', edgecolor=BLACK, hatch='///', lw=0.9, label='通电报后')
ax[1].errorbar(x - w / 2, a0[:, 0], yerr=1.96 * a0[:, 1], fmt='none', ecolor=BLACK, capsize=3, elinewidth=0.8)
ax[1].errorbar(x + w / 2, a1[:, 0], yerr=1.96 * a1[:, 1], fmt='none', ecolor=BLACK, capsize=3, elinewidth=0.8)
ax[1].set_xticks(x); ax[1].set_xticklabels(['偏旱', '偏涝'])
ax[1].set_ylabel('泊松系数'); ax[1].set_title('(b) 旱灾与涝灾回应弹性')
ax[1].legend(fontsize=8.6, loc='upper left')

o = sorted(K, key=lambda k: use_sh[k])
v = [use_sh[k] * 100 for k in o]
ax[2].barh(range(6), v, color=[DARK if x_ > use_all * 100 else LIGHT for x_ in v], edgecolor=BLACK, lw=0.7, height=0.62)
ax[2].axvline(use_all * 100, color=BLACK, lw=0.9, ls='--')
for i, x_ in enumerate(v):
    ax[2].text(x_ + 1.2, i, f'{x_:.0f}%', va='center', fontsize=8.8)
ax[2].text(use_all * 100 + 1.2, 5.58, f'全部廷寄 {use_all * 100:.0f}%', fontsize=8.3)
ax[2].set_ylim(-0.6, 6.1); ax[2].set_yticks(range(6)); ax[2].set_yticklabels([K[k] for k in o])
ax[2].set_xlim(0, 76); ax[2].set_xlabel('电寄占该类廷寄比重（%）'); ax[2].set_title('(c) 电报使用分布（1884至1911年）')
fig.tight_layout()
save(fig, 'fig8_capacity')

print("All 8 monochrome figures saved successfully.")
