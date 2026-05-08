# Batch 2 任务书：统计检验补全

## 目标
在 l3_engine.py 中扩展以下 6 个新方法（添加到对应的类中）。

## 文件
`/root/.openclaw/workspace/skills/data-scientist-core/scripts/l3_engine.py`

## 新增方法规格

### 1. Comparison.mann_whitney_u_test(group1, group2) -> Dict
Mann-Whitney U 检验（非参数两组比较）：
- 输入：两个 array-like
- 使用 scipy.stats.mannwhitneyu(alternative='two-sided')
- 返回：{"u_statistic": float, "p_value": float, "effect_size_r": float, "significant": bool, "message": str}
- effect_size_r = Z / sqrt(N)，Z 从 rankdata 计算

### 2. Comparison.kruskal_wallis_test(*groups) -> Dict
Kruskal-Wallis 检验（非参数多组比较）：
- 输入：多个 array-like
- 使用 scipy.stats.kruskal
- 返回：{"h_statistic": float, "p_value": float, "df": int, "significant": bool, "n_groups": int, "message": str}

### 3. Comparison.anova_oneway(df, value_col, group_col) -> Dict
单因素方差分析：
- 输入：DataFrame + 数值列名 + 分组列名
- 使用 scipy.stats.f_oneway
- 同时计算 eta-squared 效应量
- 前置：检查每组 n>=5，正态性（Shapiro），方差齐性（Levene）
- 返回：{"f_statistic": float, "p_value": float, "eta_squared": float, "levene_p": float, "normality_pass": bool, "groups_summary": [...], "significant": bool, "message": str}

### 4. Comparison.anova_twoway(df, value_col, factor_a_col, factor_b_col) -> Dict
双因素方差分析：
- 使用 statsmodels 公式接口：ols + anova_lm
- 返回各主效应和交互效应的 F/p
- 返回：{"factor_a": {"f": float, "p": float, "significant": bool}, "factor_b": {...}, "interaction": {...}, "message": str}

### 5. Comparison.chi_square_independence(df, col_a, col_b) -> Dict
卡方独立性检验：
- 使用 scipy.stats.chi2_contingency
- 构建 crosstab
- 返回：{"chi2": float, "p_value": float, "dof": int, "cramers_v": float, "expected_freq": list, "significant": bool, "message": str}
- Cramér's V = sqrt(chi2 / (n * min(r-1, c-1)))

### 6. Comparison.multiple_comparison_correction(p_values, method='bh', alpha=0.05) -> Dict
多重比较校正：
- method: 'bonferroni' / 'bh' (Benjamini-Hochberg FDR)
- 输入：p_values list 或 array
- Bonferroni: adjusted_p = p * n_tests（cap at 1.0）
- BH-FDR: 按 p 值排序，adjusted_p = p * n_tests / rank
- 返回：{"method": str, "original_p": [...], "adjusted_p": [...], "significant": [bool, ...], "n_tests": int, "alpha": float, "message": str}

## 约束
- 只用 pandas/numpy/scipy/statsmodels（已有依赖）
- 每个方法的 message 要有中文友好提示
- 不修改现有方法
- 在 Comparison 类中添加这些方法（anova_twoway 需要从 statsmodels 导入 ols 和 anova_lm，在文件顶部添加 import）

## 验收
1. ast.parse 通过
2. 6 个新方法能 import 并用随机数据跑通
3. 返回结构符合规格
