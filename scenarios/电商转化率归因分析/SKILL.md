# 电商转化率归因分析 · Skill

## 触发条件

用户说"帮我分析转化率为什么下降"、"为什么这个月GMV跌了"、"各渠道贡献率"时激活。

## 调用方式

```python
from data_scientist_core import DataScientistCore

ds = DataScientistCore()

result = ds.analyze(
    df=df,
    goal="分析各渠道对整体转化率下降的贡献",
    analysis_type='attribution',
    params={
        'value_col': 'gmv',
        'group_col': 'channel',
        'period_col': 'period'
    }
)

print(result['data'])       # 归因明细表
print(result['insight'])   # 洞察文本
print(result['chart'])     # 图表路径
```

## 数据示例

```csv
period,channel,visitors,orders,gmv
2026-02,小程序,500000,41000,2050000
2026-02,APP,300000,19500,1462500
2026-03,小程序,450000,36900,1845000
2026-03,APP,280000,17920,1344000
```

## 典型洞察模板

```
整体GMV下降{降幅}%，主要驱动因素是{渠道}（贡献率{率}%）。

{渠道}转化率从{A}%降至{B}%，{量/率}效应是主因。

建议：{具体行动建议}
```

## 注意事项

- 数据需包含至少2个时间周期
- 数据需包含至少2个渠道/分组
- GMV下降时贡献率为负值，表示"拖累"
