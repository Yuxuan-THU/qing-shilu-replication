# -*- coding: utf-8 -*-
"""12 参劾—查办—覆奏的监督闭环：谁查办、查谁、结论如何；“有人奏”的密度与距离。

输入 data/investigation_cases.csv、work/panel.pkl、work/province_static.csv
输出 fig4、tab4_invest、tab3_firealarm、output/results/res_supervision.json
"""
import pyfixest as pf

from common import *

I0 = load_investigation()
S = load_static().set_index('prov')
pan = load_panel()
R = Res()

R['n_all'] = len(I0)
R['outcome_all'] = I0.outcome.value_counts().to_dict()
I = I0[I0.outcome != '未明'].copy()
I['rank2'] = I['rank'].fillna('不明')
I['low'] = (I.rank2 == '州县').astype(int)
I['gent'] = (I.rank2 == '绅吏').astype(int)
I['mid'] = I.rank2.isin(['司道', '府厅']).astype(int)
I['wu'] = (I.rank2 == '武职').astype(int)
I['lten'] = np.log1p(I.tenure)
I['ten2'] = (I.tenure >= 2).astype(float).where(I.tenure.notna())
I['is_gov'] = I.is_gov.astype(int)
I['anon'] = I.anon.astype(int)
I['led'] = np.log(I.n_edict)
I['dec'] = (I.year // 10 * 10).astype(str)
g = I[I.is_gov == 1].copy()
R['n'] = len(I)
R['n_gov'] = len(g)
R['clear'] = float(I.clear.mean())
R['pun'] = float(I.pun.mean())
R['light'] = float((I.outcome == '轻处').mean())

X = 'low + mid + wu + gent + anon + led'
ms = [pf.feols(f'clear ~ is_gov + {X} | dec', data=I, vcov='hetero'),
      pf.feols(f'clear ~ lten + {X} | dec', data=g, vcov={'CRV1': 'inv_name'}),
      pf.feols(f'clear ~ ten2 + {X} | dec + prov', data=g, vcov={'CRV1': 'inv_name'}),
      pf.feols(f'clear ~ lten + {X} | dec + inv_name', data=g, vcov={'CRV1': 'inv_name'}),
      pf.feols(f'pun ~ is_gov + {X} | dec', data=I, vcov='hetero'),
      pf.feols(f'pun ~ lten + {X} | dec', data=g, vcov={'CRV1': 'inv_name'})]
regtable(ms, ['全部案件', '督抚查办', '督抚查办', '督抚查办', '全部案件', '督抚查办'],
         {'is_gov': '查办人为现任督抚', 'lten': 'ln（1+查办督抚在任年数）', 'ten2': '查办督抚在任满两年',
          'low': '被参者：州县官', 'mid': '被参者：司道府厅', 'wu': '被参者：武职', 'gent': '被参者：绅衿胥吏',
          'anon': '匿名参劾（“有人奏”）', 'led': 'ln（谕旨字数）'},
         [('年代固定效应', ['是'] * 6), ('省份固定效应', ['否', '否', '是', '否', '否', '否']),
          ('督抚个人固定效应', ['否', '否', '否', '是', '否', '否'])],
         '表4　谁查办、查谁与查办结论：线性概率模型',
         '样本为“参劾—著查—寻奏”闭环完整、且覆奏结论可判定的案件。开脱指“查无实据、并无其事、应毋庸议”等；'
         '严惩指革职、降调、治罪等。被参者身份的参照组为身份不明或其他。第（1）（5）列为异方差稳健标准误，其余各列按查办督抚聚类。',
         'tab4_invest', depvar='被解释变量', groups=[('结论为开脱', 4), ('结论为严惩', 2)])
for k, m, v in [('gov', ms[0], 'is_gov'), ('lten', ms[1], 'lten'), ('ten2', ms[2], 'ten2'), ('lten_fe', ms[3], 'lten'),
                ('low', ms[0], 'low'), ('low_pun', ms[4], 'low'), ('anon_gov', ms[1], 'anon'),
                ('mid', ms[0], 'mid'), ('low_g', ms[1], 'low'), ('lten_pun', ms[5], 'lten')]:
    R[k] = coef(m, v)

# ---------------- 表3 “火警”密度与距离 ----------------
p = pan[pan.prov.isin(P18)].copy()
p['ldc'] = p.ldist - p.ldist.mean()
p['pt_ld'] = p.post_tel * p.ldc
p['lgm'] = np.log1p(p.gm_n)
cv = {'CRV1': 'prov'}
m3 = [pf.fepois('youren_n ~ ldist + all_mil | year', data=p, vcov=cv),
      pf.fepois('youren_n ~ ldist + lgm + all_mil | year', data=p, vcov=cv),
      pf.fepois('youren_n ~ post_tel + all_mil | prov + year', data=p, vcov=cv),
      pf.fepois('youren_n ~ post_tel + pt_ld + all_mil | prov + year', data=p, vcov=cv)]
regtable(m3, ['截面差异', '截面差异', '双重差分', '双重差分'],
         {'ldist': 'ln（距京驿程）', 'lgm': 'ln（1+督抚奏报条数）', 'post_tel': '电报通达',
          'pt_ld': '电报通达 × ln（距京驿程）', 'all_mil': '军务条目占比'},
         [('年份固定效应', ['是'] * 4), ('省份固定效应', ['否', '否', '是', '是'])],
         '表3　“火警”有多密：各省被“有人奏”参劾的次数（泊松回归）',
         '被解释变量为省—年层面涉及该省的“有人奏”参劾条目数，样本为关内 18 省 1840—1911 年。括号内为省份层面聚类的稳健标准误。',
         'tab3_firealarm', depvar='被解释变量：参劾条目数')
R['fa_ld'] = coef(m3[0], 'ldist')
R['fa_ld2'] = coef(m3[1], 'ldist')
R['fa_tel'] = coef(m3[2], 'post_tel')
R['fa_tot'] = p.groupby('prov').youren_n.sum().to_dict()

# ---------------- 图4 ----------------
fig, ax = plt.subplots(1, 3, figsize=(12.8, 3.9))
order = ['严惩', '轻处', '开脱']
cols = {'严惩': RED, '轻处': '#d9a79c', '开脱': BLUE}
lab = {'严惩': '严惩（革职、降调、治罪）', '轻处': '轻处（议处、申饬、撤差）', '开脱': '开脱（查无实据、毋庸议）'}


def stacked(a, tab, ttl, ns):
    left = np.zeros(len(tab))
    for o in order:
        a.barh(range(len(tab)), tab[o] * 100, left=left, color=cols[o], edgecolor='white', lw=0.6, label=lab[o])
        for i, v in enumerate(tab[o] * 100):
            a.text(left[i] + v / 2, i, f'{v:.0f}', ha='center', va='center', fontsize=8.6,
                   color='white' if o != '轻处' else INK)
        left += tab[o].values * 100
    a.set_yticks(range(len(tab)))
    a.set_yticklabels([f'{k}\n(n={n})' for k, n in zip(tab.index, ns)], fontsize=8.8)
    a.invert_yaxis()
    a.set_xlim(0, 100)
    a.set_xlabel('占比（%）')
    a.set_title(ttl)


rk = I[I.rank2 != '不明'].copy()
rk['rk'] = rk.rank2.map({'司道': '司道', '府厅': '府厅', '州县': '州县', '武职': '武职', '绅吏': '绅衿胥吏'})
t1 = pd.crosstab(rk.rk, rk.outcome, normalize='index').loc[['司道', '府厅', '州县', '武职', '绅衿胥吏'], order]
stacked(ax[0], t1, '（a）按被参者身份', rk.rk.value_counts().loc[t1.index])
g['tb'] = pd.cut(g.tenure, [-1, 1, 2, 4, 30], labels=['不满 1 年', '1—2 年', '2—4 年', '4 年以上'])
t2 = pd.crosstab(g.tb, g.outcome, normalize='index')[order]
stacked(ax[1], t2, '（b）按查办督抚的在任时间', g.tb.value_counts().loc[t2.index])
I['pb'] = pd.cut(I.year, [1839, 1850, 1861, 1874, 1884, 1894, 1911],
                 labels=['1840—1850', '1851—1861', '1862—1874', '1875—1884', '1885—1894', '1895—1911'])
t3 = pd.crosstab(I.pb, I.outcome, normalize='index')[order]
stacked(ax[2], t3, '（c）按时期', I.pb.value_counts().loc[t3.index])
h, l = ax[0].get_legend_handles_labels()
fig.legend(h, l, loc='lower center', ncol=3, fontsize=9, bbox_to_anchor=(0.5, -0.07))
fig.tight_layout()
save(fig, 'fig4_invest')

R['by_rank'] = t1.round(3).to_dict('index')
R['by_ten'] = {str(k): v for k, v in t2.round(3).to_dict('index').items()}
R['by_per'] = {str(k): v for k, v in t3.round(3).to_dict('index').items()}
R.dump('res_supervision')
print(dict(R))