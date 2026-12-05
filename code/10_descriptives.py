# -*- coding: utf-8 -*-
"""10 描述性统计：语料构成、驿程与电报形势图、变量统计表。

输入 work/entries_analytic.pkl、work/panel.pkl、work/province_static.csv、data/investigation_cases.csv
输出 output/figures/fig1.png、fig2.png；output/tables/tab1_desc.{html,csv}；output/results/res_descriptives.json
"""
import json
import matplotlib.patheffects as pe
import matplotlib.patches as mp
import matplotlib.lines as ml
import geopandas as gpd

from common import *

d = load_analytic()
pan = load_panel()
S = load_static()
I = load_investigation()
R = Res()

R['n_entries'] = len(d)
R['n_char'] = int(d.n.sum())
R['n_cl'] = int(d.court_letter.sum())
R['n_open'] = int(d.open_edict.sum())
R['n_mem'] = int(d.memorial.sum())
R['n_gov'] = int(d.gov_mem.sum())
R['n_relief'] = int(d.relief.sum())
R['share_prov'] = float(d.prov1.notna().mean())
R['n_dianji'] = int(d.dianji.sum())

# ---------------- 图1 语料构成 ----------------
d['kind'] = np.where(d.court_letter, '廷寄（寄信上谕）',
                     np.where(d.open_edict, '明发上谕',
                              np.where(d.mem_local, '地方奏报及批答',
                                       np.where(d.memorial, '京官奏议及批答', '其他（任免、蠲恤、礼仪等）'))))
order = ['廷寄（寄信上谕）', '明发上谕', '地方奏报及批答', '京官奏议及批答', '其他（任免、蠲恤、礼仪等）']
ct = d.groupby(['year', 'kind']).size().unstack(fill_value=0)[order]

fig, ax = plt.subplots(1, 2, figsize=(11.5, 4.1), gridspec_kw={'width_ratios': [1.35, 1]})
cols = [RED, '#c98a7c', BLUE, '#8fa3bd', LIGHT]
ax[0].stackplot(ct.index, ct.T.values, labels=order, colors=cols, linewidth=0)
for x, lab in [(1851, '咸丰'), (1862, '同治'), (1875, '光绪'), (1909, '宣统')]:
    ax[0].axvline(x, color=INK, lw=0.5, ls=':')
    ax[0].text(x + 0.4, ct.sum(1).max() * 1.02, lab, fontsize=9, color=INK)
ax[0].text(1840.5, ct.sum(1).max() * 1.02, '道光', fontsize=9)
ax[0].set_xlim(1840, 1911)
ax[0].tick_params(axis='x', pad=7)
ax[0].set_ylabel('条目数')
ax[0].set_title('（a）《清实录》各年条目数及文书类型', pad=16)
ax[0].legend(loc='upper center', bbox_to_anchor=(0.5, -0.1), ncol=3, fontsize=8.8, handlelength=1.2, columnspacing=1.0)

cl = d[d.court_letter]
a = cl.groupby('year').agg(dj=('dianji', 'mean'), disc=('discretion', 'mean'))
ax[1].plot(a.index, a.disc.rolling(3, center=True, min_periods=1).mean() * 100, color=BLUE, lw=1.6,
           label='含“相机、酌量”等授权语的廷寄占比')
ax[1].plot(a.index, a.dj.rolling(3, center=True, min_periods=1).mean() * 100, color=RED, lw=1.6, ls='--',
           label='以“电寄”发出的廷寄占比')
ax[1].set_xlim(1840, 1911)
ax[1].set_ylabel('占当年廷寄的比重（%）')
ax[1].set_title('（b）廷寄的两种变化（三年移动平均）', pad=16)
ax[1].legend(loc='upper center', bbox_to_anchor=(0.5, -0.1), ncol=1, fontsize=8.8)
save(fig, 'fig1_corpus')

R['disc_1840_50'] = float(cl[cl.year <= 1850].discretion.mean())
R['disc_1864_74'] = float(cl[cl.year.between(1865, 1874)].discretion.mean())
R['disc_1885_1911'] = float(cl[cl.year >= 1885].discretion.mean())
R['dj_1894_1911'] = float(cl[cl.year >= 1894].dianji.mean())

# ---------------- 图2 驿路、驻地与电报通达 ----------------
pv = gpd.read_file(EXT / 'chgis_1911_provinces.geojson').to_crs(4326)
pv['prov'] = pv.NAME_PY.map({
    'Zhili': '直隶', 'Shandong': '山东', 'Shanxi': '山西', 'Henan': '河南', 'Jiangsu': '江苏', 'Anhui': '安徽',
    'Jiangxi': '江西', 'Zhejiang': '浙江', 'Fujian': '福建', 'Hubei': '湖北', 'Hunan': '湖南', 'Guangdong': '广东',
    'Guangxi': '广西', 'Sichuan': '四川', 'Yunnan': '云南', 'Guizhou': '贵州', 'Shaanxi': '陕西', 'Gansu': '甘肃',
    'Fengtian': '奉天', 'Jilin': '吉林', 'Heilongjiang': '黑龙江', 'Xinjiang': '新疆'})
pv = pv.merge(S[['prov', 'tel_year', 'route_km', 'lon', 'lat', 'capital']], on='prov', how='left')
pv['geometry'] = pv.geometry.buffer(0).simplify(0.03)

