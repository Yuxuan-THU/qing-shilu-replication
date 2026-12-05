import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
tab_dir = ROOT / "output" / "tables"
out_dir = ROOT / "output" / "latex" / "tables"
out_dir.mkdir(parents=True, exist_ok=True)

def read_csv(name):
    with open(tab_dir / f"{name}.csv", "r", encoding="utf-8-sig") as f:
        return list(csv.reader(f))

def esc(s):
    if s is None:
        return ""
    s = s.replace("&", "\\&").replace("%", "\\%").replace("_", "\\_").replace("—", "---")
    s = s.replace("“", "").replace("”", "").replace("‘", "").replace("’", "")
    # convert stars to math superscript
    for st in ["***", "**", "*"]:
        if s.endswith(st):
            s = s[:-len(st)] + f"$^{{\\text{{{st}}}}}$"
            break
    # handle negative sign
    if s.startswith("-"):
        s = "$-$" + s[1:]
    return s

# 1. tab1_desc.tex
rows = read_csv("tab1_desc")
lines = [
r"\begin{table}[htbp]",
r"  \centering",
r"  \caption{主要变量的描述性统计}",
r"  \label{tab:desc}",
r"  \begin{threeparttable}",
r"    \zihao{-5}",
r"    \begin{adjustbox}{max width=\textwidth}",
r"    \begin{tabular}{llrrrrr}",
r"      \toprule",
r"      数据层级 & 变量名称 & 观测值 & 均值 & 标准差 & 最小值 & 最大值 \\",
r"      \midrule",
]
for r in rows[1:]:
    lvl, var, n, mean, sd, mn, mx = r
    if lvl.startswith("A."): lvl = "A. 寄各省廷寄"
    elif lvl.startswith("B."): lvl = "B. 督抚奏报及批答"
    elif lvl.startswith("C."): lvl = "C. 信息时滞"
    elif lvl.startswith("D."): lvl = "D. 参劾查办案件"
    elif lvl.startswith("E."): lvl = "E. 省年面板（18省）"
    elif lvl.startswith("F."): lvl = "F. 省级特征（22省区）"
    var = var.replace("“", "").replace("”", "").replace("（", "（").replace("）", "）")
    lines.append(f"      {esc(lvl)} & {esc(var)} & {esc(n)} & {esc(mean)} & {esc(sd)} & {esc(mn)} & {esc(mx)} \\\\")
lines += [
r"      \bottomrule",
r"    \end{tabular}",
r"    \end{adjustbox}",
r"    \begin{tablenotes}[flushleft]\zihao{-5}",
r"      \item 注：条目层面变量除字数和天数外均为虚拟变量，均值即所占比重。廷寄与督抚奏报样本限于能够归属到具体省份的条目。夏季旱涝指数取自Cook等人的季风亚洲干旱图集，按1911年省界内格点取均值。",
r"    \end{tablenotes}",
r"  \end{threeparttable}",
r"\end{table}",
]
(out_dir / "tab1_desc.tex").write_text("\n".join(lines), encoding="utf-8")

def write_reg_table(csv_name, tex_name, label, caption, col_heads, group_line, note, col_spec):
    rows = read_csv(csv_name)
    # filter out note row at end
    body = []
    extra = []
    in_extra = False
    for r in rows[1:]:
        if r[0] == "注":
            continue
        if r[0] in ("年份固定效应", "省份固定效应", "年代固定效应", "省份、年份固定效应", "省份 × 年份固定效应", "事由控制变量", "事由与篇幅控制变量", "样本", "观测值", "R²"):
            in_extra = True
        if in_extra:
            extra.append(r)
        else:
            body.append(r)

    lines = [
        r"\begin{table}[htbp]",
        r"  \centering",
        f"  \\caption{{{caption}}}",
        f"  \\label{{{label}}}",
        r"  \begin{threeparttable}",
        r"    \zihao{-5}",
        r"    \begin{adjustbox}{max width=\textwidth}",
        f"    \\begin{{tabular}}{{{col_spec}}}",
        r"      \toprule",
    ]
    if group_line:
        lines.append("      " + group_line)
    nc = len(col_heads)
    nums = " & ".join(f"({i+1})" for i in range(nc))
    lines.append(f"      变量 & {nums} \\\\")
    heads = " & ".join(esc(h) for h in col_heads)
    lines.append(f"      被解释变量 & {heads} \\\\")
    lines.append(r"      \midrule")
    for r in body:
        vals = " & ".join(esc(x) for x in r)
        lines.append(f"      {vals} \\\\")
    lines.append(r"      \midrule")
    for r in extra:
        r0 = r[0].replace("R²", "$R^2$").replace("×", "$\\times$")
        vals = " & ".join(esc(x) for x in r[1:])
        lines.append(f"      {r0} & {vals} \\\\")
    lines += [
        r"      \bottomrule",
        r"    \end{tabular}",
        r"    \end{adjustbox}",
        r"    \begin{tablenotes}[flushleft]\zihao{-5}",
        f"      \\item 注：{note}",
        r"    \end{tablenotes}",
        r"  \end{threeparttable}",
        r"\end{table}",
    ]
    (out_dir / f"{tex_name}.tex").write_text("\n".join(lines), encoding="utf-8")

