# data-scientist-core 测试方案

## 目标
对修复后的 data-scientist-core 执行全面功能测试，验证所有 32 个 L3 方法能正常运行，
L2 路由能正确解析，L4 可视化/报告不会报错。

## 项目位置
/root/.openclaw/workspace/skills/data-scientist-core/

## 测试步骤

### 步骤1：创建测试脚本 test_all.py

在 scripts/ 目录创建 test_all.py，包含以下测试：

#### 1.1 导入测试
- 导入所有 4 个模块，确认无 ImportError

#### 1.2 L3 引擎逐方法测试（32个方法全部覆盖）

对每个类、每个 public 方法编写测试用例：

**Precheck（4个）**
- check_missing: 正常数据 + 超阈值数据
- check_variance: 正常数据 + 零方差列
- check_sample_size: n=100 + n=5
- check_distribution: 正态分布 + 偏态数据

**Attribution（4个）**
- delta_attribution: 3渠道2时期数据，验证贡献率之和≈100%
- lmdi_decompose: 2因子数据
- chain_attribution: 4步漏斗数据
- stratified_attribution: 含分层列的数据

**FunnelAnalysis（2个）**
- funnel_conversion: 4步漏斗，验证 overall_conversion_rate
- retention_cohort: 用户×时期数据

**Comparison（3个）**
- ttest_independent: 两组数据，验证返回含 t_statistic/p_value
- pareto_analysis: 10类数据，验证 ABC 分类
- stratified_comparison: 分层对比

**CausalInference（3个）**
- difference_in_differences: DID 4组数据，验证 did_estimate 不为 None
- psm_matching: 含 treatment/outcome/covariates 数据
- uplift_modeling: 含 feature 数据

**UserResearch（3个）**
- kmeans_clustering: 自动 K，验证返回 DataFrame + dict
- rfm_analysis: 含 user/recency/frequency/monetary 数据
- cohort_retention: 用户×时期数据

**Prediction（3个）**
- linear_regression_with_vif: 含 target + 3 feature
- random_forest_with_importance: regression + classification
- logistic_regression: 二值 target

**ABTest（3个）**
- ab_test_ttest: A/B 两组
- ab_test_chisquare: 0/1 转化数据
- ab_test_power: 功效分析

**TimeSeries（2个）**
- stl_decomposition: 36个月数据
- anomaly_detection: IQR + Z-score

**Business（3个）**
- boston_matrix: 5产品数据
- dupont_roe: 财务数据
- break_even: 成本/价格数据

**CrossValidation（2个）**
- validate_attribution: 含 contribution_pct 的 DataFrame
- validate_clustering: 含 cluster 列的 DataFrame

#### 1.3 L2 路由测试
- 导入 SemanticRouter
- 用5个测试目标调用 route()，验证返回非空
- 验证 l3_resolved 中的方法都能通过 METHOD_MAP 解析
- 调用 router.explain() 不报错

#### 1.4 L4 叙事测试（重点验证 Bug 修复）
- plot_attribution: 用归因结果 DataFrame
- plot_did: 用 DID 结果 dict，**验证字段兼容性**（parallel_trend 和 parallel_trend_test 两种命名）
- plot_pareto: 用帕累托结果，**验证 cumsum_pct 不被重复乘100**
- plot_clustering: 用聚类结果
- generate_report: 对 4 种 analysis_type 各调一次

#### 1.5 端到端集成测试
- DataScientistCore.analyze() 对每种 analysis_type 执行一次
- 验证返回结构包含 'data' 键

#### 1.6 STL 死代码验证
- 确认 l3_engine.py 中 stl_decomposition 方法 return 语句后没有更多代码

### 步骤2：运行测试
```bash
cd /root/.openclaw/workspace/skills/data-scientist-core/scripts
python3 test_all.py
```

### 步骤3：输出报告
将测试结果写入 /root/.openclaw/workspace/skills/data-scientist-core/TEST_REPORT.md，格式：

```markdown
# 测试报告

## 测试概要
- 测试时间：...
- 通过/失败/跳过：X/Y/Z

## 详细结果

### L3 引擎测试
| 方法 | 状态 | 备注 |
|------|------|------|
| ... | ✅/❌ | ... |

### L2 路由测试
...

### L4 叙事测试
...

### 集成测试
...

## Bug 修复验证
- [ ] DID 字段兼容性
- [ ] 帕累托 cumsum_pct 不重复乘100
- [ ] STL 死代码已清理
- [ ] L2→L3 映射完整
```

## 注意事项
- 所有测试使用 numpy.random.seed(42) 确保可复现
- 每个测试用 try/except 包裹，失败的记录但不中断
- 重点关注之前 Codex 审查发现的 Bug 是否修复
