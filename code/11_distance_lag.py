# -*- coding: utf-8 -*-
"""11 距离、信息时滞与电报：驿程越远，事件日至上谕日的间隔越长；电报缩短并压缩这一距离梯度。

输入 work/entries_analytic.pkl、work/province_static.csv
输出 fig3、tab2_lag、output/results/res_distance.json
"""
import pyfixest as pf

from common import *

d = load_analytic()
S = load_static()
R = Res()

L = d[d.lag_min.notna() & d.prov.notna() & (d.court_letter | d.memorial) & (d.nprov <= 2)].copy()
L['llag'] = np.log1p(L.lag_min)
L['ldc'] = L.ldist - np.log(1000)                 # 以 1000 公里为中心
L['ld_post'] = L.ldc * L.post_tel
L['trend'] = (L.year - 1875) / 10                 # 以十年为单位
L['ld_trend'] = L.ldc * L.trend
L['military'] = L.military.astype(int)
L['tele_e'] = L.tele.astype(int)
L['ld_tele'] = L.ldc * L.tele_e
pre, post = L[L.post_tel == 0], L[L.post_tel == 1]

R['n'] = len(L)
R['n_pre'] = len(pre)
R['n_post'] = len(post)
R['med_pre'] = float(pre.lag_min.median())
R['med_post'] = float(post.lag_min.median())

cv = {'CRV1': 'prov'}
m1 = pf.feols('llag ~ ldc + military | year', data=pre, vcov=cv)
m2 = pf.feols('llag ~ ldc + military | year', data=post, vcov=cv)
m3 = pf.feols('llag ~ ldc + ld_post + post_tel + military | year', data=L, vcov=cv)
m4 = pf.feols('llag ~ ld_post + post_tel + military | prov + year', data=L, vcov=cv)
m5 = pf.feols('llag ~ ld_post + ld_trend + post_tel + military | prov + year', data=L, vcov=cv)
m6 = pf.feols('llag ~ ldc + ld_tele + tele_e + military | year', data=post, vcov=cv)

regtable([m1, m2, m3, m4, m5, m6],
         ['通电报前', '通电报后', '全样本', '全样本', '全样本', '通电报后'],
         {'ldc': 'ln（距京驿程）', 'ld_post': 'ln（距京驿程）× 电报通达', 'post_tel': '电报通达',
          'ld_trend': 'ln（距京驿程）× 时间趋势', 'ld_tele': 'ln（距京驿程）× 条目提及电报',
          'tele_e': '条目提及电报', 'military': '军务条目'},
         [('年份固定效应', ['是'] * 6), ('省份固定效应', ['否', '否', '否', '是', '是', '否'])],
         '表2　距离、电报与信息时滞',
         '被解释变量为 ln（1+事件日至上谕日的天数）。样本为文内载有可换算事件日期、且能归属到单一省份的廷寄与奏报条目。'
         '距京驿程按驿路网络最短路径计算，并以 1000 公里为中心。时间趋势以十年为单位。括号内为省份层面聚类的稳健标准误（22 个聚类）。',
         'tab2_lag', depvar='被解释变量：ln（信息时滞）')

for k, m, v in [('b_pre', m1, 'ldc'), ('b_post', m2, 'ldc'), ('b_int', m3, 'ld_post'), ('b_int_fe', m4, 'ld_post'),
                ('b_int_tr', m5, 'ld_post'), ('b_trend', m5, 'ld_trend'), ('b_tele', m6, 'ld_tele')]:
    R[k] = coef(m, v)

