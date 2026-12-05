# -*- coding: utf-8 -*-
"""14 电报与央地指挥：电报缩短了字数、减少了授权、增加了“候旨”。

输入 work/entries_analytic.pkl
输出 fig6、tab6_telegraph、tab7_medium、output/results/res_telegraph.json
"""
import pyfixest as pf

from common import *

R = Res()
cv = {'CRV1': 'prov'}
d = load_analytic()

cl = d[d.court_letter & d.prov.notna() & (d.nprov <= 3)].copy()
for c in ['discretion', 'command', 'threat', 'military', 'fiscal', 'foreign', 'dianji']:
    cl[c] = cl[c].astype(int)
cl['ldc'] = cl.ldist - cl.ldist.mean()
cl['pt_ld'] = cl.post_tel * cl.ldc
cl['rel'] = cl.year - cl.tel_year
gm = d[d.gov_mem & d.prov.notna()].copy()
for c in ['approve', 'reject', 'inform', 'refer', 'military', 'fiscal', 'foreign', 'personnel', 'disaster']:
    gm[c] = gm[c].astype(int)
gm['ldc'] = gm.ldist - cl.ldist.mean()
gm['pt_ld'] = gm.post_tel * gm.ldc
gm['rel'] = gm.year - gm.tel_year
X1 = 'military + fiscal + foreign'
X2 = 'military + fiscal + foreign + personnel + disaster'

ms = [pf.feols(f'discretion ~ post_tel + {X1} | prov + year', data=cl, vcov=cv),
      pf.feols(f'discretion ~ post_tel + pt_ld + {X1} | prov + year', data=cl, vcov=cv),
      pf.feols(f'await_order ~ post_tel + pt_ld + {X1} | prov + year', data=cl, vcov=cv),
      pf.feols(f'loglen ~ post_tel + pt_ld + {X1} | prov + year', data=cl, vcov=cv),
      pf.feols(f'approve ~ post_tel + {X2} | prov + year', data=gm, vcov=cv),
      pf.feols(f'approve ~ post_tel + pt_ld + {X2} | prov + year', data=gm, vcov=cv),
      pf.feols(f'reject ~ post_tel + pt_ld + {X2} | prov + year', data=gm, vcov=cv)]
regtable(ms, ['授权语', '授权语', '候旨语', 'ln（字数）', '获准', '获准', '被驳'],
         {'post_tel': '电报通达', 'pt_ld': '电报通达 × ln（距京驿程）'},
         [('事由控制变量', ['是'] * 7), ('省份、年份固定效应', ['是'] * 7)],
         '表6　电报通达与央地文书往来：交错双重差分估计',
         '第（1）—（4）列样本为寄各省的廷寄，第（5）—（7）列为督抚奏报及其批答。授权语指“相机、酌量、便宜行事、毋庸拘泥”等，'
         '候旨语指“听候谕旨、不准擅、随时奏闻”等。事由控制变量为军务、财政、洋务（奏报另加人事、灾赈）虚拟变量。'
         '距京驿程取对数并中心化。括号内为省份层面聚类的稳健标准误。',
         'tab6_telegraph', depvar='被解释变量', groups=[('寄各省廷寄', 4), ('督抚奏报的批答', 3)])
for k, m in zip(['disc', 'disc_i', 'await_i', 'len_i', 'app', 'app_i', 'rej_i'], ms):
    R[k] = coef(m, 'post_tel')
    if 'pt_ld' in m.tidy().index:
        R[k + '_x'] = coef(m, 'pt_ld')

# ---------------- 表7 同省同年内：电寄 vs 驿递 ----------------
c2 = cl[cl.year >= 1884].copy()
c2['py'] = c2.prov + '_' + c2.year.astype(str)
c2['verify'] = c2.verify.astype(int)
m2 = []
for y in ['discretion', 'await_order', 'verify']:
    m2 += [pf.feols(f'{y} ~ dianji + {X1} | py', data=c2, vcov=cv),
           pf.feols(f'{y} ~ dianji + loglen + {X1} | py', data=c2, vcov=cv)]
