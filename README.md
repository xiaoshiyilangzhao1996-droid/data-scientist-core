# 数据科学家核心 Skill

> **data-scientist-core** — 对标字节3-1级 / 阿里P8数据科学家的AI数据分析引擎。

## 核心理念

知道用哪个方法，这叫知识。
知道在什么情况下用哪个方法，这叫判断力。
判断力，是方法论真正能给你的东西。

## 核心能力

- **四层架构**：L1业务场景 → L2分析导航（27个模式）→ L3度量引擎（32个方法）→ L4数据叙事（可视化+洞察）
- **32种分析方法**：归因（Delta/LMDI/链式）· DID双差分 · A/B测试 · 聚类 · 回归 · 随机森林 · STL时序 · 波士顿矩阵 · 杜邦ROE · 功效分析 · PSM倾向得分 · Uplift增益模型 …
- **输入**：数据 + 分析目标 → **输出**：可视化报告 + 业务洞察 + 行动建议
- **避坑指南**：每种方法的常见错误、选型陷阱、业务场景适配

## 安装

```bash
git clone https://github.com/xiaoshiyilangzhao1996-droid/data-scientist-core.git \
  ~/.openclaw/workspace/skills/data-scientist-core

cd ~/.openclaw/workspace/skills/data-scientist-core
pip install -r requirements.txt
```

## 快速使用

```python
from data_scientist_core import DataScientistCore

ds = DataScientistCore()

result = ds.analyze(
    df=df,
    goal="分析GMV下降原因",
    analysis_type='attribution',
    params={'value_col': 'gmv', 'group_col': 'channel'}
)

print(result['insight'])   # 业务洞察
print(result['chart'])     # 图表路径
```

## 典型场景

| 场景 | 推荐模式 |
|------|---------|
| 为什么指标跌了/涨了 | `attribution` / `lmdi` |
| 活动/改版有没有效 | `did` |
| A/B测试结果判断 | `ab_ttest` / `ab_chisquare` |
| 用户如何分群 | `clustering` |
| 产品组合健康度 | `boston` |
| 时序趋势与异常 | `stl` / `anomaly` |

---

*适合数据分析师、数据产品经理、策略运营*
