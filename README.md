# 电商运营专家

把电商后台导出的表格整理成**可对账的经营日报**，再用 WorkBuddy Skill 找出可能的异动原因和下一步验证动作。适合手上已有报表、想弄清「曝光少了、点击差了，还是成交掉了」的商家。项目不登录店铺，不改商品、不调投放。

## 先用示例跑一遍

在独立副本的仓库根目录执行。示例会写入历史库，**不要在已有真实经营数据的副本里试跑**。

```bash
python -m pip install openpyxl
python scripts/make_sample_data.py
python scripts/ingest.py --dir data/sample
python scripts/ingest.py --date 2026-09-07 --digest-only
```

最后一条命令生成 `data/daily/2026-09-07_digest.md`。样例是合成的拼多多商品日报和抖店直播数据，不代表真实店铺表现。

## 用自己的后台导出

1. 把已授权的 CSV 或 Excel（`.xlsx` / `.xlsm`）放进 `data/raw/`。Excel 只读第一个工作表；请确认表头、币种、单位和日期。一个文件尽量只放同一平台、同一场景和同一统计口径的数据。
2. 运行 `python scripts/ingest.py`，或限定单个文件：`python scripts/ingest.py --file data/raw/shop.csv`。多日表不要在入库时传 `--date`，否则现有代码会将日期统一成指定值。若只想查看已入库的某天，组合 `--date YYYY-MM-DD --digest-only`。
3. 核对导入摘要是否识别到对的平台、场景和日期，再把日报和必要的商品背景交给 [WorkBuddy Skill](.workbuddy-ai/skills/ecommerce-ops-expert/SKILL.md)。不用 WorkBuddy 也可以单独运行导入脚本。

## 如何读日报

- 导入脚本写 `data/store/metrics.jsonl` 并生成 Markdown 摘要。数据足够时对比近 7 日、上周同日和昨日；只有同口径数据才能直接比较。
- 比率指标优先由可用的计数重算。缺分母、百分比单位不明、同名商品或分渠道混表时，先对原始报表，别用日报反推缺失字段。
- 把投放变更、价格、库存、差评和活动当作待验证原因。关联或示例阈值不是因果证据，也不是所有类目通用的标准。
- 当前数据入口是后台导出，不承诺 API 实时覆盖。真实报表、明细、生成日报和凭据留在本地，勿提交到 GitHub。

## 项目入口

| 要找什么 | 文件 |
| --- | --- |
| 导入逻辑与字段别名 | [ingest.py](scripts/ingest.py) · [metric_schema.py](scripts/metric_schema.py) |
| 指标定义、报表列怎么填 | [指标字典](.workbuddy-ai/skills/ecommerce-ops-expert/references/metrics-dictionary.md) · [数据模板](.workbuddy-ai/skills/ecommerce-ops-expert/references/data-template.md) |
| 按场景复盘 | [货架电商](.workbuddy-ai/skills/ecommerce-ops-expert/references/shelf-playbook.md) · [短视频与直播](.workbuddy-ai/skills/ecommerce-ops-expert/references/content-playbook.md) |
| 真实商品的卖点与 SKU | [商品资料模板](.workbuddy-ai/skills/ecommerce-ops-expert/product/product-profile.md) |
