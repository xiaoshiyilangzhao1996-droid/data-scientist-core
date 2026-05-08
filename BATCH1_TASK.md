# Batch 1 任务书：自动 EDA + 数据画像

## 目标
在 `/root/.openclaw/workspace/skills/data-scientist-core/scripts/` 下新建 `eda_profiler.py`，
实现以下 8 个方法，全部为静态方法或独立函数，返回结构化 Dict 或 DataFrame。

## 环境约束
- import 只用 pandas/numpy/scipy/matplotlib，不引入新依赖
- matplotlib 用 `matplotlib.use('Agg')`
- 中文字体用 `NotoSansCJK`：`/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc`
- sys.path.insert 兼容含连字符目录

## 8 个方法的详细规格

### 1. `profile_data(df: pd.DataFrame) -> Dict`
全量数据画像：
- 总行数、总列数
- 每列：类型推断（numeric/datetime/categorical/text/boolean）、缺失数/缺失率、唯一值数
- 数值列：均值/中位数/标准差/min/max/Q1/Q3/偏度/峰度
- 分类列：top5 值及频率
- 返回格式：
```python
{
    "shape": (rows, cols),
    "columns": {
        "col_name": {
            "type": "numeric|categorical|datetime|text|boolean",
            "missing_count": int, "missing_pct": float,
            "unique_count": int,
            # 数值列额外：
            "mean": float, "median": float, "std": float,
            "min": float, "max": float, "q1": float, "q3": float,
            "skewness": float, "kurtosis": float,
            # 分类列额外：
            "top5": [(value, count), ...]
        }
    },
    "memory_mb": float,
    "duplicate_rows": int
}
```

### 2. `detect_outliers_eda(df: pd.DataFrame, threshold: float = 1.5) -> Dict`
自动异常列扫描：
- 对所有数值列计算 IQR 异常比例和 Z-score 异常比例
- 返回每列异常数量、异常比例、异常值范围
- 标记"异常严重"列（异常比例 > 5%）
- 返回格式：
```python
{
    "outlier_columns": [
        {
            "column": str, "iqr_outliers": int, "iqr_pct": float,
            "zscore_outliers": int, "zscore_pct": float,
            "severity": "high|medium|low"
        }, ...
    ],
    "clean_columns": [str, ...],
    "summary": "X/Y 列存在异常值"
}
```

### 3. `suggest_analysis(df: pd.DataFrame, goal: str = None) -> List[Dict]`
基于数据特征推荐分析路径：
- 扫描列类型，推断适合的分析模式
- 规则示例：
  - 有时间列 + 数值列 → 推荐 STL/趋势分析
  - 有分组列 + 数值列 → 推荐 ttest/ANOVA
  - 多个数值列 → 推荐 correlation/regression
  - 有 period 列 + group 列 → 推荐 DID
  - 有 step 列（递减数值） → 推荐 funnel
  - goal 非空时结合 goal 关键词加权
- 每个推荐返回：
```python
{
    "analysis_type": str,
    "reason": str,  # 为什么推荐
    "required_cols": [str, ...],  # 需要哪些列
    "missing_cols": [str, ...],   # 缺少哪些列（需要用户提供）
    "confidence": float  # 0-1
}
```

### 4. `check_data_quality(df: pd.DataFrame) -> Dict`
数据质量评分：
- 维度：完整性（缺失率）、唯一性（重复率）、一致性（类型混合）、时效性（日期列范围）
- 总分 0-100，各维度加权
- 返回：
```python
{
    "total_score": float,
    "completeness": {"score": float, "detail": str},
    "uniqueness": {"score": float, "detail": str},
    "consistency": {"score": float, "detail": str},
    "timeliness": {"score": float, "detail": str},
    "grade": "A|B|C|D|F",
    "suggestions": [str, ...]
}
```

### 5. `auto_clean(df: pd.DataFrame, strategy: str = "medium") -> Tuple[pd.DataFrame, Dict]`
自动清洗：
- strategy: "light"（只删全空行）、"medium"（填充+删除）、"aggressive"（填充+删除+编码+标准化）
- 缺失值处理：数值列用中位数填充，分类列用众数填充
- 删除缺失率 > 50% 的列
- 类型转换：自动识别日期列（pd.to_datetime）
- 重复行删除
- 返回清洗后的 DataFrame + 操作日志 Dict

### 6. `correlation_matrix(df: pd.DataFrame, method: str = "pearson", plot: bool = True, save_path: str = None) -> Tuple[pd.DataFrame, str]`
相关系数矩阵：
- method: pearson / spearman / kendall
- 只对数值列计算
- 生成热力图（matplotlib，中文标签，数值标注）
- 返回相关系数 DataFrame + 图片路径

### 7. `distribution_analysis(df: pd.DataFrame, cols: List[str] = None) -> Dict`
多列分布分析：
- cols 为空时自动选所有数值列（最多 20 列）
- 每列：正态性检验（Shapiro-Wilk，n<5000 / D'Agostino，n>=5000）、偏度、峰度
- 判断分布类型：正态/右偏/左偏/重尾/轻尾
- 返回每列的分布特征

### 8. `segment_overview(df: pd.DataFrame, segment_col: str, value_cols: List[str] = None) -> pd.DataFrame`
按分类列分组统计：
- 自动计算每个分段的 count/mean/median/std/min/max
- value_cols 为空时自动选所有数值列
- 添加占比列
- 返回 MultiIndex DataFrame

## 验收标准
1. `ast.parse` 通过
2. 8 个方法全部能 import 并用随机数据跑通
3. 返回结构符合上述规格
4. matplotlib 图表能正常保存到文件
5. 不引入 pandas/numpy/scipy/matplotlib 以外的依赖
