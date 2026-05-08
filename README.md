# data-scientist-core v1.9.1

> **经营体检系统** — 对标字节3-1级 / 阿里P8数据科学家的AI数据分析引擎。

**2026-05-08 更新**：达尔文优化 R1-R3，SKILL质量从69.5→84.5分。

## 核心理念

知道用哪个方法，这叫知识。
知道在什么情况下用哪个方法，这叫判断力。
判断力，是方法论真正能给你的东西。

## 核心能力

- **四层架构**：L1(14便捷入口) → L2(27路由模式) → L3(12模块43方法) → L4(22叙事方法)
- **经营体检报告**：四Section HTML报告（条线总览→末位分析→横向对标→预警清单）
- **SVG可视化引擎**：折线/柱状/热力图/漏斗，零依赖纯字符串拼接
- **过程指标诊断**：相关性分析+差距分解+根因定位
- **末位排名亮灯**：红黄绿灯三级预警（🟢🟡🔴）
- **43种分析方法**：归因(Delta/LMDI/链式/分层)·DID·PSM·A/B测试·聚类·RFM·回归·随机森林·STL时序·波士顿矩阵·杜邦ROE·盈亏平衡·Uplift增益模型·过程诊断…

## 架构

```
用户输入
  ↓
L1 业务场景（14个便捷入口）
  ↓
L2 分析导航（27个语义路由模式，BM25+关键词混合匹配）
  ↓
L3 度量引擎（12个模块，43个方法）
  ↓
L4 数据叙事（22个方法：matplotlib可视化 + SVG引擎 + 经营体检报告 + 过程诊断渲染）
```

## 安装

```bash
git clone https://github.com/xiaoshiyilangzhao1996-droid/data-scientist-core.git \
  ~/.openclaw/workspace/skills/data-scientist-core

cd ~/.openclaw/workspace/skills/data-scientist-core
pip install -r requirements.txt
```

## 快速使用

### 自动路由（不确定用哪个时）

```python
from data_scientist_core import DataScientistCore

ds = DataScientistCore()
result = ds.analyze(df=df, goal="分析GMV下降原因")
```

### 经营体检报告

```python
from l4_storytelling import Storytelling

s = Storytelling(output_dir='./output')
result = s.generate_health_check_report(data=df, config={
    'dimensions': ['条线', '省区', '场地'],
    'metrics': ['单位成本', '总成本', '操作量'],
    'period_col': '月份',
    'current_period': '2026-03',
    'prev_period': '2026-02',
    'red_light_rules': [{'metric': '单位成本', 'direction': 'up', 'threshold': 0.05}],
})
# → 四Section HTML报告
```

### 过程指标诊断

```python
from l3_engine import ProcessDiagnosis

pd_engine = ProcessDiagnosis()
result = pd_engine.process_diagnosis(
    main_df=cost_df,
    process_df=process_df,
    main_key='场地编码',
    process_key='场地编码',
    main_metric='单位成本',
    process_metrics=['人效', '出勤率', '临时工占比']
)
# → 相关性分析 + 差距分解 + 根因结论 + 行动建议
```

## 典型场景

| 场景 | 推荐模式 | 调用 |
|------|---------|------|
| 为什么指标跌了/涨了 | 归因 | `ds.attribution_analysis()` |
| 活动/改版有没有效 | DID | `ds.did_analysis()` |
| A/B测试结果判断 | 对比 | `ds.ab_test()` |
| 用户如何分群 | 聚类 | `ds.clustering_analysis()` |
| 经营健康吗 | 体检 | `Storytelling().generate_health_check_report()` |
| 过程指标根因 | 诊断 | `ProcessDiagnosis().process_diagnosis()` |
| 成本占比/主次分析 | 帕累托 | `ds.pareto_analysis()` |
| 多组织横向对比 | 分层对比 | B3路由 |
| 时序趋势与异常 | 时序 | `ds.stl_decomposition()` |

## 文件结构

```
scripts/
├── data_scientist_core.py  — L1 便捷入口
├── l2_router.py            — L2 语义路由
├── l3_engine.py            — L3 分析引擎（12模块43方法）
├── l4_storytelling.py      — L4 可视化+报告+SVG引擎
├── eda_profiler.py         — EDA数据画像
└── test_all.py             — 测试套件
```

## 版本历史

- **v1.9.1**（2026-05-08）— 达尔文优化：TL;DR+执行原则+检查点+示例数据+简洁性约束+B3路由
- **v1.9**（2026-04-16）— 经营体检系统：SVG引擎+体检报告+过程诊断+末位亮灯
- **v1.8**（2026-04-16）— 洞察深度升级+报告叙事重构
- **v1.5**（2026-04-13）— L2路由补全至27个模式
- **v1.4**（2026-04-08）— 快速决策树+LangChain集成

---

*适合数据分析师、数据产品经理、策略运营*
