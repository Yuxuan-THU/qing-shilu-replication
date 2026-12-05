# -*- coding: utf-8 -*-
"""16 信息能力不等于国家能力：电报通达后的蠲赈回应性、“知”与“行”、电报用于何事。

输入 work/entries_analytic.pkl、work/panel.pkl、data/investigation_cases.csv、work/province_static.csv
输出 fig8、tab9_capacity、tab10_knowdo、tab11_teleuse、output/results/res_capacity.json
"""
import pyfixest as pf

from common import *

d = load_analytic()
pan = load_panel()
R = Res()
cv = {'CRV1': 'prov'}

# ---------------- 蠲赈州县数与“实质蠲赈”（蠲免、赈贷，不含单纯缓徵） ----------------
r = d[d.relief & d.prov.notna()].copy()
parts = pd.concat([r.groupby(['prov', 'year']).relief_county_n.sum().rename('relief_cty'),
                   (r.relief_county_n * r.relief_substantive).groupby([r.prov, r.year]).sum().rename('cty_sub')],
                  axis=1).reset_index()
pan = pan.merge(parts, on=['prov', 'year'], how='left')
pan[['relief_cty', 'cty_sub']] = pan[['relief_cty', 'cty_sub']].fillna(0)
pan = pan.sort_values(['prov', 'year'])
pan['dry'] = (-pan.pdsi).clip(lower=0)
pan['wet'] = pan.pdsi.clip(lower=0)
for c in ['dry', 'wet', 'absp']:
    pan['L' + c] = pan.groupby('prov')[c].shift(1)
pan['shock'] = pan.absp + pan.Labsp
pan['dry2'] = pan.dry + pan.Ldry
pan['wet2'] = pan.wet + pan.Lwet

p = pan[pan.prov.isin(P18)].copy()
for k in ['shock', 'dry2', 'wet2']:
    p[k + '_t'] = p[k] * p.post_tel
pre, post = p[p.post_tel == 0], p[p.post_tel == 1]
F = 'shock + shock_t + post_tel | prov + year'

ms = [pf.fepois('relief_cty ~ shock | prov + year', data=pre, vcov=cv),
      pf.fepois('relief_cty ~ shock | prov + year', data=post, vcov=cv),
      pf.fepois(f'relief_cty ~ {F}', data=p, vcov=cv),
      pf.fepois(f'cty_sub ~ {F}', data=p, vcov=cv),
      pf.fepois(f'relief_n ~ {F}', data=p, vcov=cv),
      pf.fepois('relief_cty ~ dry2 + wet2 + dry2_t + wet2_t + post_tel | prov + year', data=p, vcov=cv)]
regtable(ms, ['蠲赈州县数', '蠲赈州县数', '蠲赈州县数', '实质蠲赈州县数', '蠲赈条目数', '蠲赈州县数'],
         {'shock': '旱涝冲击（当年与上年 |PDSI| 之和）', 'shock_t': '旱涝冲击 × 电报通达',
          'dry2': '偏旱程度（当年与上年之和）', 'wet2': '偏涝程度（当年与上年之和）',
          'dry2_t': '偏旱程度 × 电报通达', 'wet2_t': '偏涝程度 × 电报通达', 'post_tel': '电报通达'},
         [('样本', ['通电报前', '通电报后', '全部', '全部', '全部', '全部']), ('省份、年份固定效应', ['是'] * 6)],
         '表9　电报通达前后的蠲赈回应性：省—年面板泊松回归',
         '样本为关内 18 省 1840—1911 年。实质蠲赈指以蠲免、豁免、赈、贷、抚恤等起首的条目，不含单纯缓徵。'
         '偏旱（偏涝）程度为夏季 PDSI 负值（正值）部分的绝对值。括号内为省份层面聚类的稳健标准误（18 个聚类）。',
         'tab9_capacity', depvar='被解释变量')
for k, m, v in [('pre', ms[0], 'shock'), ('post', ms[1], 'shock'), ('int_cty', ms[2], 'shock_t'),
                ('int_sub', ms[3], 'shock_t'), ('int_n', ms[4], 'shock_t'), ('dry2', ms[5], 'dry2'),
                ('wet2', ms[5], 'wet2'), ('dry2_t', ms[5], 'dry2_t'), ('wet2_t', ms[5], 'wet2_t')]:
    R[k] = coef(m, v)
R['n_pre'] = int(ms[0]._N)
R['n_post'] = int(ms[1]._N)
R['means'] = p.groupby('post_tel')[['relief_cty', 'cty_sub', 'relief_n', 'disaster_n']].mean().round(2).to_dict('index')

BL = ['m3', 'm2', 'm1', 'p1', 'p2']
p['eb'] = pd.cut(p.rel_tel, [-99, -21, -11, -1, 9, 99], labels=BL).astype(str)
for b in BL:
    p['s_' + b] = p.shock * (p.eb == b)
me = pf.fepois('relief_cty ~ ' + ' + '.join('s_' + b for b in BL) + ' | prov + year', data=p, vcov=cv)
ev = np.array([coef(me, 's_' + b) for b in BL])
R['event'] = {b: ev[i].tolist() for i, b in enumerate(BL)}

