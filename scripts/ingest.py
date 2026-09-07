# -*- coding: utf-8 -*-
"""电商后台导出数据 → 标准化入库 → 生成每日诊断数据摘要。

用法：
    python ingest.py                      # 扫描 data/raw/ 下所有表格
    python ingest.py --date 2026-09-07    # 指定数据日期（导出文件无日期列时用）
    python ingest.py --file data/raw/x.csv
    python ingest.py --digest-only        # 只重新生成摘要，不重复入库

设计要点：
1. 列名模糊匹配，各平台导出格式不同也能认（别名表见 metric_schema.py）
2. 入库后自动算 7 日均值 / 上周同日 / 昨日 三重基准 —— 这是手动填数做不到的
3. 比率指标优先由原始计数重算，避免直接对百分比求平均导致失真
"""

import argparse
import csv
import io
import json
import re
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

import openpyxl

sys.path.insert(0, str(Path(__file__).resolve().parent))
from metric_schema import (CORE_METRICS, DEFAULT_THRESHOLD, EXTERNAL_FIELDS,
                           METRIC_ALIASES, METRIC_META, PLATFORM_HINTS,
                           RATE_FROM_COUNTS, SCENE_HINTS, THRESHOLDS)

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
STORE_FILE = ROOT / "data" / "store" / "metrics.jsonl"
DAILY_DIR = ROOT / "data" / "daily"

NULL_TOKENS = {"", "-", "--", "—", "暂无", "无", "null", "none", "n/a", "na", "/"}


# ---------------------------------------------------------------- 读取

def read_table(path: Path):
    """读取 xlsx / csv，返回二维列表。自动处理中文 GBK 编码。"""
    if path.suffix.lower() in (".xlsx", ".xlsm"):
        wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
        ws = wb[wb.sheetnames[0]]
        rows = [list(r) for r in ws.iter_rows(values_only=True)]
        wb.close()
        return rows

    text = None
    for enc in ("utf-8-sig", "gb18030", "utf-8", "big5"):
        try:
            text = path.read_text(encoding=enc)
            break
        except (UnicodeDecodeError, LookupError):
            continue
    if text is None:
        raise ValueError(f"无法解码文件：{path}")

    head = text[:2000]
    delim = "\t" if head.count("\t") > head.count(",") else ","
    return [r for r in csv.reader(io.StringIO(text), delimiter=delim)]


# ---------------------------------------------------------------- 列名匹配

def norm_col(s) -> str:
    """列名归一化：去空格、括号单位、转小写。"""
    s = str(s or "").strip()
    s = re.sub(r"[\s\u3000]+", "", s)
    s = re.sub(r"[（(][^）)]*[）)]", "", s)   # 去掉 (元) (%) 之类
    s = s.replace("%", "").replace("％", "")
    return s.lower()


_ALIAS_LOOKUP = {}
for _key, _aliases in METRIC_ALIASES.items():
    for _a in _aliases:
        _ALIAS_LOOKUP[norm_col(_a)] = _key


def map_columns(headers):
    """返回 {列下标: 指标key}，无法识别的列忽略。"""
    mapping = {}
    for idx, h in enumerate(headers):
        n = norm_col(h)
        if not n:
            continue
        if n in _ALIAS_LOOKUP:
            mapping[idx] = _ALIAS_LOOKUP[n]
            continue
        # 子串匹配：取最长命中，避免"点击率"被"点击量"抢走
        best, best_len = None, 0
        for alias, key in _ALIAS_LOOKUP.items():
            if len(alias) < 2:
                continue
            if alias in n and len(alias) > best_len:
                best, best_len = key, len(alias)
        if best:
            mapping[idx] = best
    return mapping


def detect_header_row(rows, max_scan=10):
    """在前若干行里挑可识别列最多的那行作为表头。"""
    best_idx, best_score = 0, -1
    for i, row in enumerate(rows[:max_scan]):
        if not row:
            continue
        score = len(map_columns(row))
        if score > best_score:
            best_idx, best_score = i, score
    return best_idx if best_score > 0 else None


# ---------------------------------------------------------------- 数值解析

