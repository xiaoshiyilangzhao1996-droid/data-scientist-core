# data-scientist-core v1.4

**对标字节3-1级/阿里P8数据科学家的AI数据分析核心引擎**

---

## 定位

四层架构数据分析引擎。输入数据+分析目标，输出可视化报告+洞察+行动建议。

**前置要求**：需要Python环境 + pandas/numpy/scipy/scikit-learn/statsmodels依赖安装。仅支持结构化CSV数据（Sheet/L4叙事层）。

---

## 快速决策树（第一关，先问自己这3个问题）

遇到分析需求时，按顺序问：

**① 你想知道什么？**

| 目标 | 分析类型 | 调用的便捷方法 |
|------|---------|--------------|
| 哪个因子导致变化了 | 归因分析 | `ds.attribution_analysis()` |
| 活动/政策真实有效吗 | 因果推断 | `ds.did_analysis()` |
| 用户怎么分层/分群 | 用户研究 | `ds.clustering_analysis()` |
| 怎么比较两组差异 | 对比分析 | `ds.ab_test()` |
| 哪个渠道/产品最关键 | 帕累托 | `ds.pareto_analysis()` |
| 转化哪里漏了 | 漏斗分析 | `ds.funnel_analysis()` |
| 时间趋势怎么样 | 时序分解 | `ds.stl_decomposition()` |
| 有没有异常值 | 异常检测 | `ds.anomaly_detection()` |
| 产品组合健康吗 | 波士顿矩阵 | `ds.boston_analysis()` |
| 卖多少回本 | 盈亏平衡 | `ds.break_even_analysis()` |
| ROE驱动因子是什么 | 杜邦分析 | `ds.dupont_analysis()` |

不知道选哪个 → 用 `ds.analyze(df, goal="一句话描述你的问题", analysis_type=None)` 自动路由

---

## 安装

```bash
pip install -r requirements.txt
# 核心依赖：pandas numpy scipy scikit-learn statsmodels
```

---

## 快速开始

```python
from data_scientist_core import DataScientistCore

ds = DataScientistCore()

# 归因分析
result = ds.analyze(
    df=df,
    goal="分析GMV下降原因",
    analysis_type='attribution',
    params={
        'value_col': 'gmv',
        'group_col': 'channel',
        'period_col': 'month'
    }
)

print(result['data'])     # 分析结果表
print(result['insight'])  # 洞察文本
print(result['chart'])    # 图表路径（PNG）
```

---

## 四层架构

```
用户输入 → L1 业务场景（用户自定义）→ L2 分析导航（27模式）→ L3 度量引擎（32方法）→ L4 数据叙事（可视化+洞察）
```

---

## L2 分析导航（27个模式）

| analysis_type | 适用场景 | 关键词 |
|-------------|---------|--------|
| `attribution` | 各因子对变化的贡献量 | "为什么跌了" |
| `lmdi` | 多因子乘法结构分解 | "量×价分解" |
| `funnel` | 路径转化漏斗 | "哪步流失最多" |
| `comparison` | 两组均值差异（t检验） | "A比B好吗" |
| `pareto` | 主要矛盾识别 | "抓哪20%的因子" |
| `did` | 政策/活动的真实效果 | "活动有没有效" |
| `clustering` | 用户自动分群 | "用户怎么分层" |
| `regression` | 线性回归+VIF共线性 | "哪些因子影响最大" |
| `rf` | 随机森林+特征重要性 | "特征排序" |
| `ab_ttest` | A/B测试（连续指标） | "新版比旧版好吗" |
| `ab_chisquare` | A/B测试（转化率等比例） | "转化率有提升吗" |
| `ab_power` | A/B测试功效分析 | "需要多少样本" |
| `stl` | 时序趋势分解 | "季节性怎么样" |
| `anomaly` | 异常值检测 | "有没有异常点" |
| `boston` | 波士顿矩阵 | "产品组合健康吗" |
| `dupont` | 杜邦ROE分解 | "ROE的驱动因子" |
| `break_even` | 盈亏平衡分析 | "卖多少才回本" |

---

## L3 度量引擎（32个方法）

**v1.3新增**：FunnelAnalysis · ABTest · TimeSeries · Business

| 模块 | 方法 | 核心功能 |
|------|------|---------|
| **Precheck** | `check_missing` | 缺失值检测（threshold=0.3默认） |
| | `check_variance` | 零方差/常量列检测 |
| | `check_sample_size` | 样本量充足性（min=30） |
| | `check_distribution` | 偏度/峰度分布检验 |
| **Attribution** | `delta_attribution` | Delta贡献度法（加法归因） |
| | `lmdi_decompose` | LMDI乘法因子分解 |
| | `chain_attribution` | 链式序贯归因（漏斗路径） |
| | `stratified_attribution` | 分层归因（高/低价值层内归因） |
| **FunnelAnalysis** | `funnel_conversion` | 漏斗转化分析（含瓶颈定位） |
| | `retention_cohort` | 同期群留存矩阵 |
| **Comparison** | `ttest_independent` | Welch t检验 + Cohen's d效应量 |
| | `pareto_analysis` | 帕累托ABC分类（threshold=0.8） |
| | `stratified_comparison` | 分层组间对比（控制混淆变量） |
| **CausalInference** | `difference_in_differences` | DID双重差分 + 平行趋势检验 |
| | `psm_matching` | 倾向得分匹配（PSM-ATT估计） |
| | `uplift_modeling` | Uplift增益建模（S-learner） |
| **UserResearch** | `kmeans_clustering` | K-Means聚类（自动选K+轮廓系数） |
| | `rfm_analysis` | RFM分析（高价值/潜力/流失分层） |
| | `cohort_retention` | 周期同期群留存率矩阵 |
| **Prediction** | `linear_regression_with_vif` | 线性回归 + VIF共线性诊断 |
| | `random_forest_with_importance` | 随机森林回归/分类 + 特征重要性 |
| | `logistic_regression` | 逻辑回归 + Odds Ratio |
| **ABTest** | `ab_test_ttest` | t检验 + 置信区间 + 提升率 |
| | `ab_test_chisquare` | 卡方检验（比例差异） |
| | `ab_test_power` | 功效分析（MDE计算） |
| **TimeSeries** | `stl_decomposition` | STL趋势分解（Trend+Seasonal+Resid） |
| | `anomaly_detection` | IQR/Z-score异常检测 |
| **Business** | `boston_matrix` | BCG矩阵（明星/现金牛/问题/瘦狗） |
| | `dupont_roe` | 杜邦ROE三因子分解 |
| | `break_even` | 盈亏平衡点 + 边际贡献率 |
| **CrossValidation** | `validate_attribution` | 归因稳健性（贡献率总和≈100%） |
| | `validate_clustering` | 聚类有效性（最小簇+轮廓系数） |

