# -*- coding: utf-8 -*-
"""15 旱涝冲击与蠲缓赈济的回应性：蠲赈规模是否跟着旱涝走，电报通达后有没有变化。

输入 work/entries_analytic.pkl、work/panel.pkl
输出 fig7、tab8_relief、output/results/res_relief.json
"""
import pyfixest as pf

from common import *

d = load_analytic()
pan = load_panel()
R = Res()
cv = {'CRV1': 'prov'}

# 蠲赈条目涉及的州县数（条目层面已按所列州县清点，缺失时以概数换算）
r = d[d.relief & d.prov.notna()].copy()
pan = pan.merge(r.groupby(['prov', 'year']).relief_county_n.sum().rename('relief_cty').reset_index(),
                on=['prov', 'year'], how='left')
pan['relief_cty'] = pan.relief_cty.fillna(0)
pan = pan.sort_values(['prov', 'year'])
pan['dry'] = (-pan.pdsi).clip(lower=0)
pan['wet'] = pan.pdsi.clip(lower=0)
for c in ['dry', 'wet', 'absp']:
    pan['L' + c] = pan.groupby('prov')[c].shift(1)
pan['shock'] = pan.absp + pan.Labsp

p = pan[pan.prov.isin(P18)].copy()
p['p2'] = p.year.between(1865, 1884).astype(int)
p['p3'] = (p.year >= 1885).astype(int)
p['s_p2'] = p.shock * p.p2
p['s_p3'] = p.shock * p.p3
p['s_tel'] = p.shock * p.post_tel
p['lwar'] = np.log1p(p.shishou_n)
p['s_war'] = p.shock * p.lwar
p['s_ld'] = p.shock * (p.ldist - p.ldist.mean())

ms = [pf.fepois('disaster_n ~ dry + wet + Ldry + Lwet | prov + year', data=p, vcov=cv),
      pf.fepois('relief_n ~ dry + wet + Ldry + Lwet | prov + year', data=p, vcov=cv),
      pf.fepois('relief_cty ~ dry + wet + Ldry + Lwet | prov + year', data=p, vcov=cv),
      pf.fepois('relief_cty ~ shock + s_p2 + s_p3 | prov + year', data=p, vcov=cv),
      pf.fepois('relief_cty ~ shock + s_tel + post_tel + s_p3 | prov + year', data=p, vcov=cv),
      pf.fepois('relief_cty ~ shock + s_war + lwar + s_ld | prov + year', data=p, vcov=cv)]
regtable(ms, ['灾情条目数', '蠲赈条目数', '蠲赈州县数', '蠲赈州县数', '蠲赈州县数', '蠲赈州县数'],
         {'dry': '当年偏旱程度', 'wet': '当年偏涝程度', 'Ldry': '上年偏旱程度', 'Lwet': '上年偏涝程度',
          'shock': '旱涝冲击（当年与上年 |PDSI| 之和）', 's_p2': '旱涝冲击 × 1865—1884 年', 's_p3': '旱涝冲击 × 1885—1911 年',
          's_tel': '旱涝冲击 × 电报通达', 'post_tel': '电报通达', 's_war': '旱涝冲击 × ln（1+战事条目数）',
          'lwar': 'ln（1+战事条目数）', 's_ld': '旱涝冲击 × ln（距京驿程）'},
         [('省份、年份固定效应', ['是'] * 6)],
         '表8　旱涝冲击与朝廷蠲缓赈济：省—年面板泊松回归',
         '样本为关内 18 省 1840—1911 年。偏旱（偏涝）程度为夏季 PDSI 负值（正值）部分的绝对值。'
         '蠲赈条目指实录中以“蠲缓、缓徵、赈、贷、抚恤、豁免”等起首的恩恤记录，州县数按条目所列州县清点，'
         '未逐一开列者以其概数换算。括号内为省份层面聚类的稳健标准误（18 个聚类）。',
         'tab8_relief', depvar='被解释变量')
for k, m, v in [('dis_dry', ms[0], 'dry'), ('dis_wet', ms[0], 'wet'), ('n_dry', ms[1], 'dry'), ('n_wet', ms[1], 'wet'),
                ('c_dry', ms[2], 'dry'), ('c_wet', ms[2], 'wet'), ('c_Ldry', ms[2], 'Ldry'), ('c_Lwet', ms[2], 'Lwet'),
                ('shock', ms[3], 'shock'), ('s_p2', ms[3], 's_p2'), ('s_p3', ms[3], 's_p3'),
                ('s_tel', ms[4], 's_tel'), ('s_p3b', ms[4], 's_p3'), ('s_war', ms[5], 's_war'), ('s_ld', ms[5], 's_ld')]:
    R[k] = coef(m, v)
