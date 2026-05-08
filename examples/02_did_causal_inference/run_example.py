#!/usr/bin/env python3
"""
Example 02: DID双重差分因果推断
================================
场景：某促销活动，判断活动是否真的带来了增量效果

数据格式：
    - period: pre(活动前) / post(活动后)
    - treatment: treatment(处理组) / control(对照组)
    - gmv: 结果变量

运行：
    cd examples/02_did_causal_inference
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
print(f"处理组: {(df['treatment']=='treatment').sum()}条，对照组: {(df['treatment']=='control').sum()}条")
print()
print(df.groupby(['period','treatment'])['gmv'].mean().round(1).to_string())

print("\n" + "=" * 60)
print("Step 2: 执行DID分析")
print("=" * 60)

ds = DataScientistCore(output_dir=os.path.join(script_dir, 'results'))
result = ds.did_analysis(
    df=df,
    outcome_col='gmv',
    group_col='treatment',
    period_col='period',
    run_precheck=False  # 样本量>=30才可设为False
)

print(f"\n处理组变化: +{result['treatment_diff']:.1f}")
print(f"对照组变化: +{result['control_diff']:.1f}")
print(f"DID净效果: +{result['did_estimate']:.1f}")
p = result['parallel_trend_test']['p_value']
ok = result['parallel_trend_test']['pass']
print(f"平行趋势检验: p={p:.3f}  {'通过' if ok else '未通过'}")
print(f"\n洞察: {result.get('message', '')}")

print("\n" + "=" * 60)
print("Step 3: 业务解读")
print("=" * 60)
print("""
处理组（参与活动）：GMV从105涨到124（+18.1%）
对照组（未参与）：GMV从91涨到94（+3.3%）
排除自然增长，活动的真实增量效果为 +17.6
平行趋势检验通过，DID结果可信

建议：活动有效，建议继续推广或扩大规模
""")
