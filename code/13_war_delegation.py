# -*- coding: utf-8 -*-
"""13 战争、授权与督抚议价能力：战事越紧，授权越多，批答越宽。

输入 work/entries_analytic.pkl
输出 fig5、tab5_war、output/results/res_war.json
"""
import pyfixest as pf

from common import *

R = Res()
cv = {'CRV1': 'prov'}
# 新疆 1884 年建省；甲午以后另有战事，故截至 1894 年
d = load_analytic()
d = d[d.prov.notna() & (d.prov != '新疆') & (d.year <= 1894)].copy()

ws = d.drop_duplicates('prov').set_index('prov').war_share
med = ws.median()
R['war_share'] = ws.sort_values().round(3).to_dict()
R['med'] = float(med)
d['hi'] = (d.war_share >= med).astype(int)
R['hi_provs'] = sorted(ws[ws >= med].index.tolist())
R['lo_provs'] = sorted(ws[ws < med].index.tolist())

py = d.groupby(['prov', 'year']).shishou.sum().rename('sh').reset_index()
d = d.merge(py, on=['prov', 'year'])
d['lsh'] = np.log1p(d.sh)
py1 = py.assign(year=py.year + 1, lsh_l1=np.log1p(py.sh))[['prov', 'year', 'lsh_l1']]
d = d.merge(py1, on=['prov', 'year'], how='left')
d['lsh_l1'] = d.lsh_l1.fillna(0).where(d.year > 1840)          # 上年战事
d['hi_war'] = d.hi * d.year.between(1851, 1864)
d['hi_post'] = d.hi * (d.year >= 1865)
d['ws_war'] = d.war_share * d.year.between(1851, 1864) * 10
d['ws_post'] = d.war_share * (d.year >= 1865) * 10
for c in ['discretion', 'command', 'threat', 'approve', 'reject', 'military', 'fiscal', 'foreign', 'personnel']:
    d[c] = d[c].astype(int)

cl = d[d.court_letter & (d.nprov <= 3)]
gm = d[d.gov_mem]
X1 = 'military + fiscal + foreign + loglen'
X2 = 'military + fiscal + foreign + personnel + loglen'
ms = [pf.feols(f'discretion ~ lsh + {X1} | prov + year', data=cl, vcov=cv),
      pf.feols(f'discretion ~ lsh + lsh_l1 + {X1} | prov + year', data=cl, vcov=cv),
      pf.feols(f'discretion ~ hi_war + hi_post + {X1} | prov + year', data=cl, vcov=cv),
      pf.feols(f'threat ~ hi_war + hi_post + {X1} | prov + year', data=cl, vcov=cv),
      pf.feols(f'approve ~ lsh + {X2} | prov + year', data=gm, vcov=cv),
      pf.feols(f'approve ~ hi_war + hi_post + {X2} | prov + year', data=gm, vcov=cv),
      pf.feols(f'approve ~ ws_war + ws_post + {X2} | prov + year', data=gm, vcov=cv),
      pf.feols(f'reject ~ hi_war + hi_post + {X2} | prov + year', data=gm, vcov=cv)]
regtable(ms, ['授权语', '授权语', '授权语', '问责威胁语', '获准', '获准', '获准', '被驳'],
         {'lsh': 'ln（1+本省当年战事条目数）', 'lsh_l1': 'ln（1+本省上年战事条目数）',
          'hi_war': '重战区 × 战时（1851—1864）', 'hi_post': '重战区 × 战后（1865—1894）',
          'ws_war': '战事暴露度 × 战时', 'ws_post': '战事暴露度 × 战后'},
         [('事由与篇幅控制变量', ['是'] * 8), ('省份、年份固定效应', ['是'] * 8)],
         '表5　战争、授权与督抚议价能力：1840—1894 年',
         '战事暴露度为 1851—1868 年涉及该省的条目中“失守、克复、陷”类条目所占比重（回归中以 10 个百分点为单位），'
         '重战区为暴露度不低于中位数的省份。基期为 1840—1850 年。样本不含新疆。括号内为省份层面聚类的稳健标准误（21 个聚类）。',
         'tab5_war', depvar='被解释变量', groups=[('寄各省廷寄', 4), ('督抚奏报的批答', 4)])

ms0 = ms
ms = [ms0[0]] + ms0[2:]
R['disc_lsh_b'] = coef(ms0[1], 'lsh')
R['disc_lsh_l1'] = coef(ms0[1], 'lsh_l1')
R['corr_lsh_l1'] = float(cl[['lsh', 'lsh_l1']].corr().iloc[0, 1])
for k, m, v in [('disc_lsh', ms[0], 'lsh'), ('disc_war', ms[1], 'hi_war'), ('disc_post', ms[1], 'hi_post'),
                ('thr_war', ms[2], 'hi_war'), ('thr_post', ms[2], 'hi_post'), ('app_lsh', ms[3], 'lsh'),
                ('app_war', ms[4], 'hi_war'), ('app_post', ms[4], 'hi_post'), ('app_ws_war', ms[5], 'ws_war'),
                ('app_ws_post', ms[5], 'ws_post'), ('rej_war', ms[6], 'hi_war'), ('rej_post', ms[6], 'hi_post')]:
    R[k] = coef(m, v)