dw = {}
for lab, s in [('pre', pre), ('post', post)]:
    m = pf.fepois('relief_cty ~ dry2 + wet2 | prov + year', data=s, vcov=cv)
    dw[lab] = [coef(m, 'dry2'), coef(m, 'wet2')]
R['drywet'] = dw

# ---------------- “知”与“行”：灾情奏报、灾赈议论与蠲赈对旱涝的弹性 ----------------
dz = d[d.disaster & ~d.relief & d.prov.notna()].copy()
kn = pd.concat([dz.groupby(['prov', 'year']).size().rename('dz_n'),
                dz[dz.gov_mem].groupby(['prov', 'year']).size().rename('dmem_n'),
                dz.groupby(['prov', 'year']).exhort.sum().rename('exh_n')], axis=1).reset_index()
p = p.merge(kn, on=['prov', 'year'], how='left')
p[['dz_n', 'dmem_n', 'exh_n']] = p[['dz_n', 'dmem_n', 'exh_n']].fillna(0)
pre, post = p[p.post_tel == 0], p[p.post_tel == 1]

KD = {'dmem_n': '督抚的灾情奏报条数', 'dz_n': '议及灾赈的记事条数（不含蠲赈条目）',
      'exh_n': '其中含督责语的条数', 'relief_cty': '蠲赈州县数', 'cty_sub': '实质蠲赈州县数'}
rows = []
R['kd'] = {}


def cell(c):
    return f'{c[0]:.3f}{star(c[2])}', f'({c[1]:.3f})'


for y, lab in KD.items():
    c0 = coef(pf.fepois(f'{y} ~ shock | prov + year', data=pre, vcov=cv), 'shock')
    c1 = coef(pf.fepois(f'{y} ~ shock | prov + year', data=post, vcov=cv), 'shock')
    c2 = coef(pf.fepois(f'{y} ~ {F}', data=p, vcov=cv), 'shock_t')
    w1 = coef(pf.fepois(f'{y} ~ dry2 + wet2 | prov + year', data=post, vcov=cv), 'wet2')
    R['kd'][y] = {'pre': c0, 'post': c1, 'int': c2, 'wet_post': w1,
                  'mean': p.groupby('post_tel')[y].mean().round(2).tolist()}
    rows.append([lab, f'{pre[y].mean():.2f}', f'{post[y].mean():.2f}'] + [cell(c)[0] for c in (c0, c1, c2, w1)])
    rows.append(['', '', ''] + [cell(c)[1] for c in (c0, c1, c2, w1)])
dftable(pd.DataFrame(rows, columns=['被解释变量', '通电报前均值', '通电报后均值', '通电报前弹性',
                                    '通电报后弹性', '冲击 × 电报通达', '通电报后对偏涝的弹性']),
        '表10　“知”与“行”：各类记事对旱涝冲击的弹性（泊松回归）',
        '每行是一组省—年面板泊松回归，均控制省份和年份固定效应，样本为关内 18 省 1840—1911 年。'
        '弹性为“旱涝冲击”（当年与上年 |PDSI| 之和）的系数；“冲击 × 电报通达”取自全样本交互模型；'
        '最后一列取自通电报后样本中同时放入偏旱、偏涝程度的模型。督责语指“妥筹、核实、认真、毋任、毋令”等。'
        '括号内为省份层面聚类的稳健标准误。*、**、*** 分别表示在 10%、5%、1% 的水平上显著。', 'tab10_knowdo')

p['ldm'] = np.log1p(p.dmem_n)
p['ldm_t'] = p.ldm * p.post_tel
mm = pf.fepois('relief_cty ~ ldm + ldm_t + post_tel | prov + year', data=p, vcov=cv)
R['rel_dmem'] = coef(mm, 'ldm')
R['rel_dmem_t'] = coef(mm, 'ldm_t')

# ---------------- 电报用于何事（1884—1911 年寄各省廷寄，同省同年内比较） ----------------
cl = d[d.court_letter & d.prov.notna() & (d.nprov <= 3) & (d.year >= 1884)].copy()
cl['py'] = cl.prov + '_' + cl.year.astype(str)
cl['dj'] = cl.dianji.astype(int)
K = {'foreign': '外交', 'military': '军务', 'disaster': '灾赈', 'fiscal': '财政', 'river': '河工',
     'investigate': '参劾查办'}
for k in K:
    cl[k] = cl[k].astype(int)
mt = pf.feols('dj ~ ' + ' + '.join(K) + ' | py', data=cl, vcov=cv)
rows = []
for k, lab in K.items():
    b, se, pv = coef(mt, k)
    sh = cl[cl[k] == 1].dj.mean()
    rows.append([lab, f'{int(cl[k].sum()):,}', f'{sh * 100:.1f}', f'{b:.3f}{star(pv)}', f'({se:.3f})'])
    R['use_' + k] = [float(sh), b, se, pv]