---

## 便捷方法速查

```python
# 归因
ds.attribution_analysis(df, value_col='gmv', group_col='channel', period_col='month')

# DID
ds.did_analysis(df, outcome_col='gmv', group_col='group', period_col='period',
                treatment_value='A', control_value='B')

# 用户分群
ds.clustering_analysis(df, feature_cols=['r','f','m'], n_clusters=4)

# A/B测试
ds.ab_test(df, value_col='gmv', group_col='version', method='ttest')
ds.ab_test(df, conversion_col='converted', group_col='version', method='chisquare')

# 漏斗分析
ds.funnel_analysis(df, step_cols=['uv','click','order','pay'])

# 波士顿矩阵
ds.boston_analysis(df, product_col='sku', market_growth_col='growth',
                  market_share_col='share', revenue_col='gmv')

# 杜邦ROE
ds.dupont_analysis(df, net_profit_col='profit', revenue_col='revenue',
                   assets_col='assets', equity_col='equity')

# 盈亏平衡
ds.break_even_analysis(df, fixed_cost_col='fc', variable_cost_col='vc', price_col='price')
```

---

## 数据格式要求

| analysis_type | 必需列 |
|-------------|--------|
| attribution | value_col + group_col + period_col |
| funnel | step_cols（每个步骤的数值列） |
| comparison | value_col + group_col |
| pareto | value_col + category_col |
| did | outcome_col + group_col + period_col |
| clustering | feature_cols（数值特征） |
| regression/rf | target_col + feature_cols |
| ab_ttest | value_col + group_col |
| ab_chisquare | conversion_col(0/1) + group_col |
| stl | date_col + value_col |
| boston | product_col + growth + share + revenue |
| dupont | profit + revenue + assets + equity |

---

## ⚠️ 避坑必读

**分析前必做最小检查**：
```python
check = ds.run_precheck(df)
if not check['pass']:
    print("数据异常:", check)
    # 参见 anti-patterns.md 完整避坑指南
```

常见误区：
- ❌ p<0.05 ≠ 有业务价值（还须看效应量）
- ❌ 转化率不要用t检验，用卡方检验
- ❌ DID前必须做平行趋势检验
- ❌ 聚类前必须标准化特征
- ❌ VIF>10的变量必须处理后再回归

---

## 依赖

```bash
pip install pandas numpy scipy scikit-learn statsmodels matplotlib reportlab openpyxl
```

```
pandas>=1.5.0
numpy>=1.23.0
scipy>=1.9.0
scikit-learn>=1.2.0
statsmodels>=0.13.0
matplotlib>=3.5.0
reportlab>=4.0.0
openpyxl>=3.0.0
```

**前置要求说明**：本引擎面向有Python基础、了解基本统计概念（如均值、方差、p值）的用户设计。零基础用户建议先了解：归因分析（Delta/LMDI）、t检验、A/B测试、P值的基本概念。

**数据格式**：仅支持结构化CSV/XLSX数据（含表头，第一行为字段名）。不支持非结构化数据（文本/图片/日志）。

---

## 与LangChain/Agent框架集成

```python
# 作为LangChain Tool使用
from langchain.agents import initialize_agent, Tool
from data_scientist_core import DataScientistCore

ds = DataScientistCore()

analysis_tool = Tool(
    name="数据分析",
    func=lambda input: str(ds.analyze(
        df=pd.read_csv(input['file']),
        goal=input['goal'],
        analysis_type=input.get('type')
    )),
    description="当用户提供了CSV数据并询问分析问题时使用。输入包含goal和可选的analysis_type。"
)

agent = initialize_agent(
    [analysis_tool],
    llm=your_llm,
    agent="zero-shot-react-description"
)
```

---

## 版本历史

**v1.4**（2026-04-08）
- 新增：快速决策树（11种场景入口对照表）
- 新增：LangChain集成示例
- 明确：CSV-only限制、数据前置要求说明
- 改进：便捷方法示例补充

**v1.3**（2026-04-04）
- 新增：FunnelAnalysis · ABTest · TimeSeries · Business
- 新增：链式归因、分层归因、PSM、Uplift、STL分解、异常检测、波士顿矩阵、杜邦ROE、盈亏平衡
- 修复：v1.2.0文件上传0字节问题
- 改进：所有方法含友好错误提示

**v1.2**（2026-04-03）众测版发布