m2.append(pf.feols(f'loglen ~ dianji + {X1} | py', data=c2, vcov=cv))
regtable(m2, ['授权语', '授权语', '候旨语', '候旨语', '查核语', '查核语', 'ln（字数）'],
         {'dianji': '电寄（相对于驿递廷寄）', 'loglen': 'ln（条目字数）'},
         [('事由控制变量', ['是'] * 7), ('省份 × 年份固定效应', ['是'] * 7)],
         '表7　同一省份、同一年份内：电寄谕旨与驿递廷寄的差异',
         '样本为 1884—1911 年寄各省的廷寄。电寄指实录条目以“电寄某某”起首或档册来源标为“电寄”者。'
         '查核语指“确查、据实具奏、密查”等。事由控制变量为军务、财政、洋务虚拟变量。括号内为省份层面聚类的稳健标准误。',
         'tab7_medium', depvar='被解释变量')
for y, m in zip(['disc', 'disc_l', 'await', 'await_l', 'verify', 'verify_l', 'len'], m2):
    R['dj_' + y] = coef(m, 'dianji')
R['dj_means'] = {int(k): {a: float(b) for a, b in v.items()}
                 for k, v in c2.groupby('dianji')[['discretion', 'await_order', 'command', 'verify', 'n']].mean().to_dict('index').items()}
R['n_c2'] = len(c2)
R['dj_share'] = float(c2.dianji.mean())


# ---------------- 图6 事件研究 ----------------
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


labs = ['≤−13', '−12至−9', '−8至−5', '−4至−1', '0至3', '4至7', '8至11', '≥12']
fig, ax = plt.subplots(1, 3, figsize=(12.6, 3.9))
for a, (df, y, X, ttl, col) in zip(ax[:2], [(cl, 'discretion', X1, '（a）廷寄含授权语的概率', BLUE),
                                            (gm, 'approve', X2, '（b）督抚奏请获准的概率', RED)]):
    e = es(df, y, X)
    x = np.arange(8)
    a.axhline(0, color=INK, lw=0.6)
    a.axvline(3.5, color=GREY, lw=0.8, ls=':')
    a.errorbar(x, e[:, 0] * 100, yerr=1.96 * e[:, 1] * 100, fmt='o-', color=col, ms=4.5, lw=1.2, capsize=3, elinewidth=0.9)
    a.set_xticks(x)
    a.set_xticklabels(labs, fontsize=8.2, rotation=30)
    a.set_xlabel('距本省电报通达的年数')
    a.set_ylabel('相对于通达前 1—4 年（百分点）')
    a.set_title(ttl)
    R['es_' + y] = e.tolist()

mm = c2.groupby('dianji')[['discretion', 'await_order', 'verify']].mean() * 100
x = np.arange(3)
w = 0.36
ax[2].bar(x - w / 2, mm.loc[0], w, color=BLUE, label='驿递廷寄')
ax[2].bar(x + w / 2, mm.loc[1], w, color='white', edgecolor=RED, hatch='///', lw=1, label='电寄谕旨')
for i in range(3):
    ax[2].text(x[i] - w / 2, mm.loc[0].iloc[i] + 0.5, f'{mm.loc[0].iloc[i]:.1f}', ha='center', fontsize=8.8)
    ax[2].text(x[i] + w / 2, mm.loc[1].iloc[i] + 0.5, f'{mm.loc[1].iloc[i]:.1f}', ha='center', fontsize=8.8, color=RED)
ax[2].set_xticks(x)
ax[2].set_xticklabels(['授权语\n（相机、酌量）', '候旨语\n（听候谕旨）', '查核语\n（确查具奏）'], fontsize=9)
ax[2].set_ylabel('占该类谕旨的比重（%）')
ax[2].set_title('（c）1884—1911 年：两种谕旨的措辞')
ax[2].legend(fontsize=9)
fig.tight_layout()
save(fig, 'fig6_telegraph')

R.dump('res_telegraph')
print({k: v for k, v in R.items() if not k.startswith('es_')})