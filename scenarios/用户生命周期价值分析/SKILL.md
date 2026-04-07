# 用户生命周期价值分析 · Skill

## 触发条件

用户说"帮我分析用户分群"、"RFM分析"、"用户价值分层"、"识别高价值用户"、"流失预警"时激活。

## 调用方式

```python
from data_scientist_core import DataScientistCore

ds = DataScientistCore()

result = ds.clustering_analysis(
    df=df,
    user_id_col='user_id',
    feature_cols=['recency', 'frequency', 'monetary'],
    n_clusters=4  # 可选，不指定则自动选K
)

print(result['data'])       # 分群明细表（含用户所属簇）
print(result['insight'])  # 各簇画像 + 运营建议
print(result['chart'])     # 雷达图路径
```

## 数据示例

```csv
user_id,recency,frequency,monetary
U001,15,8,580
U002,22,5,320
U003,8,12,890
U004,45,2,120
U005,12,7,450
```

## 分群结果示例

```csv
簇编号,用户数,占比,R均值,F均值,M均值,用户画像,运营策略
0,120,38%,22天,3.4次,136元,潜力用户,激活消费频次
1,98,31%,20天,7.4次,320元,活跃普通,提升客单价
2,65,20%,18天,9.2次,409元,高价值核心,VIP维护
3,35,11%,100天,1.8次,89元,流失风险,立即召回
```

## 洞察文本示例

```
识别出4类用户：
- 高价值核心用户（20%）：R=18天，F=9.2次，M=409元
  → 建议：VIP专属服务，不要过度打扰，让其持续复购
- 流失风险用户（11%）：R=100天
  → 建议：立即触发流失预警，大额定向召回券
```

## 注意事项

- recency越小越好（表示最近买过）
- frequency越大越好（表示越活跃）
- monetary越大越好（表示越有价值）
- 数据量建议≥100用户，少于30用户分群无意义