bins = [(1881, 1883, '#7a1f12', '1881—1883年'), (1884, 1886, '#c0604d', '1884—1886年'),
        (1887, 1890, '#e3ab9c', '1887—1890年'), (1891, 1897, '#f4e3dc', '1893—1897年')]
fig, ax = plt.subplots(figsize=(9.6, 6.6))
pv[pv.prov.isna()].plot(ax=ax, color='#f3f3f3', edgecolor='#bdbdbd', lw=0.4)
hs = []
for lo, hi, c, lab in bins:
    g = pv[pv.tel_year.between(lo, hi)]
    if len(g):
        g.plot(ax=ax, color=c, edgecolor='white', lw=0.6)
    hs.append(mp.Patch(color=c, label=lab))

gj = json.load(open(EXT / 'courier_routes.geojson', encoding='utf-8'))
for f in gj['features']:
    c = np.array(f['geometry']['coordinates'])
    ax.plot(c[:, 0], c[:, 1], color=BLUE, lw=0.7, alpha=0.75)

OFF = {'直隶': (-27, -19), '山东': (7, -13), '山西': (-27, 2), '安徽': (-2, 7), '江苏': (6, 0), '浙江': (7, -4),
       '江西': (5, -15), '湖北': (-27, 3), '湖南': (-30, -4), '贵州': (-6, -20)}
for r in S.itertuples():
    ax.plot(r.lon, r.lat, 'o', ms=3.2, color=INK, zorder=5)
    ax.annotate(f'{r.prov}\n{r.route_km:,.0f}', (r.lon, r.lat), xytext=OFF.get(r.prov, (4, 3)), textcoords='offset points',
                fontsize=7.6, color=INK, linespacing=1.05,
                path_effects=[pe.withStroke(linewidth=2.2, foreground='white')], zorder=6)
ax.plot(116.40, 39.91, marker='*', ms=13, color='#d4a017', markeredgecolor=INK, zorder=7)
ax.annotate('北京', (116.40, 39.91), xytext=(-22, 6), textcoords='offset points', fontsize=9, fontweight='bold',
            path_effects=[pe.withStroke(linewidth=2.2, foreground='white')])
ax.set_xlim(73, 135.5)
ax.set_ylim(17.5, 54)
ax.set_aspect(1.2)
ax.axis('off')
hs += [ml.Line2D([], [], color=BLUE, lw=1, label='主要驿路'),
       ml.Line2D([], [], marker='o', ls='', color=INK, ms=4, label='督抚驻地及距京驿程（公里）')]
ax.legend(handles=hs, loc='lower left', title='督抚驻地电报通达年份', fontsize=8.6, title_fontsize=9)
save(fig, 'fig2_map')

# ---------------- 表1 描述性统计 ----------------
cl = d[d.court_letter & d.prov.notna()]
gm = d[d.gov_mem & d.prov.notna()]
L = d[d.lag_min.notna() & d.prov.notna() & (d.court_letter | d.memorial) & (d.nprov <= 2)]
II = I[I.outcome != '未明']
rows = []


def add(panel, lab, s):
    s = pd.Series(s).dropna().astype(float)
    rows.append([panel, lab, f'{len(s):,}', fmt(s.mean()), fmt(s.std()), fmt(s.min(), 2), fmt(s.max(), 2)])


add('A. 条目层面：寄各省廷寄', '含授权语（相机、酌量、便宜等）', cl.discretion)
add('', '含督责语（务须、毋得、迅即等）', cl.command)
add('', '含问责威胁语（惟…是问、定行严参等）', cl.threat)
add('', '以电寄发出', cl.dianji)
add('', '条目字数', cl.n)
add('B. 条目层面：督抚奏报及批答', '获准（从之、允之、如所请行等）', gm.approve)
add('', '被驳（毋庸议、不准行等）', gm.reject)
add('', '报闻、知道了', gm.inform)
add('', '下部议', gm.refer)
add('C. 条目层面：信息时滞', '事件日至上谕日的天数', L.lag_min)
add('D. 查办案件', '查办结论为开脱', II.clear)
add('', '查办结论为严惩（革职及以上）', II.pun)
add('', '查办人为现任督抚', II.is_gov)
add('', '查办督抚已在任年数', II.tenure)
p18 = pan[pan.prov.isin(P18)]
add('E. 省—年面板（18 省，1840—1911）', '蠲缓赈贷条目数', p18.relief_n)
add('', '“有人奏”参劾条目数', p18.youren_n)
add('', '夏季 PDSI（旱涝指数）', p18.pdsi)
add('', '“失守、克复”类战事条目数', p18.shishou_n)
add('F. 省级特征（22 省区）', '省城距京驿程（公里）', S.route_km)
add('', '督抚驻地电报通达年份', S.tel_year)

T = pd.DataFrame(rows, columns=['', '变量', '观测值', '均值', '标准差', '最小值', '最大值'])
dftable(T, '表1　主要变量的描述性统计',
        '条目层面变量除字数、天数外均为 0/1 指标，均值即比重。廷寄、督抚奏报样本限于能够归属到具体省份的条目。'
        'PDSI 取自 Cook 等（2010）季风亚洲干旱图集，按 1911 年省界内格点取均值。', 'tab1_desc', left=2)
R['lag_med'] = float(L.lag_min.median())
R['lag_n'] = len(L)
R.dump('res_descriptives')
print(T.to_string())
print(dict(R))