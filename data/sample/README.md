# 示例数据

由 `scripts/make_sample_data.py` 生成，用于验证数据管线与演示诊断效果。

| 文件 | 场景 | 刻意埋的异动 |
|---|---|---|
| `拼多多_商品数据_近10天.xlsx` | 货架 | 最近 2 天 CVR 连续下滑，曝光与访客正常 → 承接端问题 |
| `抖店_直播间数据_近6场.csv` | 直播 | 最近 2 场停留时长与 GPM 双降 |

## 跑一遍看效果

```bash
python scripts/ingest.py --dir data/sample
python scripts/ingest.py --date 2026-09-07 --digest-only
```

输出摘要在 `data/daily/2026-09-07_digest.md`。

> 真实数据放 `data/raw/`，不要放这里，避免污染历史库。