# Table 2: lag
write_reg_table(
    "tab2_lag", "tab2_lag", "tab:lag", "距离、电报与信息时滞（OLS回归）",
    ["通电报前", "通电报后", "全样本", "全样本", "全样本", "通电报后"],
    None,
    "被解释变量为事件日至上谕日天数加一的自然对数。样本为文内载有可换算事件日期且可归属到单一省份的廷寄与奏报条目。距京驿程按驿路网络最短路径计算，并以1000公里为中心。时间趋势以十年为单位。括号内为省份层面聚类的稳健标准误（22个聚类）。$^{*}$、$^{**}$、$^{***}$分别表示在10\\%、5\\%、1\\%的水平上显著。",
    "lcccccc"
)

# Table 3: firealarm
write_reg_table(
    "tab3_firealarm", "tab3_firealarm", "tab:firealarm", "距离、电报与言官参劾次数（泊松回归）",
    ["截面差异", "截面差异", "双重差分", "双重差分"],
    None,
    "被解释变量为省年层面涉及该省的有人奏参劾条目数，样本为关内18省1840年至1911年。括号内为省份层面聚类的稳健标准误。$^{*}$、$^{**}$、$^{***}$分别表示在10\\%、5\\%、1\\%的水平上显著。",
    "lcccc"
)

# Table 4: invest
write_reg_table(
    "tab4_invest", "tab4_invest", "tab:invest", "查办主体、被参对象与查办结论（线性概率模型）",
    ["全部案件", "督抚查办", "督抚查办", "督抚查办", "全部案件", "督抚查办"],
    r"& \multicolumn{4}{c}{结论为开脱} & \multicolumn{2}{c}{结论为严惩} \\ \cmidrule(lr){2-5}\cmidrule(lr){6-7}",
    "样本为参劾、著查与寻奏闭环完整且覆奏结论可判定的案件。开脱指查无实据或毋庸议，严惩指革职、降调或治罪。被参者身份的参照组为身份不明或其他。第（1）和第（5）列为异方差稳健标准误，其余各列按查办督抚聚类。$^{*}$、$^{**}$、$^{***}$分别表示在10\\%、5\\%、1\\%的水平上显著。",
    "lcccccc"
)

# Table 5: war
write_reg_table(
    "tab5_war", "tab5_war", "tab:war", "战事冲击、授权措辞与督抚奏请批答（1840年至1894年）",
    ["授权语", "授权语", "授权语", "问责语", "获准", "获准", "获准", "被驳"],
    r"& \multicolumn{4}{c}{寄各省廷寄} & \multicolumn{4}{c}{督抚奏报批答} \\ \cmidrule(lr){2-5}\cmidrule(lr){6-9}",
    "战事暴露度为1851年至1868年涉及该省的条目中失守、克复类条目所占比重（回归中以10个百分点为单位），重战区为暴露度不低于中位数的省份。基期为1840年至1850年，样本不含新疆。括号内为省份层面聚类的稳健标准误（21个聚类）。$^{*}$、$^{**}$、$^{***}$分别表示在10\\%、5\\%、1\\%的水平上显著。",
    "lcccccccc"
)

# Table 6: telegraph
write_reg_table(
    "tab6_telegraph", "tab6_telegraph", "tab:telegraph", "电报通达与央地文书沟通（交错双重差分）",
    ["授权语", "授权语", "候旨语", "ln（字数）", "获准", "获准", "被驳"],
    r"& \multicolumn{4}{c}{寄各省廷寄} & \multicolumn{3}{c}{督抚奏报批答} \\ \cmidrule(lr){2-5}\cmidrule(lr){6-8}",
    "第（1）至（4）列样本为寄各省的廷寄，第（5）至（7）列为督抚奏报及其批答。事由控制变量包括军务、财政、洋务（奏报另加人事与灾赈）虚拟变量。距京驿程取对数并中心化。括号内为省份层面聚类的稳健标准误。$^{*}$、$^{**}$、$^{***}$分别表示在10\\%、5\\%、1\\%的水平上显著。",
    "lccccccc"
)

