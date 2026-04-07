# data-scientist-core v1.3 使用指南

**字节3-1/阿里P8数据科学家核心分析能力 · 26个L3方法 · 4层架构**

---

## 1. 快速上手

### 安装
```bash
pip install pandas numpy scipy scikit-learn statsmodels matplotlib
```

### 第一个例子：渠道GMV归因
```python
from data_scientist_core import DataScientistCore
import pandas as pd

ds = DataScientistCore(output_dir='./output')
df = pd.DataFrame({
    'channel': ['APP','APP','小程序','小程序','H5','H5'],
    'month': ['2026-01','2026-02','2026-01','2026-02','2026-01','2026-02'],
    'GMV': [100000,85000,80000,75000,30000,25000]
})

result = ds.attribution_analysis(df, 'GMV', 'channel', 'month')
print(result['data'])
```

---

## 2. L3 方法全景图

### Precheck — 数据前置检查（4个方法）
| 方法 | 作用 | 何时用 |
|------|------|--------|
| check_missing | 标记缺失率>30%的列 | 分析前必做 |
| check_variance | 检测零方差/常量列 | 回归/聚类前 |
| check_sample_size | 验证n≥30 | 统计检验前 |
| check_distribution | 偏度/峰度检验 | t检验前 |

### Attribution — 归因分析（4个方法）
| 方法 | 作用 | 适用结构 |
|------|------|--------|
| delta_attribution | Delta贡献度法 | 加法：量变化+价变化之和 |
| lmdi_decompose | LMDI因子分解 | 乘法：Y=X1×X2 |
| chain_attribution | 链式序贯归因 | 漏斗路径 |
| stratified_attribution | 分层归因 | 高/低价值层内归因 |

### FunnelAnalysis — 漏斗分析（2个方法）
```python
result = ds.funnel_analysis(df, ['uv','click','order','pay'])
# 返回整体转化率 + 瓶颈定位
```

### Comparison — 对比分析（3个方法）
```python
result = ds.comparison_analysis(df[df['platform']=='iOS'], df[df['platform']=='Android'])
# t检验 + Cohen's d效应量
```

### CausalInference — 因果推断（3个方法）
```python
# DID：评估活动真实效果
result = ds.did_analysis(df, 'gmv', 'group', 'period',
                          treatment_value='A', control_value='B')
# 重要：先检查 parallel_trend['pass']==True
```

### UserResearch — 用户研究（3个方法）
```python
# 自动分群
result = ds.clustering_analysis(df, ['recency','frequency','monetary'], n_clusters=4)
# RFM分层
rfm = ds.user_research.rfm_analysis(df, 'user_id', 'recency', 'frequency', 'monetary')
```

### Prediction — 预测建模（3个方法）
```python
# 线性回归 + VIF共线性检验
result = ds.prediction.linear_regression_with_vif(df, 'gmv', ['price','promotion','season'])
# 如果 vif['multicollinearity_flags'] 非空 → 先剔除这些变量
```

### ABTest — A/B测试（3个方法）
```python
# 连续指标（GMV、时长）
ds.ab_test(df, 'gmv', 'version', method='ttest')
# 比例指标（转化率）
ds.ab_test(df, 'converted', 'version', method='chisquare')
# 功效分析（实验设计阶段）
ds.ab_test(df, 'gmv', 'version', method='power')
```

### TimeSeries — 时序分析（2个方法）
```python
# STL分解
result = ds.timeseries.stl_decomposition(df, 'date', 'gmv', period=12)
# 异常检测
labeled_df, report = ds.timeseries.anomaly_detection(df, 'gmv', method='iqr')
```

### Business — 经营决策（3个方法）
```python
# 波士顿矩阵
ds.boston_analysis(df, 'sku', 'growth_rate', 'market_share', 'gmv')
# 杜邦ROE
ds.dupont_analysis(df, 'profit', 'revenue', 'assets', 'equity')
# 盈亏平衡
ds.break_even_analysis(df, 'fixed_cost', 'unit_variable_cost', 'price')
```

---

## 3. 避坑必读

### 分析前最小检查
```python
check = ds.run_precheck(df)
if not check['pass']:
    print("数据异常:", check)
    # 根据异常信息处理后再分析
```

### 结论必有三个维度
1. **统计显著吗？** → p值、置信区间
2. **有业务意义吗？** → 效应量、lift%
3. **结论可靠吗？** → 样本量、假设是否满足

### 常见陷阱
- ❌ p<0.05 ≠ 有价值（还须看Cohen's d）
- ❌ 转化率用t检验 → 改用卡方检验
- ❌ DID前不检查平行趋势 → 结论无效
- ❌ 聚类前不标准化 → GDP主导距离计算
- ❌ VIF>10不处理 → 回归系数不稳定

---

## 4. 依赖
```
pandas>=1.5.0
numpy>=1.23.0
scipy>=1.9.0
scikit-learn>=1.2.0
statsmodels>=0.13.0
matplotlib>=3.5.0
reportlab>=4.0.0
```

---

## 5. 版本历史
- **v1.3**（2026-04-04）新增FunnelAnalysis·ABTest·TimeSeries·Business，修复0字节上传问题
- **v1.2**（2026-04-03）众测版发布
