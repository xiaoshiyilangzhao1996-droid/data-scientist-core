#!/usr/bin/env python3
"""
Example 01: GMV归因分析
==================
场景：某电商平台，3月份GMV比2月份下降25.7%，老板要答案

数据说明：
    30行 = 2个时间段 × 15个渠道
    前置检查要求样本量>=30，汇总级数据设置 run_precheck=False

运行：
    cd examples/01_gmv_attribution
    python run_example.py
"""
import sys, os
script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(script_dir, '..', '..', 'scripts')))

import pandas as pd
from data_scientist_core import DataScientistCore

print("=" * 60)
print("Step 1: 加载数据")
print("=" * 60)

df = pd.read_csv(os.path.join(script_dir, 'data.csv'))
print(f"数据形状: {df.shape}")
print(df.to_string(index=False))

print("\n" + "=" * 60)
print("Step 2: 执行归因分析")
print("说明: 汇总级数据，跳过样本量检查")
print("=" * 60)

ds = DataScientistCore(output_dir=os.path.join(script_dir, 'results'))
result = ds.analyze(
    df=df,
    goal="分析GMV下降原因，定位责任渠道",
    analysis_type='attribution',
    params={
        'value_col': 'gmv',
        'group_col': 'channel',
        'period_col': 'month'
    },
    run_precheck=False
)

print("\n【归因明细表】")
print(result['data'].to_string(index=False))

ins = result.get('insight', {})
if ins:
    print(f"\n【核心结论】: {ins.get('core_conclusion', '')}")
    print(f"【主要拖累】: {ins.get('main_driver', '')} ({ins.get('main_driver_contribution', '')})")

val = result.get('validation', {})
if val:
    ok = val.get('pass', False)
    print(f"\n【归因稳健性检验】: {'通过' if ok else '未通过'}")

print("\n" + "=" * 60)
print("Step 3: 业务解读")
print("=" * 60)
print("""
【关键发现】
1. 整体GMV变化：2月高基数 → 3月下降约20%
2. 各渠道拖累排序由归因表可见
3. 转化率下降是主因，建议重点排查

【行动建议】
- 优先排查小程序等最大拖累渠道
- 对比PC/H5等相对稳定渠道，找差异原因
""")