# Table 7: medium
write_reg_table(
    "tab7_medium", "tab7_medium", "tab:medium", "电寄谕旨与驿递廷寄的措辞比较（同省同年固定效应）",
    ["授权语", "授权语", "候旨语", "候旨语", "查核语", "查核语", "ln（字数）"],
    None,
    "样本为1884年至1911年寄各省的廷寄。电寄指实录条目以电寄起首或档册来源标为电寄者。事由控制变量为军务、财政与洋务虚拟变量。括号内为省份层面聚类的稳健标准误。$^{*}$、$^{**}$、$^{***}$分别表示在10\\%、5\\%、1\\%的水平上显著。",
    "lccccccc"
)

# Table 8: relief
write_reg_table(
    "tab8_relief", "tab8_relief", "tab:relief", "旱涝冲击与朝廷蠲缓赈济（省年面板泊松回归）",
    ["灾情条目", "蠲赈条目", "蠲赈州县", "蠲赈州县", "蠲赈州县", "蠲赈州县"],
    None,
    "样本为关内18省1840年至1911年。偏旱和偏涝程度分别为夏季PDSI负值和正值部分的绝对值。括号内为省份层面聚类的稳健标准误（18个聚类）。$^{*}$、$^{**}$、$^{***}$分别表示在10\\%、5\\%、1\\%的水平上显著。",
    "lcccccc"
)

# Table 9: capacity
write_reg_table(
    "tab9_capacity", "tab9_capacity", "tab:capacity", "电报通达前后的蠲赈回应弹性（省年面板泊松回归）",
    ["蠲赈州县", "蠲赈州县", "蠲赈州县", "实质蠲赈", "蠲赈条目", "蠲赈州县"],
    None,
    "样本为关内18省1840年至1911年。实质蠲赈指以蠲免、豁免、赈、贷或抚恤起首的条目，不含单纯缓徵。括号内为省份层面聚类的稳健标准误（18个聚类）。$^{*}$、$^{**}$、$^{***}$分别表示在10\\%、5\\%、1\\%的水平上显著。",
    "lcccccc"
)

# Table 10: knowdo
rows10 = read_csv("tab10_knowdo")
l10 = [
r"\begin{table}[htbp]",
r"  \centering",
r"  \caption{信息与行动的分离：各类记事对旱涝冲击的弹性（泊松回归）}",
r"  \label{tab:knowdo}",
r"  \begin{threeparttable}",
r"    \zihao{-5}",
r"    \begin{adjustbox}{max width=\textwidth}",
r"    \begin{tabular}{lcccccc}",
r"      \toprule",
r"      被解释变量 & 通电报前均值 & 通电报后均值 & 通电报前弹性 & 通电报后弹性 & 冲击$\times$电报通达 & 通电报后偏涝弹性 \\",
r"      \midrule",
]
for r in rows10[1:]:
    l10.append("      " + " & ".join(esc(x) for x in r) + r" \\")
l10 += [
r"      \bottomrule",
r"    \end{tabular}",
r"    \end{adjustbox}",
r"    \begin{tablenotes}[flushleft]\zihao{-5}",
r"      \item 注：每行对应一组省年面板泊松回归，均控制省份和年份固定效应，样本为关内18省1840年至1911年。弹性为当年与上年旱涝冲击之和的系数，第五列取自全样本交互模型，第六列取自通电报后样本分旱涝模型。括号内为省份层面聚类的稳健标准误。$^{*}$、$^{**}$、$^{***}$分别表示在10\%、5\%、1\%的水平上显著。",
r"    \end{tablenotes}",
r"  \end{threeparttable}",
r"\end{table}",
]
(out_dir / "tab10_knowdo.tex").write_text("\n".join(l10), encoding="utf-8")

# Table 11: teleuse
rows11 = read_csv("tab11_teleuse")
l11 = [
r"\begin{table}[htbp]",
r"  \centering",
r"  \caption{1884年至1911年寄各省廷寄中电报的事由分布}",
r"  \label{tab:teleuse}",
r"  \begin{threeparttable}",
r"    \zihao{-5}",
r"    \begin{tabular}{lcccc}",
r"      \toprule",
r"      事由类别 & 廷寄条数 & 其中电寄占比（\%） & 同省同年内差异 & 标准误 \\",
r"      \midrule",
]
for r in rows11[1:]:
    l11.append("      " + " & ".join(esc(x) for x in r) + r" \\")
l11 += [
r"      \bottomrule",
r"    \end{tabular}",
r"    \begin{tablenotes}[flushleft]\zihao{-5}",
r"      \item 注：事由依据条目内容标注，单条廷寄可对应多个事由。同省同年内差异为以是否电寄为被解释变量、同时放入六类事由并控制省份与年份交互固定效应的线性概率模型系数，标准误按省份聚类。$^{*}$、$^{**}$、$^{***}$分别表示在10\%、5\%、1\%的水平上显著。",
r"    \end{tablenotes}",
r"  \end{threeparttable}",
r"\end{table}",
]
(out_dir / "tab11_teleuse.tex").write_text("\n".join(l11), encoding="utf-8")

print("Generated all 11 LaTeX tables.")
