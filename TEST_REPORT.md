# 测试报告

## 测试概要
- 测试时间：2026-04-15 22:55:53
- 通过/失败/跳过：64/1/0

## 详细结果

### 导入测试
| 方法 | 状态 | 备注 |
|------|------|------|
| import l2_router | ✅ | ok |
| import l3_engine | ✅ | ok |
| import l4_storytelling | ✅ | ok |
| import data_scientist_core | ✅ | ok |

### L3 引擎测试
| 方法 | 状态 | 备注 |
|------|------|------|
| Precheck.check_missing | ✅ | normal+threshold |
| Precheck.check_variance | ✅ | normal+zero |
| Precheck.check_sample_size | ✅ | n=100+n=5 |
| Precheck.check_distribution | ✅ | normal+skewed |
| Attribution.delta_attribution | ✅ | sum≈100 |
| Attribution.lmdi_decompose | ✅ | 2 factors |
| Attribution.chain_attribution | ✅ | 4-step |
| Attribution.stratified_attribution | ✅ | strata attribution |
| FunnelAnalysis.funnel_conversion | ✅ | overall conversion |
| FunnelAnalysis.retention_cohort | ✅ | cohort retention |
| Comparison.ttest_independent | ✅ | ttest keys |
| Comparison.pareto_analysis | ✅ | ABC classification |
| Comparison.stratified_comparison | ✅ | stratified compare |
| CausalInference.difference_in_differences | ✅ | DID |
| CausalInference.psm_matching | ✅ | PSM |
| CausalInference.uplift_modeling | ✅ | uplift |
| UserResearch.kmeans_clustering | ✅ | auto-k |
| UserResearch.rfm_analysis | ✅ | rfm |
| UserResearch.cohort_retention | ✅ | cohort retention |
| Prediction.linear_regression_with_vif | ✅ | linear+vif |
| Prediction.random_forest_with_importance(regression) | ✅ | rf regression |
| Prediction.random_forest_with_importance(classification) | ✅ | rf classification |
| Prediction.logistic_regression | ✅ | logit |
| ABTest.ab_test_ttest | ✅ | ab ttest |
| ABTest.ab_test_chisquare | ✅ | ab chisquare |
| ABTest.ab_test_power | ✅ | ab power |
| TimeSeries.stl_decomposition | ✅ | stl |
| TimeSeries.anomaly_detection(iqr+zscore) | ✅ | iqr+zscore |
| Business.boston_matrix | ✅ | boston |
| Business.dupont_roe | ✅ | dupont |
| Business.break_even | ✅ | break-even |
| CrossValidation.validate_attribution | ✅ | validate attribution |
| CrossValidation.validate_clustering | ✅ | validate clustering |

### L2 路由测试
| 方法 | 状态 | 备注 |
|------|------|------|
| SemanticRouter route/explain/METHOD_MAP | ❌ | TypeError: string indices must be integers, not 'str'; TypeError: string indices must be integers, not 'str' |

### L4 叙事测试
| 方法 | 状态 | 备注 |
|------|------|------|
| plot_attribution | ✅ | ok |
| plot_did(parallel_trend) | ✅ | parallel_trend key |
| plot_did(parallel_trend_test) | ✅ | parallel_trend_test key |
| plot_pareto(cumsum_pct check) | ✅ | no duplicated *100 |
| plot_clustering | ✅ | cluster chart |
| generate_report(attribution) | ✅ | ok |
| generate_report(did) | ✅ | ok |
| generate_report(clustering) | ✅ | ok |
| generate_report(pareto) | ✅ | ok |

### 集成测试
| 方法 | 状态 | 备注 |
|------|------|------|
| DataScientistCore.analyze(attribution) | ✅ | has data |
| DataScientistCore.analyze(lmdi) | ✅ | has data |
| DataScientistCore.analyze(funnel) | ✅ | has data |
| DataScientistCore.analyze(comparison) | ✅ | has data |
| DataScientistCore.analyze(pareto) | ✅ | has data |
| DataScientistCore.analyze(did) | ✅ | has data |
| DataScientistCore.analyze(clustering) | ✅ | has data |
| DataScientistCore.analyze(regression) | ✅ | has data |
| DataScientistCore.analyze(rf) | ✅ | has data |
| DataScientistCore.analyze(ab_ttest) | ✅ | has data |
| DataScientistCore.analyze(ab_chisquare) | ✅ | has data |
| DataScientistCore.analyze(ab_power) | ✅ | has data |
| DataScientistCore.analyze(stl) | ✅ | has data |
| DataScientistCore.analyze(anomaly) | ✅ | has data |
| DataScientistCore.analyze(boston) | ✅ | has data |
| DataScientistCore.analyze(dupont) | ✅ | has data |
| DataScientistCore.analyze(break_even) | ✅ | has data |

### Bug 修复验证测试
| 方法 | 状态 | 备注 |
|------|------|------|
| STL dead code removed | ✅ | return is final statement |

## Bug 修复验证
- [x] DID 字段兼容性
- [x] 帕累托 cumsum_pct 不重复乘100
- [x] STL 死代码已清理
- [ ] L2→L3 映射完整