def parse_number(raw):
    """解析数字，支持 1,234 / ¥1,234 / 1.2万 / 12.5% / 3.2亿。返回 float 或 None。"""
    if raw is None:
        return None
    s = str(raw).strip()
    if s.lower() in NULL_TOKENS:
        return None
    is_pct = "%" in s or "％" in s
    s = re.sub(r"[,\s\u3000¥￥$元人次个件单]", "", s)
    mult = 1.0
    if s.endswith("亿"):
        mult, s = 1e8, s[:-1]
    elif s.endswith("万"):
        mult, s = 1e4, s[:-1]
    elif s.endswith("w") or s.endswith("W"):
        mult, s = 1e4, s[:-1]
    m = re.search(r"-?\d+(?:\.\d+)?", s)
    if not m:
        return None
    return float(m.group()) * mult, is_pct


def parse_duration(raw):
    """解析时长为秒：1分30秒 / 90秒 / 1:30 / 90 均可。"""
    if raw is None:
        return None
    s = str(raw).strip()
    if s.lower() in NULL_TOKENS:
        return None
    m = re.match(r"^(\d+)\s*[:：]\s*(\d+)$", s)
    if m:
        return int(m.group(1)) * 60 + int(m.group(2))
    total = 0.0
    mm = re.search(r"(\d+(?:\.\d+)?)\s*分", s)
    ss = re.search(r"(\d+(?:\.\d+)?)\s*秒", s)
    if mm:
        total += float(mm.group(1)) * 60
    if ss:
        total += float(ss.group(1))
    if total:
        return total
    m = re.search(r"-?\d+(?:\.\d+)?", s)
    return float(m.group()) if m else None


def parse_date(raw, default_year=None):
    if raw is None:
        return None
    if isinstance(raw, (datetime, date)):
        return raw.strftime("%Y-%m-%d")
    s = str(raw).strip()
    year = default_year or date.today().year
    for pat, fmt in ((r"^(\d{4})[-/年](\d{1,2})[-/月](\d{1,2})", "ymd"),
                     (r"^(\d{4})(\d{2})(\d{2})$", "ymd"),
                     (r"^(\d{1,2})[-/月](\d{1,2})", "md")):
        m = re.match(pat, s)
        if not m:
            continue
        g = m.groups()
        if fmt == "ymd":
            return f"{int(g[0]):04d}-{int(g[1]):02d}-{int(g[2]):02d}"
        return f"{year}-{int(g[0]):02d}-{int(g[1]):02d}"
    return None


def parse_value(raw, metric):
    """按指标类型解析单元格。返回 (值, 是否带百分号)。"""
    kind = METRIC_META[metric][1]
    if kind == "duration":
        return parse_duration(raw), False
    if kind == "text":
        s = str(raw).strip() if raw is not None else ""
        return (s if s and s.lower() not in NULL_TOKENS else None), False
    res = parse_number(raw)
    if res is None:
        return None, False
    val, is_pct = res
    # 比率类：若值 <=1 且原文没带 %，判定为小数形式(0.032)，转成 3.2
    if kind == "rate" and not is_pct and abs(val) <= 1.0:
        val *= 100
    return val, is_pct


# ---------------------------------------------------------------- 场景/平台识别

def detect_scene(metrics):
    scores = {}
    for scene, keys in SCENE_HINTS.items():
        scores[scene] = sum(1 for k in keys if k in metrics)
    scene = max(scores, key=lambda k: scores[k])
    return scene if scores[scene] > 0 else "货架"


def detect_platform(path: Path, headers):
    blob = (path.name + " " + " ".join(str(h) for h in headers)).lower()
    for name, hints in PLATFORM_HINTS.items():
        if any(h in blob for h in hints):
            return name
    return "未识别"


# ---------------------------------------------------------------- 解析单文件

def parse_file(path: Path, force_date=None):
    rows = read_table(path)
    if not rows:
        return []
    h_idx = detect_header_row(rows)
    if h_idx is None:
        print(f"  [跳过] {path.name}: 未识别到表头")
        return []
    headers = rows[h_idx]
    mapping = map_columns(headers)
    if "entity" not in mapping.values() and not any(
            k in mapping.values() for k in ("visitors", "gmv", "plays", "viewers")):
        print(f"  [跳过] {path.name}: 无可用指标列")
        return []

    platform = detect_platform(path, headers)
    scene = detect_scene(set(mapping.values()))
    fallback_year = date.today().year

    records = []
    for row in rows[h_idx + 1:]:
        if not row or all(c is None or str(c).strip() == "" for c in row):
            continue
        rec = {}
        for idx, metric in mapping.items():
            if idx >= len(row):
                continue
            val, _ = parse_value(row[idx], metric)
            if val is not None:
                rec[metric] = val
        if not rec:
            continue
        d = force_date or parse_date(rec.get("date"), fallback_year)
        if d is None:
            d = force_date or date.today().strftime("%Y-%m-%d")
        rec["date"] = d
        rec["_platform"] = platform
        rec["_scene"] = scene
        rec["_source"] = path.name
        if "date" in METRIC_META and METRIC_META["date"][1] == "text":
            pass
        records.append(rec)
    return records


