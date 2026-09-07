# -*- coding: utf-8 -*-
"""生成示例数据，用于验证管线和演示诊断效果。

刻意埋了两个异动：
- 拼多多：最近两天 CVR 连续下滑（曝光与访客正常 → 典型承接端问题）
- 抖店：最近一场直播停留时长与 GPM 双降

用法：python scripts/make_sample_data.py
"""

import csv
import random
from datetime import date, timedelta
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "data" / "sample"
SAMPLE.mkdir(parents=True, exist_ok=True)

END = date(2026, 9, 7)
DAYS = 10
random.seed(42)

# ---------------- 拼多多：商品日报（xlsx，明细行 + 多天） ----------------

SKUS = [
    {"name": "实木砧板 整木非拼接款", "impr": 48000, "uv": 1450, "orders": 58, "gmv": 8700, "ad": 420},
    {"name": "实木砧板 拼接实惠款", "impr": 32000, "uv": 900, "orders": 27, "gmv": 2970, "ad": 260},
    {"name": "木制餐具三件套", "impr": 21000, "uv": 620, "orders": 21, "gmv": 3150, "ad": 180},
]

wb = openpyxl.Workbook()
ws = wb.active
ws.title = "商品数据"
ws.append(["日期", "商品名称", "曝光量", "访客数", "点击率(%)", "订单数",
           "转化率(%)", "成交金额(元)", "客单价(元)", "加购人数", "商品收藏数", "广告花费(元)"])

for i in range(DAYS):
    d = END - timedelta(days=DAYS - 1 - i)
    weekend = 1.15 if d.weekday() >= 5 else 1.0
    # 第 9、10 天转化率连续下滑
    cvr_factor = {8: 0.82, 9: 0.68}.get(i, 1.0)
    for s in SKUS:
        # 曝光与访客用独立噪声，让 CTR 有真实波动
        impr = int(s["impr"] * weekend * random.uniform(0.94, 1.06))
        uv = int(s["uv"] * weekend * random.uniform(0.94, 1.06))
        # 客单价先定，再由订单反推 GMV，保证内部逻辑自洽
        price = s["gmv"] / s["orders"] * random.uniform(0.96, 1.04)
        orders = max(1, int(s["orders"] * weekend * cvr_factor * random.uniform(0.93, 1.07)))
        gmv = round(orders * price, 2)
        ws.append([
            d.strftime("%Y-%m-%d"), s["name"],
            impr, uv, round(uv / impr * 100, 2),
            orders, round(orders / uv * 100, 2),
            gmv, round(gmv / orders, 2),
            int(orders * 3.1), int(uv * 0.06),
            round(s["ad"] * weekend * random.uniform(0.9, 1.1), 2),
        ])

pdd_path = SAMPLE / "拼多多_商品数据_近10天.xlsx"
wb.save(pdd_path)
print(f"已生成：{pdd_path}")

# ---------------- 抖店：直播复盘（csv，GBK 编码，验证编码兼容） ----------------

FIELDS = ["日期", "直播间", "场观", "峰值在线人数", "平均在线人数", "平均停留时长",
          "成交金额(元)", "GPM(元)", "商品点击率(%)", "新增粉丝"]

sessions = [
    (END - timedelta(days=9), "源头工厂专场", 11800, 372, 205, 76, 35200, 2983, 22.4, 430),
    (END - timedelta(days=7), "源头工厂专场", 12400, 390, 218, 79, 38600, 3113, 23.1, 462),
    (END - timedelta(days=5), "整木工艺专场", 13100, 405, 226, 82, 42100, 3214, 23.8, 495),
    (END - timedelta(days=3), "整木工艺专场", 12600, 388, 214, 74, 37500, 2976, 22.0, 441),
    (END - timedelta(days=1), "源头工厂专场", 12900, 361, 176, 58, 27100, 2101, 18.6, 352),
    (END, "整木工艺专场", 13200, 344, 158, 52, 24300, 1841, 17.2, 318),
]

dy_path = SAMPLE / "抖店_直播间数据_近6场.csv"
with open(dy_path, "w", encoding="gb18030", newline="") as f:
    w = csv.writer(f)
    w.writerow(FIELDS)
    for d, room, viewers, peak, avg, stay, gmv, gpm, pcr, fans in sessions:
        w.writerow([d.strftime("%Y-%m-%d"), room, viewers, peak, avg,
                    f"{stay}秒", gmv, gpm, pcr, fans])
print(f"已生成：{dy_path}（GBK 编码，用于验证编码兼容）")

# ---------------- 说明 ----------------

readme = SAMPLE / "README.md"
readme.write_text("""# 示例数据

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
""", encoding="utf-8")
print(f"已生成：{readme}")