rows.append(['全部廷寄', f'{len(cl):,}', f'{cl.dj.mean() * 100:.1f}', '—', '—'])
R['use_all'] = float(cl.dj.mean())
R['use_n'] = len(cl)
dftable(pd.DataFrame(rows, columns=['事由', '廷寄条数', '其中电寄占比（%）', '同省同年内的差异', '标准误']),
        '表11　电报用在哪些事务上：1884—1911 年寄各省廷寄',
        '事由由条目内容标注，同一条廷寄可属于多个事由。“同省同年内的差异”为以“是否电寄”为被解释变量、'
        '同时放入六类事由并控制省份 × 年份固定效应的线性概率模型系数，标准误按省份聚类。'
        '*、**、*** 分别表示在 10%、5%、1% 的水平上显著。', 'tab11_teleuse')

# ---------------- 补充：剔除电报年份未核实的四省；电报通达前后的查办结论 ----------------
q = p[~p.prov.isin(['浙江', '安徽', '福建', '贵州'])]
for y in ['relief_cty', 'cty_sub', 'relief_n']:
    R['drop4_' + y] = coef(pf.fepois(f'{y} ~ {F}', data=q, vcov=cv), 'shock_t')
I = load_investigation()
S = load_static().set_index('prov')
I = I[(I.outcome != '未明') & I.prov.notna()].copy()
I['post_tel'] = (I.year >= I.prov.map(S.tel_year)).astype(int)
I['dec'] = (I.year // 10 * 10).astype(str)
I['clear'] = I.clear.astype(int)
R['clear_tel'] = {str(k): [float(v['mean']), int(v['size'])]
                  for k, v in I.groupby('post_tel').clear.agg(['mean', 'size']).to_dict('index').items()}
R['clear_did'] = coef(pf.feols('clear ~ post_tel | prov + dec', data=I, vcov=cv), 'post_tel')

# ---------------- 图8 ----------------
fig, ax = plt.subplots(1, 3, figsize=(12.8, 3.9))
ax[0].axhline(0, color=INK, lw=0.6)
ax[0].axvline(2.5, color=GREY, lw=0.8, ls=':')
ax[0].errorbar(range(5), ev[:, 0], yerr=1.96 * ev[:, 1], fmt='o-', color=RED, ms=5, lw=1.2, capsize=3, elinewidth=0.9)
for i in range(5):
    ax[0].text(i + 0.1, ev[i, 0] + 0.012, f'{ev[i, 0]:.3f}', fontsize=8.6)
ax[0].set_xticks(range(5))
ax[0].set_xticklabels(['前 21 年\n以上', '前 11—\n20 年', '前 1—\n10 年', '后 0—\n9 年', '后 10 年\n以上'], fontsize=8.6)
ax[0].set_xlim(-0.4, 4.7)
ax[0].set_ylabel('旱涝冲击的泊松系数（95% 置信区间）')
ax[0].set_title('（a）蠲赈回应弹性：按距电报通达的年数')

x = np.arange(2)
w = 0.36
a0 = np.array(dw['pre'])
a1 = np.array(dw['post'])
ax[1].axhline(0, color=INK, lw=0.6)
ax[1].bar(x - w / 2, a0[:, 0], w, color=BLUE, label='通电报前')
ax[1].bar(x + w / 2, a1[:, 0], w, color='white', edgecolor=RED, hatch='///', lw=1, label='通电报后')
ax[1].errorbar(x - w / 2, a0[:, 0], yerr=1.96 * a0[:, 1], fmt='none', ecolor=INK, capsize=3, elinewidth=0.8)
ax[1].errorbar(x + w / 2, a1[:, 0], yerr=1.96 * a1[:, 1], fmt='none', ecolor=INK, capsize=3, elinewidth=0.8)
ax[1].set_xticks(x)
ax[1].set_xticklabels(['偏旱', '偏涝'])
ax[1].set_ylabel('泊松系数（95% 置信区间）')
ax[1].set_title('（b）旱、涝分开的回应弹性')
ax[1].legend(fontsize=9, loc='upper left')

o = sorted(K, key=lambda k: R['use_' + k][0])
v = [R['use_' + k][0] * 100 for k in o]
ax[2].barh(range(6), v, color=[RED if x > R['use_all'] * 100 else BLUE for x in v], height=0.62)
ax[2].axvline(R['use_all'] * 100, color=INK, lw=0.8, ls='--')
for i, x_ in enumerate(v):
    ax[2].text(x_ + 1, i, f'{x_:.0f}%', va='center', fontsize=9)
ax[2].text(R['use_all'] * 100 + 1, 5.62, f'全部廷寄 {R["use_all"] * 100:.0f}%', fontsize=8.6)
ax[2].set_ylim(-0.6, 6.1)
ax[2].set_yticks(range(6))
ax[2].set_yticklabels([K[k] for k in o])
ax[2].set_xlim(0, 75)
ax[2].set_xlabel('该类廷寄中电寄所占比重（%）')
ax[2].set_title('（c）电报用在哪些事务上（1884—1911）')
fig.tight_layout()
save(fig, 'fig8_capacity')

R.dump('res_capacity')
print(json.dumps(R, ensure_ascii=False, default=float))