# ---------------------------------------------------------------- 聚合

# 不能简单求和的指标：加权基准列（按该列加权平均）
WEIGHT_OF = {
    "ctr": "impressions",
    "cvr": "visitors",
    "avg_price": "orders",
    "uv_value": "visitors",
    "completion": "plays",
    "completion_5s": "plays",
    "bounce_2s": "plays",
    "avg_watch": "plays",
    "avg_stay": "viewers",
    "avg_online": "viewers",
    "product_click_rate": "viewers",
    "roi": "ad_cost",
}
# 取最大值而非求和/平均
AGG_MAX = {"peak_online"}


def aggregate(records):
    """把明细行聚合成整体。

    - 计数/金额：直接求和
    - 比率：优先由原始计数重算（不能对百分比直接求平均）
    - 均值型（停留、在线、完播）：按权重列加权平均
    - 峰值：取最大值
    """
    if not records:
        return {}
    sums = defaultdict(float)
    present = set()
    for r in records:
        for k, v in r.items():
            if k.startswith("_") or k in ("date", "entity"):
                continue
            if isinstance(v, (int, float)):
                sums[k] += v
                present.add(k)

    out = {}
    for k, v in sums.items():
        kind = METRIC_META.get(k, ("", "count", ""))[1]
        if k in AGG_MAX:
            vals = [r[k] for r in records if isinstance(r.get(k), (int, float))]
            out[k] = max(vals) if vals else v
        elif kind in ("count", "money"):
            out[k] = v

    def weighted(key, wkey):
        """按 wkey 加权平均；wkey 缺失或权重为 0 时返回 None。"""
        if wkey not in sums or not sums[wkey]:
            return None
        total = sum(r[key] * r[wkey] for r in records
                    if isinstance(r.get(key), (int, float))
                    and isinstance(r.get(wkey), (int, float)))
        return total / sums[wkey]

    # 比率：优先由原始计数重算；缺分量时退回加权平均
    done = set()
    for rate, (num, den) in RATE_FROM_COUNTS.items():
        if num in sums and den in sums and sums[den]:
            val = sums[num] / sums[den]
            if rate == "gpm":
                val *= 1000
            elif METRIC_META.get(rate, ("", "count", ""))[1] == "rate":
                val *= 100  # 与解析侧统一为百分点
            out[rate] = val
            done.add(rate)
        elif rate in present:
            v = weighted(rate, WEIGHT_OF.get(rate))
            if v is not None:
                out[rate] = v
                done.add(rate)

    # 其余比率/时长：加权平均
    for k in present:
        if k in out or k in done:
            continue
        if METRIC_META.get(k, ("", "count", ""))[1] not in ("rate", "duration", "ratio"):
            continue
        v = weighted(k, WEIGHT_OF.get(k))
        if v is not None:
            out[k] = v
    return out


# ---------------------------------------------------------------- 存储

def load_store():
    """返回 {(date, platform, scene, entity, metric): value}"""
    store = {}
    if STORE_FILE.exists():
        for line in STORE_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                o = json.loads(line)
                store[(o["date"], o["platform"], o["scene"], o["entity"], o["metric"])] = o["value"]
            except Exception:
                continue
    return store


def save_store(store):
    STORE_FILE.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        json.dumps({"date": d, "platform": p, "scene": s, "entity": e, "metric": m, "value": v},
                   ensure_ascii=False)
        for (d, p, s, e, m), v in sorted(store.items())
    ]
    STORE_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")


def history(store, platform, scene, entity, metric, before_date, days):
    d = datetime.strptime(before_date, "%Y-%m-%d").date()
    vals = []
    for i in range(1, days + 1):
        k = ((d - timedelta(days=i)).strftime("%Y-%m-%d"), platform, scene, entity, metric)
        if k in store:
            vals.append(store[k])
    return vals


def judge(metric, today, ma7):
    """按阈值判定异动等级。"""
    if today is None or ma7 in (None, 0):
        return "—", None
    delta = (today - ma7) / ma7
    t1, t2, t3 = THRESHOLDS.get(metric, DEFAULT_THRESHOLD)
    ad = abs(delta)
    if ad < t1:
        return "正常", delta
    if ad < t2:
        return "需关注", delta
    if ad < t3:
        return "显著异动", delta
    return "立即干预", delta


