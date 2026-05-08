# data-scientist-core v2.0 迭代计划

## 目标
从"入门工具箱"升级到"真正的 AI 数据科学家引擎"

## 迭代批次

### Batch 1: 自动 EDA + 数据画像（最核心）
**文件**: `scripts/eda_profiler.py`（新建）
**方法数**: 6-8

| 方法 | 功能 | 优先级 |
|------|------|--------|
| `profile_data` | 全量数据画像（类型推断、统计摘要、分布检测） | P0 |
| `detect_outliers_eda` | 自动异常列检测（基于 IQR/Z-score 多列扫描） | P0 |
| `suggest_analysis` | 基于数据特征推荐分析路径（列类型→模式推荐） | P0 |
| `check_data_quality` | 数据质量评分（缺失率、重复率、一致性、完整性） | P0 |
| `auto_clean` | 自动清洗（缺失填充、异常处理、类型转换） | P1 |
| `correlation_matrix` | Pearson/Spearman 相关系数矩阵 + 热力图 | P0 |
| `distribution_analysis` | 多列分布分析（正态性、偏度、峰度） | P1 |
| `segment_overview` | 按分类列自动分组统计 | P1 |

### Batch 2: 统计检验补全
**文件**: `scripts/l3_engine.py`（扩展）
**方法数**: +6

| 方法 | 功能 | 优先级 |
|------|------|--------|
| `mann_whitney_u_test` | Mann-Whitney U 检验（非参数两组比较） | P0 |
| `kruskal_wallis_test` | Kruskal-Wallis 检验（非参数多组比较） | P0 |
| `anova_oneway` | 单因素方差分析 | P0 |
| `anova_twoway` | 双因素方差分析 | P1 |
| `chi_square_independence` | 卡方独立性检验 | P0 |
| `multiple_comparison_correction` | 多重比较校正（Bonferroni + BH-FDR） | P0 |

### Batch 3: 时间序列预测
**文件**: `scripts/l3_engine.py`（扩展 TimeSeries 类）
**方法数**: +4

| 方法 | 功能 | 优先级 |
|------|------|--------|
| `prophet_forecast` | Prophet 预测（趋势+季节+节假日） | P0 |
| `arima_forecast` | ARIMA 自动定阶预测 | P1 |
| `event_study` | 事件研究图（DID 前后趋势可视化） | P0 |
| `change_point_detection` | 变点检测（结构性突变） | P1 |

### Batch 4: 方法编排 Pipeline
**文件**: `scripts/pipeline.py`（新建）
**方法数**: 4-5

| 方法 | 功能 | 优先级 |
|------|------|--------|
| `AnalysisPipeline` | 可编排分析流水线 | P0 |
| `step_clean` | 清洗步骤 | P0 |
| `step_analyze` | 分析步骤 | P0 |
| `step_validate` | 验证步骤 | P0 |
| `step_report` | 报告生成步骤 | P0 |

### Batch 5: 指标拆解树
**文件**: `scripts/metric_tree.py`（新建）
**方法数**: 4-5

| 方法 | 功能 | 优先级 |
|------|------|--------|
| `build_metric_tree` | 构建指标拆解树 | P0 |
| `metric_drill_down` | 指标下钻归因 | P0 |
| `metric_contribution` | 叶子指标贡献度计算 | P0 |
| `metric_alert` | 指标波动预警 | P1 |
| `metric_dashboard` | 指标看板数据输出 | P1 |

## 执行原则
- 每个 Batch 由隐曜拆解任务 → Codex 编码 → 隐曜验收
- 每个 Batch 完成后跑 ast.parse + 功能测试
- SKILL.md / 版本号在全部 Batch 完成后统一更新
- 新增依赖在 requirements.txt 中追加

## 目标版本
v2.0（新增约 25-30 个方法，总计 57-62 个方法）
