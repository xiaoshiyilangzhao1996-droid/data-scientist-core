# data-scientist · 超级入口
> **对标字节跳动3-1级 / 阿里P8数据科学家 · 四层架构体系 · 从数据到洞察的完整流水线**

**定位：** 对标字节跳动3-1级 / 阿里P8数据科学家的AI数据分析超级入口。
**输入：** 数据文件（CSV/Excel） + 业务场景描述
**输出：** storytelling 报告（可直接发给老板）+ L1 Skill 自动沉淀

---

## §01 · 先搞清楚一件事

data-scientist 不是"4 个工具"，是一个**完整的人**。

想象你团队里有一个数据科学家：
- 懂业务，听到"理赔净赔分析"就知道看破损率/丢失率
- 会方法，知道什么时候用 Delta 归因、什么时候用 DID、什么时候用随机森林
- 能叙事，出的报告老板看得懂、能行动

**data-scientist 就是这个人。**

---

## §02 · 架构全景

```
                    data-scientist 超级入口
                           │
              ┌──────────────┴──────────────┐
              ▼                              ▼
         【输入】                        【输出】
    数据文件 + 业务场景描述        storytelling 报告
                                      + L1 Skill 自动沉淀
              │                              │
              ▼                              │
        L1 业务Skill层 ─────────────────────┤
        （yiyi_claim + 新场景自动扩展）
              │
              ▼ L2 分析导航 analytics-compass
                 27 个分析模式 / 8 个模式群
                 只回答"用什么方法"，不执行计算
              │
              ▼ L3 度量引擎 metric-engine
                 39 个原子方法 / 6 个模块
                 执行数学运算和统计分析
              │
              ▼ L4 数据叙事 storytelling
                 Byte 风格图表 + 里层洞察 + HTML 报告
```

---

## §03 · 快速上手（3 分钟跑起来）

### 第一步：描述你的数据和分析目标

```python
from data_scientist import DataScientist
import pandas as pd

# 读入数据
df = pd.read_csv("你的数据.csv")

# 启动分析
ds = DataScientist(
    scenario="yiyi_claim",      # 场景名（固定场景）
    analysis_goal="破损率归因分析，定位责任场地",  # 你想分析什么
    kpi_df=df                    # 数据
)
ds.run()                        # 坐等报告
```

**你不需要知道用什么方法。告诉它你要什么，他来决定用什么方法。**

### 第二步：看报告

报告保存在：
```
/workspace/reports/data-scientist/report_{场景}_{时间戳}.html
```

直接用浏览器打开，带 Byte 风格图表和里层洞察。

---

## §04 · 场景矩阵（现在能做什么）

| 场景 | 分析目标 | 对应方法 |
|------|---------|---------|
| **yiyi_claim** | 破损率/丢失率归因 | Delta 维度拆解 + LMDI |
| **yiyi_claim** | 华东 vs 华南对比 | Welch t 检验 |
| **yiyi_claim** | 哪个场地最严重 | 帕累托排序 |
| **yiyi_claim** | 破损率趋势 | STL 趋势分解 |
| **yiyi_claim** | 有哪些异常日期 | 异常检测 |
| **yiyi_claim** | 新场地效果评估 | DID 双重差分 |
| **yiyi_claim** | 流失预警 | 逻辑回归 + 随机森林 |
| *新场景* | 任何你能描述的业务问题 | 语义路由自动匹配 |

---

## §05 · 里层洞察是什么（为什么这很重要）

普通工具告诉你：**"华南-广州仓破损率 +4.73‰，贡献率 30%"**

data-scientist 告诉你：**"华南-广州仓贡献了 30% 的破损率恶化。但真正的问题是：该仓同期单量持平、破损率却大幅恶化——这不是规模问题，是作业质量下滑。需要优先核查该仓的打包规范执行情况，而非全量撒网。"**

**这就是里层洞察。数字是表象，机制才是答案。**

---

## §06 · 四层详解

### L1 · 业务Skill层
每个业务场景一个 L1 Skill，包含：
- **口径定义**（净赔 = 理赔 - 回损 - 保险 - 逆向变现）
- **数据层级**（整体 → 一级条线 → 省区 → 场地）
- **分析路由**（分析目标 → L2 模式 → L3 方法）

已就绪：yiyi_claim（物流理赔净赔）

### L2 · 分析导航 analytics-compass
27 个分析模式，8 个模式群：

