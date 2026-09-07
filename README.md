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
├── scripts/
│   ├── ingest.py                    # 导出数据 → 标准化入库 → 生成每日摘要
│   ├── metric_schema.py             # 列名别名表（接新平台时只改这里）
│   └── make_sample_data.py          # 生成示例数据
├── data/
│   ├── raw/                         # 放后台导出的表格（已 gitignore）
│   ├── sample/                      # 示例数据（可安全共享）
│   ├── store/metrics.jsonl          # 历史时序库（已 gitignore）
│   └── daily/                       # 每日诊断摘要（已 gitignore）
└── archive/                         # 历史版本存档
```

## 数据接入（L0：后台导出）

```bash
# 1. 把拼多多/抖店后台导出的 xlsx 或 csv 丢进 data/raw/
# 2. 解析入库并生成当日摘要
python scripts/ingest.py

# 指定日期 / 只重新生成摘要 / 跑示例数据
python scripts/ingest.py --date 2026-09-07
python scripts/ingest.py --digest-only
python scripts/ingest.py --dir data/sample
```

管线会做三件事：
1. **模糊匹配列名** —— 各平台导出格式不同也能认（别名表在 `scripts/metric_schema.py`，接新平台只改这里）
2. **自动算三重基准** —— 7 日均值 / 上周同日 / 昨日。这是手动填数做不到的，也是避免"周一误判大涨"的关键
3. **比率由原始计数重算** —— 不对百分比直接求平均，避免聚合失真；均值型指标（停留、完播）按权重列加权

输出 `data/daily/YYYY-MM-DD_digest.md`，直接交给 skill 诊断。

> 关于官方 API：拼多多与抖店开放平台都要求企业/个体工商户资质，且**曝光量、CTR、CVR 漏斗、直播分钟级曲线等诊断核心数据基本不对外开放**。
> 因此 API 只能作为补充（订单明细、推广消耗、长周期历史），不能替代后台导出。详见下方「能力边界」。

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
