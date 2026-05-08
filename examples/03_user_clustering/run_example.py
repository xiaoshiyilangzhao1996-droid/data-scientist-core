#!/usr/bin/env python3
"""
Example 03: 用户聚类分群分析
================================
场景：20个用户，基于RFM三维特征自动分群

数据格式：
    - recency: 最近一次购买距今天数
    - frequency: 购买频次
    - monetary: 总消费金额

运行：
    cd examples/03_user_clustering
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
print(df.head(10).to_string(index=False))

print("\n" + "=" * 60)
print("Step 2: 执行K-Means分群")
print("=" * 60)

ds = DataScientistCore(output_dir=os.path.join(script_dir, 'results'))
result = ds.clustering_analysis(
    df=df,
    feature_cols=['recency', 'frequency', 'monetary'],
    n_clusters=4,
    run_precheck=False  # 样本量>=30才可设为False
)

df_c = result['data']['df'] if result.get('data') else None
print("\n【分群结果（前10行）】")
print(df_c.head(10).to_string(index=False) if df_c is not None else 'None')

print(f"\n【各簇画像】")
summary = result['data']['summary']
for cid, info in summary.items():
    print(f"  簇{int(cid)}: {int(info['count'])}人 "
          f"| R={info['recency']:.0f}天 F={info['frequency']:.1f}次 M={info['monetary']:.0f}元")

ins = result.get('insight', '')
if ins:
    d = ins if isinstance(ins, dict) else {}
    profiles = d.get('cluster_profiles', {})
    print(f"\n【洞察】")
    for cid, profile in profiles.items():
        label = profile.get('label', f'簇{cid}')
        print(f"  {label}: {profile.get('strategy', '')}")

print("\n" + "=" * 60)
print("Step 3: 运营策略")
print("=" * 60)
print("""
高价值核心（簇X，R低/F高/M高）：
  -> VIP专属服务，不要打扰，让其持续复购

活跃普通（簇X，F高/M中等）：
  -> 提升客单价，推荐高价值商品

潜力用户（簇X，R低/F低/M低）：
  -> 激活消费频次，培育购买习惯

流失风险（簇X，R高）：
  -> 立即召回，设置流失预警
""")