def streak(store, platform, scene, entity, metric, today_date, delta):
    """统计连续同向变化的天数（含今日在内，与环比 7 日均方向一致的天数）。"""
    if not delta:
        return 0
    sign = 1 if delta > 0 else -1
    d = datetime.strptime(today_date, "%Y-%m-%d").date()
    series = []  # series[0]=今日, series[1]=昨日 ...
    for i in range(0, 30):
        v = store.get(((d - timedelta(days=i)).strftime("%Y-%m-%d"),
                       platform, scene, entity, metric))
        if v is None:
            break
        series.append(v)
    n = 0
    for i in range(len(series) - 1):
        diff = series[i] - series[i + 1]  # 较晚 - 较早
        if diff == 0 or (1 if diff > 0 else -1) != sign:
            break
        n += 1
    return n


# ---------------------------------------------------------------- 摘要

def fmt(v, metric):
    if v is None:
        return "—"
    kind = METRIC_META.get(metric, ("", "count", ""))[1]
    if kind == "rate":
        return f"{v:.2f}%"
    if kind == "money":
        return f"{v:,.0f}" if abs(v) >= 100 else f"{v:,.2f}"
    if kind == "duration":
        return f"{int(v)}秒" if v < 3600 else f"{v/3600:.1f}小时"
    if kind == "count":
        return f"{v:,.0f}"
    return f"{v:,.2f}"


def pct(d):
    if d is None:
        return "—"
    return f"{'+' if d >= 0 else ''}{d*100:.1f}%"


def make_digest(store, target_date):
    """生成当日数据摘要，可直接贴给 ecommerce-ops-expert 诊断。"""
    # 收集当日所有 (platform, scene, entity)
    keys = [k for k in store if k[0] == target_date]
    combos = sorted({(k[1], k[2], k[3]) for k in keys})

    if not combos:
        return None, 0

    lines = [f"# 数据摘要 · {target_date}", "",
             "> 由 scripts/ingest.py 自动生成，可直接交给 ecommerce-ops-expert 诊断",
             ""]

    hist_days = len({k[0] for k in store})
    warn = []
    if hist_days < 8:
        warn.append(f"历史仅 {hist_days} 天，7 日均值与上周同日参考价值有限，建议先累积 8 天以上数据")

    all_missing = set()

    for platform, scene, entity in combos:
        label = "店铺整体" if entity == "__ALL__" else entity
        title = f"## {platform} · {scene} · {label}"
        lines.append(title)
        lines.append("")
        lines.append("| 指标 | 今日 | 昨日 | 7日均值 | 上周同日 | 环比7日均 | 判定 | 连续 |")
        lines.append("|---|---|---|---|---|---|---|---|")

        metrics = CORE_METRICS.get(scene, [])
        present = {k[4] for k in store
                   if k[0] == target_date and k[1] == platform
                   and k[2] == scene and k[3] == entity}
        ordered = [m for m in metrics if m in present]
        ordered += [m for m in sorted(present) if m not in ordered]

        for m in ordered:
            today = store.get((target_date, platform, scene, entity, m))
            prev = history(store, platform, scene, entity, m, target_date, 1)
            ma7v = history(store, platform, scene, entity, m, target_date, 7)
            prev1 = prev[0] if prev else None
            ma7 = sum(ma7v) / len(ma7v) if ma7v else None
            lw = ma7v[-1] if len(ma7v) >= 7 else None

            status, delta = judge(m, today, ma7)
            st = streak(store, platform, scene, entity, m, target_date, delta) if delta else 0
            st_txt = f"{st}天" if st >= 2 else "—"
            if status == "立即干预" or (status == "显著异动" and st >= 3):
                st_txt = f"**{st}天**" if st >= 2 else "—"

            name = METRIC_META[m][0]
            lines.append(f"| {name} | {fmt(today, m)} | {fmt(prev1, m)} | "
                         f"{fmt(ma7, m)} | {fmt(lw, m)} | {pct(delta)} | {status} | {st_txt} |")

        # 外部归因字段只在货架场景有意义，直播/短视频不适用
        if scene == "货架":
            missing = [METRIC_META[f][0] for f in EXTERNAL_FIELDS if f not in present]
            if missing:
                all_missing.add(f"{platform} · {label}：" + "、".join(missing))
        lines.append("")

    # 分商品/分内容异动排行（仅货架场景有明细时）
    detail = defaultdict(list)
    for (d, p, s, e, m), v in store.items():
        if d == target_date and e != "__ALL__" and m in ("gmv", "plays", "viewers"):
            detail[(p, s)].append((e, m, v))
    for (p, s), items in sorted(detail.items()):
        if not items:
            continue
        items.sort(key=lambda x: -x[2])
        lines.append(f"## {p} · {s} · 明细排行（按 {METRIC_META[items[0][1]][0]} 降序）")
        lines.append("")
        lines.append("| 名称 | 指标 | 数值 | 环比7日均 |")
        lines.append("|---|---|---|---|")
        for e, m, v in items[:15]:
            ma7v = history(store, p, s, e, m, target_date, 7)
            ma7 = sum(ma7v) / len(ma7v) if ma7v else None
            _, delta = judge(m, v, ma7)
            lines.append(f"| {e[:28]} | {METRIC_META[m][0]} | {fmt(v, m)} | {pct(delta)} |")
        lines.append("")

    if all_missing:
        lines.append("## 外部归因缺失项（影响归因准确度）")
        lines.append("")
        lines.append("以下数据本次导出中没有，诊断时**须向用户确认，不得假设**：")
        lines.append("")
        for f in sorted(all_missing):
            lines.append(f"- {f}")
        lines.append("")

    if warn:
        lines.append("## 数据可靠性提示")
        lines.append("")
        for w in warn:
            lines.append(f"- {w}")
        lines.append("")

    lines.append("---")
    lines.append("")
    lines.append(f"_生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')} · "
                 f"数据源：data/raw/ · 历史库：data/store/metrics.jsonl_")

    return "\n".join(lines), len(combos)