# ---------------- 图3 ----------------
fig, ax = plt.subplots(1, 2, figsize=(11.2, 4.3), gridspec_kw={'width_ratios': [1.25, 1]})
g = pre.groupby('prov').agg(med=('lag_min', 'median'), n=('lag_min', 'size')).join(S.set_index('prov').route_km)
g = g[g.n >= 5]
ax[0].scatter(g.route_km, g.med, s=18 + g.n * 1.6, color=BLUE, alpha=0.8, edgecolor='white', lw=0.6, zorder=3)
OFF = {'直隶': (-8, 12), '江苏': (-12, -19), '湖北': (9, -4), '陕西': (9, -11), '安徽': (-30, -2), '浙江': (-6, -16),
       '江西': (-30, 3), '福建': (8, 4), '广西': (8, -6), '湖南': (2, -17), '广东': (9, -12), '贵州': (-9, 7),
       '四川': (-30, 2), '甘肃': (-34, 0), '奉天': (-14, 8), '河南': (-12, -17), '吉林': (9, 0),
       '黑龙江': (-4, -15), '山西': (8, -10), '云南': (9, -5), '新疆': (8, 3), '山东': (8, 4)}
for r in g.itertuples():
    ax[0].annotate(r.Index, (r.route_km, r.med), xytext=OFF.get(r.Index, (6, 3)), textcoords='offset points', fontsize=8.6)
xs = np.linspace(np.log(150), np.log(3200), 50)
b = np.polyfit(np.log(g.route_km), np.log(g.med), 1, w=np.sqrt(g.n))
ax[0].plot(np.exp(xs), np.exp(b[1] + b[0] * xs), color=RED, lw=1.3, ls='--', zorder=2)
ax[0].set_xscale('log')
ax[0].set_yscale('log')
ax[0].set_xticks([200, 500, 1000, 2000, 3000])
ax[0].set_xticklabels(['200', '500', '1000', '2000', '3000'])
ax[0].set_yticks([5, 10, 20, 40])
ax[0].set_yticklabels(['5', '10', '20', '40'])
ax[0].minorticks_off()
ax[0].set_xlabel('省城距京驿程（公里，对数刻度）')
ax[0].set_ylabel('事件日至上谕日的中位天数（对数刻度）')
ax[0].set_title('（a）通电报之前：各省的信息时滞')
ax[0].text(0.03, 0.93, f'拟合弹性 = {b[0]:.2f}（按条目数加权）\n圆点大小表示条目数',
           transform=ax[0].transAxes, fontsize=9, va='top', color=RED)
R['fit_slope'] = float(b[0])

L['band'] = pd.cut(L.route_km, [0, 800, 1500, 4000],
                   labels=['近省\n（800 公里以内）', '中距省\n（800—1500 公里）', '远省\n（1500 公里以上）'])
t = L.groupby(['band', 'post_tel'], observed=True).lag_min.agg(['median', 'size']).unstack()
x = np.arange(3)
w = 0.36
ax[1].bar(x - w / 2, t[('median', 0.0)], w, color=BLUE, label='通电报前')
ax[1].bar(x + w / 2, t[('median', 1.0)], w, color='white', edgecolor=RED, hatch='///', lw=1, label='通电报后')
for i in range(3):
    ax[1].text(x[i] - w / 2, t[('median', 0.0)].iloc[i] + 0.6,
               f"{t[('median', 0.0)].iloc[i]:.0f} 天\n(n={t[('size', 0.0)].iloc[i]})", ha='center', fontsize=8.6)
    ax[1].text(x[i] + w / 2, t[('median', 1.0)].iloc[i] + 0.6,
               f"{t[('median', 1.0)].iloc[i]:.0f} 天\n(n={t[('size', 1.0)].iloc[i]})", ha='center', fontsize=8.6, color=RED)
ax[1].set_xticks(x)
ax[1].set_xticklabels(t.index, fontsize=9.3)
ax[1].set_ylabel('中位天数')
ax[1].set_ylim(0, t['median'].values.max() * 1.25)
ax[1].set_title('（b）通电报前后：按距离分组的中位时滞')
ax[1].legend(loc='upper left', fontsize=9)
save(fig, 'fig3_lag')

R['band'] = {str(k): [float(t[('median', 0.0)][k]), float(t[('median', 1.0)][k]),
                      int(t[('size', 0.0)][k]), int(t[('size', 1.0)][k])] for k in t.index}
R['prov_pre'] = {k: float(v) for k, v in g.med.items()}
R.dump('res_distance')
print(dict(R))