# ---------------- 图5 ----------------
per = [('1851—1856', 1851, 1856), ('1857—1860', 1857, 1860), ('1861—1864', 1861, 1864), ('1865—1868', 1865, 1868),
       ('1869—1874', 1869, 1874), ('1875—1884', 1875, 1884), ('1885—1894', 1885, 1894)]
g = gm.copy()
for i, (lab, lo, hi) in enumerate(per):
    g[f'h{i}'] = g.hi * g.year.between(lo, hi)
m = pf.feols('approve ~ ' + ' + '.join(f'h{i}' for i in range(7)) + f' + {X2} | prov + year', data=g, vcov=cv)
e = np.array([coef(m, f'h{i}') for i in range(7)])
R['es'] = {per[i][0]: e[i].tolist() for i in range(7)}

fig, ax = plt.subplots(1, 3, figsize=(12.8, 3.9))
a = gm.assign(grp=np.where(gm.hi == 1, '重战区', '其他省份'),
              pb=pd.cut(gm.year, [1839, 1850, 1856, 1860, 1864, 1868, 1874, 1884, 1894],
                        labels=['1840—\n1850'] + [x[0].replace('—', '—\n') for x in per])
              ).groupby(['pb', 'grp'], observed=True).approve.mean().unstack() * 100
ax[0].plot(range(8), a['重战区'], 'o-', color=RED, lw=1.5, ms=4.5, label='重战区省份')
ax[0].plot(range(8), a['其他省份'], 's--', color=BLUE, lw=1.5, ms=4.5, label='其他省份')
ax[0].axvspan(0.5, 3.5, color=LIGHT, alpha=0.5, lw=0)
ax[0].text(2, a.values.max() * 1.02, '太平天国战争', ha='center', fontsize=8.8)
ax[0].set_xticks(range(8))
ax[0].set_xticklabels(a.index, fontsize=7.8)
ax[0].set_ylabel('督抚奏请获准的比重（%）')
ax[0].set_title('（a）奏请获准率：两类省份')
ax[0].legend(fontsize=9, loc='lower right')

ax[1].axhline(0, color=INK, lw=0.6)
ax[1].axvspan(-0.5, 2.5, color=LIGHT, alpha=0.5, lw=0)
ax[1].errorbar(range(7), e[:, 0] * 100, yerr=1.96 * e[:, 1] * 100, fmt='o-', color=RED, ms=4.5, lw=1.2,
               capsize=3, elinewidth=0.9)
ax[1].set_xticks(range(7))
ax[1].set_xticklabels([x[0].replace('—', '—\n') for x in per], fontsize=7.8)
ax[1].set_ylabel('重战区 − 其他省份（百分点）')
ax[1].set_title('（b）获准率差距的分期估计（基期 1840—1850）')

b = cl.groupby(['prov', 'year']).agg(disc=('discretion', 'mean'), n=('discretion', 'size'), sh=('sh', 'first')).reset_index()
b = b[b.n >= 5]
b['sb'] = pd.cut(b.sh, [-1, 0, 2, 5, 15, 500], labels=['0', '1—2', '3—5', '6—15', '16 以上'])
t = b.groupby('sb', observed=True).disc.agg(['mean', 'sem', 'size'])
ax[2].bar(range(5), t['mean'] * 100, color=BLUE, width=0.62)
ax[2].errorbar(range(5), t['mean'] * 100, yerr=1.96 * t['sem'] * 100, fmt='none', ecolor=INK, capsize=3, elinewidth=0.8)
for i in range(5):
    ax[2].text(i, 1.2, f'n={t["size"].iloc[i]}', ha='center', fontsize=8.2, color='white')
ax[2].set_xticks(range(5))
ax[2].set_xticklabels(t.index)
ax[2].set_xlabel('本省当年“失守、克复”类条目数')
ax[2].set_ylabel('廷寄含授权语的比重（%）')
ax[2].set_title('（c）战事越紧，授权越多（省—年）')
fig.tight_layout()
save(fig, 'fig5_war')

R['disc_bins'] = {str(k): float(v) for k, v in t['mean'].items()}
R['app_tab'] = {str(k).replace('\n', ''): v for k, v in a.round(1).to_dict('index').items()}
R['n_cl'] = len(cl)
R['n_gm'] = len(gm)
R.dump('res_war')
print(dict(R))