# 电商运营专家

基于 WorkBuddy AI 的电商每日经营数据诊断与策略优化 Skill。

## 两大能力

1. **货架电商诊断** — 访客、点击率、转化率、客单价的异动归因，覆盖拼多多、Temu、淘宝天猫、京东
2. **内容电商诊断** — 短视频（完播/互动/流量池）与直播间（GPM/停留/分钟级掉量）的深度复盘

## 目录结构

```
电商运营专家/
├── .workbuddy-ai/skills/ecommerce-ops-expert/   # Skill 主包
│   ├── SKILL.md                     # 主入口：GMV 拆解、异动阈值、归因闭环、输出格式
│   ├── references/
│   │   ├── metrics-dictionary.md    # 指标定义、公式、健康基线、归因速查表
│   │   ├── shelf-playbook.md        # 货架电商分平台诊断手册
│   │   ├── content-playbook.md      # 短视频 + 直播间诊断手册
│   │   └── data-template.md         # 数据输入模板（3 套）
│   └── product/
│       └── product-profile.md       # 产品卖点库（需自行填写）
└── archive/                         # 历史版本存档
```

## 使用前必做

编辑 `.workbuddy-ai/skills/ecommerce-ops-expert/product/product-profile.md`，
填写你的产品卖点、工艺特性、目标人群、SKU 矩阵。
诊断准确度高度依赖这份资料。

## 设计要点

- **GMV 拆解先行**：`GMV = 曝光 × CTR × CVR × 客单价`，任何异动先定位漏斗环节
- **三重对比基准**：7 日均值（主）+ 上周同日（抹平周末效应）+ 昨日（仅参考）
- **外因必须排查**：付费投放、竞品、大盘、断货、差评 —— 不排除就下结论等于编故事
- **禁止有害建议**：频繁换主图、频繁改价、激进改排品等操作会伤害权重

---
Maintained with WorkBuddy AI.
