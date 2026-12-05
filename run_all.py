# -*- coding: utf-8 -*-
"""按顺序运行全部脚本，从原始数据重建全部图表与报告。

    python run_all.py            # 全部运行
    python run_all.py 10 11      # 只运行指定编号的脚本（前后依赖需已就绪）

每一步的产物都落在 work/、output/ 下；最后一步生成 report.html。
"""
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
CODE = HERE / 'code'
STEPS = ['01_province_geography', '02_climate_pdsi', '03_information_lag', '04_analysis_sample',
         '05_province_year_panel', '10_descriptives', '11_distance_lag', '12_judicial_supervision',
         '13_war_delegation', '14_telegraph_command', '15_relief_responsiveness', '16_capacity',
         '17_appendix', '18_report']


def run(steps):
    t0 = time.time()
    for s in steps:
        f = CODE / f'{s}.py'
        if not f.exists():
            sys.exit(f'找不到脚本 {f}')
        t = time.time()
        print(f'\n===== {s} =====', flush=True)
        r = subprocess.run([sys.executable, str(f)], cwd=CODE)
        if r.returncode != 0:
            sys.exit(f'{s} 运行失败（返回码 {r.returncode}）')
        print(f'----- {s} 完成，用时 {time.time() - t:.0f} 秒', flush=True)
    print(f'\n全部完成，合计 {time.time() - t0:.0f} 秒。报告见 {HERE / "report.html"}')


if __name__ == '__main__':
    want = sys.argv[1:]
    run([s for s in STEPS if not want or s.split('_')[0] in want])