| 模式群 | 解决什么问题 | 代表方法 |
|--------|-------------|---------|
| A. 归因分析 | "是谁的责任？" | Delta 归因、LMDI、组间组内 |
| B. 对比分析 | "两组有差异吗？" | Welch t 检验、帕累托 |
| C. 漏斗分析 | "哪里在流失？" | 链路漏斗、留存漏斗 |
| D. 用户研究 | "用户分哪几类？" | K-Means 聚类、流失建模 |
| E. 因果推断 | "净效果是多少？" | DID、PSM、Uplift |
| F. 时序分析 | "趋势是什么？" | STL 分解、异常检测 |
| G. 经营决策 | "资源怎么配置？" | 杜邦分析、波士顿矩阵 |
| H. 预测建模 | "未来会怎样？" | 随机森林、线性回归、ROC |

### L3 · 度量引擎 metric-engine
39 个原子方法，5 大模块：

```
├─ attribution.py     归因分析（4方法）
├─ statistical.py    统计推断（11方法，含 A/B 测试）
├─ ml.py             机器学习（8方法）
├─ causal.py         因果推断（5方法）
├─ time_series.py     时序分析（6方法）
└─ business.py       经营决策（5方法）
```

### L4 · 数据叙事 storytelling
- **图表**：Byte 风格配色（#165DFF 主色系）
- **叙事**：里层洞察引擎（数字 → 机制 → 行动）
- **报告**：HTML 格式，可直接分享

---

## §07 · 使用示例

### 示例 1：破损率归因分析

```python
ds = DataScientist(
    scenario="yiyi_claim",
    analysis_goal="破损率归因分析，定位责任场地",
    kpi_df=df_kpi
)
ds.run()

# 报告路径
print(ds.report["report_path"])
# 输出洞察
for ins in ds.report.get("insights", []):
    print(ins)
```

**报告包含：**
- 破损率归因柱状图（8 场地排序）
- 归因明细表（含 base/curr/delta/贡献率）
- 里层洞察（场地质量 vs 规模判断）
- 行动建议（优先级排序）

### 示例 2：新场景自动生成

```bash
python3 scenario_generator.py \
  --desc "用户流失预警分析，识别有流失风险的活跃用户"
```

自动生成：
- `SKILL.md`（场景定义）
- `business_knowledge.md`（业务知识库）
- `data_schema.md`（数据字典）
- `data_schema.json`（结构化 schema）

---

## §08 · 扩展场景（怎样让 data-scientist 越来越强）

**正向飞轮：**

```
分析新场景
    ↓
自动沉淀 L1 Skill
    ↓
data-scientist 更懂业务
    ↓
下次分析质量更高
    ↓
沉淀更多 L1 Skill
```

**扩展方式：**
1. `scenario_generator.py` 输入业务描述，自动生成新 L1 Skill
2. 场景越多，data-scientist 越懂你的业务

---

## §09 · 质量标准（data-scientist 的自我要求）

1. **输入感知**：自动识别数据结构和业务关键词
2. **路由准确**：L2 路由必须匹配分析意图，禁止无目的全量计算
3. **输出可读**：报告包含里层洞察，不只是数字
4. **沉淀可复用**：生成的 L1 Skill 可直接被下次调用

---

## §10 · 与其他工具的关系

| 工具 | 定位 | data-scientist 是它的什么 |
|------|------|------------------------|
| SQL | 数据提取 | data-scientist 的数据源 |
| Excel | 简单分析 | data-scientist 替代低端场景 |
| Python 脚本 | 定制分析 | data-scientist 接管编排 |
| BI 工具 | 可视化 | data-scientist 接管叙事层 |
| 业务经验 | 知识输入 | data-scientist 的学习素材 |

**data-scientist 不是来抢你活儿的，是来让你做更有价值的判断的。**

---

## 常见问题

**Q：需要懂统计吗？**
A：不需要。你只需要描述业务问题，data-scientist 会选方法。

**Q：数据要清洗吗？**
A：越干净越好，但 data-scientist 会做基本的前置检查（缺失率、零值、共线性）。

**Q：结果可信吗？**
A：所有统计结论都有置信区间和显著性标注，里层洞察会说明结论的局限性。

**Q：能出 PPT 吗？**
A：目前输出 HTML 报告。PPT 格式是下一步规划。

---

*data-scientist 由隐曜 & 王正元构建 · 四层架构体系 · 2026-04-03*