R['n_relief'] = int(d.relief.sum())
R['cty_mean'] = float(p.relief_cty.mean())
R['rel_mean'] = float(p.relief_n.mean())

# ---------------- 图7 ----------------
fig, ax = plt.subplots(1, 3, figsize=(12.8, 3.9))
p['ratio'] = p.relief_cty / p.groupby('prov').relief_cty.transform('mean')
p['pb'] = pd.cut(p.pdsi, [-9, -2, -1, -0.33, 0.33, 1, 2, 9],
                 labels=['≤−2\n重旱', '−2至−1', '−1至−0.3', '正常', '0.3至1', '1至2', '≥2\n重涝'])
t = p.groupby('pb', observed=True).ratio.agg(['mean', 'sem', 'size'])
ax[0].bar(range(7), t['mean'], color=[RED, '#c98a7c', '#e6c9c1', LIGHT, '#c2cddc', '#8fa3bd', BLUE], edgecolor='white')
ax[0].errorbar(range(7), t['mean'], yerr=1.96 * t['sem'], fmt='none', ecolor=INK, capsize=3, elinewidth=0.8)
ax[0].axhline(1, color=INK, lw=0.6, ls=':')
ax[0].set_xticks(range(7))
ax[0].set_xticklabels(t.index, fontsize=8.2)
ax[0].set_xlabel('当年夏季 PDSI')
ax[0].set_ylabel('蠲赈州县数 / 本省历年均值')
ax[0].set_title('（a）旱涝越重，蠲赈越多')
R['bins'] = {str(k).replace('\n', ''): [float(a), int(n)] for k, a, n in zip(t.index, t['mean'], t['size'])}

per = [('1840—1864', 1840, 1864), ('1865—1884', 1865, 1884), ('1885—1911', 1885, 1911)]
est = []
for lab, lo, hi in per:
    m = pf.fepois('relief_cty ~ shock | prov + year', data=p[p.year.between(lo, hi)], vcov=cv)
    est.append(coef(m, 'shock'))
est = np.array(est)
R['by_per'] = {per[i][0]: est[i].tolist() for i in range(3)}
ax[1].axhline(0, color=INK, lw=0.6)
ax[1].errorbar(range(3), est[:, 0], yerr=1.96 * est[:, 1], fmt='s', color=RED, ms=7, capsize=4, elinewidth=1)
for i in range(3):
    ax[1].text(i + 0.08, est[i, 0], f'{est[i, 0]:.3f}{star(est[i, 2])}', fontsize=9, va='center')
ax[1].set_xticks(range(3))
ax[1].set_xticklabels([x[0] for x in per])
ax[1].set_xlim(-0.5, 2.6)
ax[1].set_ylabel('旱涝冲击的泊松系数（95% 置信区间）')
ax[1].set_title('（b）回应弹性分时期估计')

a = p.groupby('year').agg(cty=('relief_cty', 'sum'), dis=('disaster_n', 'sum'), ab=('absp', 'mean'))
ax[2].plot(a.index, a.cty.rolling(5, center=True, min_periods=1).mean(), color=RED, lw=1.5, label='蠲赈涉及州县数（左轴）')
ax[2].set_ylabel('州县数（18 省合计）')
a2 = ax[2].twinx()
a2.plot(a.index, a.dis.rolling(5, center=True, min_periods=1).mean(), color=BLUE, lw=1.5, ls='--', label='提及灾赈的条目数（右轴）')
a2.spines['right'].set_visible(True)
a2.set_ylabel('条目数（18 省合计）')
h1, l1 = ax[2].get_legend_handles_labels()
h2, l2 = a2.get_legend_handles_labels()
ax[2].legend(h1 + h2, l1 + l2, fontsize=8.6, loc='upper left')
ax[2].set_xlim(1840, 1911)
ax[2].set_ylim(0, 1250)
a2.set_ylim(30, 175)
ax[2].set_title('（c）蠲赈规模与灾情议论（五年移动平均）')
fig.tight_layout()
save(fig, 'fig7_relief')

R['tr'] = p.groupby(pd.cut(p.year, [1839, 1864, 1884, 1911], labels=['1840-64', '1865-84', '1885-1911']),
                    observed=True)[['relief_n', 'relief_cty', 'disaster_n']].mean().round(2).to_dict('index')
R.dump('res_relief')
print(dict(R))