# ---------------------------------------------------------------- 主流程

def main():
    ap = argparse.ArgumentParser(description="电商后台导出数据入库与摘要生成")
    ap.add_argument("--file", help="只处理指定文件")
    ap.add_argument("--dir", help="扫描目录，默认 data/raw（示例数据用 data/sample）")
    ap.add_argument("--date", help="强制指定数据日期 YYYY-MM-DD")
    ap.add_argument("--digest-only", action="store_true", help="只重新生成摘要")
    args = ap.parse_args()

    store = load_store()

    if not args.digest_only:
        scan_dir = Path(args.dir) if args.dir else RAW_DIR
        targets = ([Path(args.file)] if args.file
                   else sorted(p for p in scan_dir.rglob("*")
                               if p.suffix.lower() in (".xlsx", ".xlsm", ".csv")))
        if not targets:
            print(f"{scan_dir} 下没有表格文件。把后台导出的 xlsx/csv 放进去再跑。")
            return

        added = 0
        for path in targets:
            try:
                recs = parse_file(path, args.date)
            except Exception as e:
                print(f"  [失败] {path.name}: {e}")
                continue
            if not recs:
                print(f"  [空] {path.name}")
                continue

            # 明细入库
            for r in recs:
                plat, scene = r["_platform"], r["_scene"]
                ent = str(r.get("entity") or "__ALL__")
                for k, v in r.items():
                    if k.startswith("_") or k in ("date", "entity"):
                        continue
                    store[(r["date"], plat, scene, ent, k)] = v
                    added += 1

            # 整体聚合入库：必须按日期分组，否则多天数据会被压成一天
            plat, scene = recs[0]["_platform"], recs[0]["_scene"]
            by_date = defaultdict(list)
            for r in recs:
                by_date[r["date"]].append(r)
            for d, group in by_date.items():
                if len(group) < 2:
                    continue
                for k, v in aggregate(group).items():
                    store[(d, plat, scene, "__ALL__", k)] = v
                    added += 1

            dates = sorted({r["date"] for r in recs})
            print(f"  [OK] {path.name}: {len(recs)} 行 · {recs[0]['_platform']}/"
                  f"{recs[0]['_scene']} · 日期 {dates[0]}" + (f"~{dates[-1]}" if len(dates) > 1 else ""))

        save_store(store)
        print(f"\n入库完成，共 {added} 条记录。历史库：{STORE_FILE}")

    target_date = args.date or date.today().strftime("%Y-%m-%d")
    digest, n = make_digest(store, target_date)
    if digest is None:
        print(f"\n{target_date} 无数据。若数据日期不同，用 --date 指定。")
        return

    DAILY_DIR.mkdir(parents=True, exist_ok=True)
    out = DAILY_DIR / f"{target_date}_digest.md"
    out.write_text(digest, encoding="utf-8")
    print(f"摘要已生成（{n} 个分析单元）：{out}")


if __name__ == "__main__":
    main()
