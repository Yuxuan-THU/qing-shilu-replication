# -*- coding: utf-8 -*-
"""17 附表：各省电报通达年份的取值与依据；剔除未核实省份后的主要系数。

输入 work/entries_analytic.pkl、work/province_static.csv、data/province_capitals.csv
输出 output/tables/tabA1_telegraph.{html,csv}、tabA2_sens.{html,csv}
"""
import pyfixest as pf

from common import *

d = load_analytic()
S = load_static()
C = pd.read_csv(DATA / 'province_capitals.csv').set_index('prov')
first = d[d.dianji & d.prov.notna()].groupby('prov').year.min()

T = S.sort_values(['tel_year', 'route_km'])[['prov', 'capital', 'route_km', 'tel_year']].copy()
T['first'] = T.prov.map(first).fillna(0).astype(int).astype(str)
T['ev'] = T.prov.map(C.tel_evidence)
T['lv'] = T.prov.map(C.tel_confidence)
T['route_km'] = T.route_km.map(lambda x: f'{x:,.0f}')
T.columns = ['省区', '督抚驻地', '距京驿程（公里）', '电报通达年份（本文取值）', '实录首见对该省“电寄”年份', '依据', '核实程度']
dftable(T, '附表1　各省电报通达年份的取值与依据',
        '“实录”指可由《清实录》自身的设线条目印证；“间接”指实录条目只能给出上下限；“未核实”指仅凭通行记述取值，'
        '尚待用《清史稿·交通志》、各省电信志等核对。吉林、黑龙江、新疆的驿程因驿路图层未覆盖，'
        '按大圆距离乘以全国平均绕行系数 1.23 推算。实录“电寄”始见于光绪十年（1884），故该列不早于 1883—1884 年。',
        'tabA1_telegraph', left=2)
print(T.to_string())
print(T['核实程度'].value_counts().to_dict())

# ---------------- 附表2：剔除电报年份未核实省份后的主要系数 ----------------
cv = {'CRV1': 'prov'}
bad = ['浙江', '安徽', '福建', '贵州']
L = d[d.lag_min.notna() & d.prov.notna() & (d.court_letter | d.memorial) & (d.nprov <= 2)].copy()
L['llag'] = np.log1p(L.lag_min)
L['ld_post'] = (L.ldist - np.log(1000)) * L.post_tel
L['military'] = L.military.astype(int)
cl = d[d.court_letter & d.prov.notna() & (d.nprov <= 3)].copy()
gm = d[d.gov_mem & d.prov.notna()].copy()
for k in ['discretion', 'approve', 'reject', 'military', 'fiscal', 'foreign', 'personnel', 'disaster']:
    cl[k] = cl[k].astype(int)
    gm[k] = gm[k].astype(int)
specs = [('ln（信息时滞）', 'ln（距京驿程）× 电报通达', L, 'llag ~ ld_post + post_tel + military | prov + year', 'ld_post'),
         ('廷寄含授权语', '电报通达', cl, 'discretion ~ post_tel + military + fiscal + foreign | prov + year', 'post_tel'),
         ('督抚奏请获准', '电报通达', gm, 'approve ~ post_tel + military + fiscal + foreign + personnel + disaster | prov + year', 'post_tel'),
         ('督抚奏请被驳', '电报通达', gm, 'reject ~ post_tel + military + fiscal + foreign + personnel + disaster | prov + year', 'post_tel')]
rows = []
for y, x, df, f, v in specs:
    r = [y, x]
    for s in [df, df[~df.prov.isin(bad)]]:
        b, se, p = coef(pf.feols(f, data=s, vcov=cv), v)
        r += [f'{fmt(b)}{star(p)}', f'({fmt(se)})', f'{len(s):,}']
    rows.append(r)
T2 = pd.DataFrame(rows, columns=['被解释变量', '系数', '全部省份', '标准误', '观测值',
                                 '剔除 4 省', '标准误 ', '观测值 '])
dftable(T2, '附表2　剔除电报年份未经核实的四省（浙江、安徽、福建、贵州）后的主要系数',
        '各行设定分别同表2 第（4）列、表6 第（1）（5）列及相应的被驳方程。'
        '*、**、*** 分别表示在 10%、5%、1% 的水平上显著。', 'tabA2_sens', left=2)
print(T2.to_string())