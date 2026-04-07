# 场景模板

本目录用于存放业务场景模板。

## 如何创建新场景

1. 复制 `_template/` 目录
2. 重命名为你的场景名（如 `用户复购预测/`）
3. 填写以下文件：
   - `SKILL.md` - 场景定义
   - `data_schema.md` - 数据字段说明
   - `business_knowledge.md` - 业务知识
   - `sample_output/` - 示例输出（可选）

## 场景结构

```
your_scenario/
├── SKILL.md                 # 场景定义
├── data_schema.md           # 数据字段说明
├── data_schema.json         # 数据字段JSON（可选）
├── business_knowledge.md    # 业务知识
└── sample_output/           # 示例输出（可选）
```

## 注意事项

⚠️ **安全警告**：
- 不要在场景中包含真实公司名称
- 不要使用敏感业务数据
- 不要泄露商业机密
