# data-scientist-core 全面审查报告

审计时间：2026-04-15

## 审计范围与方法
- 新增并执行脚本：`audit_check.py`
- 审计动作：
  - 使用 `ast.parse` 解析全部 `.py` 文件
  - 提取所有 public 方法/函数（非下划线开头）
  - 统计每个文件的方法数
  - 校验 `scripts/l2_router.py` 引用方法是否存在于 `scripts/l3_engine.py`
  - 检查未使用 import
- 执行结果文件：`audit_results.json`
- 关键执行输出：
  - Audited 8 Python files
  - L2 referenced methods: 27
  - L3 available methods: 32
  - Missing in L3: 19
  - Files with unused imports: 4

## 数字核验（声称 vs 实际）

### 1) SKILL.md 声称值
- `SKILL.md:86` 声称：L2 为 27 模式，L3 为 32 方法

### 2) 代码实测值（AST）
- L2 Pattern 数：27（`scripts/l2_router.py` 中 `Pattern(...)` 调用计数）
- L3 public 方法数：32（`scripts/l3_engine.py` 的类内 public 方法）

### 3) 核验结论
- L2：`27 (声称) == 27 (实际)`
- L3：`32 (声称) == 32 (实际)`
- 结论：就“总数”而言，`SKILL.md` 与代码一致。

## 功能真实性（声称但未实现 / 不可用）

### A. L2 路由宣称方法与 L3 实现不一致（19 个缺失）
`l2_router.py` 的 `l3_methods` 中，下列方法名在 `l3_engine.py` 不存在：
- `CUPED_variance_reduction`
- `abtest_full_analysis`
- `between_within_decompose`
- `break_even_analysis`
- `chain_decompose`
- `cohort_analysis`
- `did_estimate`
- `dupont_decompose`
- `effect_size_cohens_d`
- `funnel_analysis`
- `linear_regression`
- `multiple_testing_correction`
- `ps_match`
- `ps_weighting`
- `random_forest`
- `roc_analysis`
- `seasonal_decompose`
- `sensitivity_analysis`
- `sequential_test`

结论：L2 到 L3 的方法签名契约存在大量“名义存在、实际未实现/未对齐”的情况，影响“自动路由可执行性”。

### B. 文档宣称自动路由，但核心入口未实现
- `SKILL.md:44` 声称可以 `analysis_type=None` 自动路由。
- 实际 `DataScientistCore.analyze` 签名要求 `analysis_type: str`，无 `None` 分支与路由调用（`scripts/data_scientist_core.py:129-132`）。

结论：自动路由能力为文档宣称，但在核心入口不可直接用。

## 接口一致性问题

1. DID 输出字段命名不一致（会导致绘图/洞察失败）
- L3 返回：`parallel_trend`、`means.treat_pre/treat_post`（`scripts/l3_engine.py:218-222`）
- L4 读取：`parallel_trend_test`、`means.treatment_pre/treatment_post`（`scripts/l4_storytelling.py:100-101,126,294`）
- 结果：`plot_did` / `generate_insight_did` 直接调用会 `KeyError`。

2. `ab_test` 便捷接口与文档示例不一致
- 文档示例用：`ds.ab_test(..., conversion_col='converted', method='chisquare')`（`SKILL.md:196`）
- 代码签名强制 `value_col` 位置参数（`scripts/data_scientist_core.py:228`）
- 结果：按文档调用会报 `TypeError`（缺少 `value_col`）。

3. L4 `generate_report` 与 L3/L2 返回结构不一致
- `generate_report(clustering)` 需要 `result['summary']`、`result['feature_cols']`（`scripts/l4_storytelling.py:437-440`）
- 但 `DataScientistCore.analyze('clustering')` 返回 `result['data']`（summary dict）+ `result['labeled_data']`，无上述键。
- `generate_report(pareto)` 需要 `result['df']`、`result['a_pct']` 等（`scripts/l4_storytelling.py:444-448`），`analyze('pareto')` 仅返回 `result['data']` DataFrame。

## Bug 清单

1. 严重：DID 报告链路字段不匹配，运行即错
- 位置：`scripts/l4_storytelling.py:100-101,126` vs `scripts/l3_engine.py:218-222`
- 影响：DID 图表和洞察生成不可用。

2. 高：A/B 卡方便捷接口不可按文档调用
- 位置：`scripts/data_scientist_core.py:228-232` + `SKILL.md:196`
- 影响：用户按官方示例调用失败。

3. 中：帕累托累计百分比被重复乘 100
- 位置：`scripts/l4_storytelling.py:200`
- 原因：`cumsum_pct` 在 L3 已是百分值（0-100），绘图再次 `*100`。
- 影响：右轴数据放大 100 倍，图表误导。

4. 中：`TimeSeries.stl_decomposition` 中存在不可达重复代码块
- 位置：`scripts/l3_engine.py:468-489`
- 现象：`return` 后仍保留一段异常检测逻辑（永不执行）。
- 影响：维护成本高，易引入误解/回归。

5. 低：未使用 import（4 文件）
- `scripts/data_scientist_core.py`：`Optional`, `Tuple`, `Union`
- `scripts/l2_router.py`：`Tuple`, `field`, `sys`
- `scripts/l4_storytelling.py`：`Optional`, `Union`
- `audit_check.py`：`Tuple`

## 方法统计（按文件）
- `scripts/l3_engine.py`: 32
- `scripts/data_scientist_core.py`: 14
- `scripts/l4_storytelling.py`: 8
- `scripts/l2_router.py`: 4
- `examples/*/run_example.py`: 0
- `audit_check.py`: 14

说明：统计口径为“public 顶层函数 + direct class methods”，不含私有方法与嵌套函数。

## 改进建议

1. 统一 L2→L3 方法命名契约
- 建议建立单一映射表（例如 `METHOD_ALIASES`），在 CI 中强制校验 `l2_router` 声明方法必须可解析到 `l3_engine`。

2. 修复 DID 字段契约
- 选一套统一命名（建议 `parallel_trend` + `treat_pre/treat_post` 或全量 `treatment_*`），并同步改造 L3 输出与 L4 消费。

3. 修复 `ab_test` 参数模型
- 方案 A：将签名改为 `value_col: Optional[str] = None, conversion_col: Optional[str] = None`
- 方案 B：拆分 `ab_test_ttest()` 与 `ab_test_chisquare()` 便捷入口，避免歧义。

4. 清理不可达代码与未使用 import
- 删除 `stl_decomposition` return 后残留代码。
- 开启 linter（`ruff`/`flake8`）并加 pre-commit。

5. 对外文档与可执行接口同步发布
- 发布前执行“文档示例 smoke test”（将 SKILL.md 中代码块自动跑一遍）。

---

附：本次审计产物
- 脚本：`audit_check.py`
- 结果：`audit_results.json`
- 报告：`AUDIT_REPORT.md`
