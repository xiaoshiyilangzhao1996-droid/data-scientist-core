# data-scientist-core v1.3

**字节3-1/阿里P8数据科学家核心分析能力 · 32个L3方法 · 27个L2模式 · 4层架构**

---

## 是什么

四层架构的 AI 数据分析引擎。将分析任务（自然语言）分解为具体分析模式，再调用标准化度量方法，输出结果 + 可视化 + 洞察。

## 快速开始

```bash
pip install -r requirements.txt
```

```python
from data_scientist_core import DataScientistCore

ds = DataScientistCore(output_dir='./output')

# 示例：渠道GMV归因
import pandas as pd
df = pd.DataFrame({
    'channel': ['APP','APP','小程序','小程序','H5','H5'],
    'month': ['2026-01','2026-02','2026-01','2026-02','2026-01','2026-02'],
    'GMV': [100000,85000,80000,75000,30000,25000]
})
result = ds.attribution_analysis(df, 'GMV', 'channel', 'month')
print(result['data'])
```

## 架构

```
用户（自然语言）→ L1业务场景 → L2分析导航（27模式）→ L3度量引擎（32方法）→ L4数据叙事（可视化+洞察）
```

## L3 方法一览

| 模块 | 方法数 | 核心功能 |
|------|--------|---------|
| Precheck | 4 | 缺失值、方差、样本量、分布 |
| Attribution | 4 | Delta、LMDI、链式、分层归因 |
| FunnelAnalysis | 2 | 漏斗转化、同期群留存 |
| Comparison | 3 | t检验、帕累托ABC、分层对比 |
| CausalInference | 3 | DID、PSM、Uplift |
| UserResearch | 3 | K-Means聚类、RFM、同期群分析 |
| Prediction | 3 | 线性回归+VIF、随机森林、逻辑回归 |
| ABTest | 3 | t检验、卡方、功效分析 |
| TimeSeries | 2 | STL分解、异常检测 |
| Business | 3 | 波士顿矩阵、杜邦ROE、盈亏平衡 |
| CrossValidation | 2 | 归因稳健性、聚类有效性 |
| **合计** | **32** | |

## 避坑指南

见 `anti-patterns.md`

## 依赖

- pandas, numpy, scipy, scikit-learn, statsmodels, matplotlib

## 自测

```bash
python scripts/data_scientist_core.py
```
