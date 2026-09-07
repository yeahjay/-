# -*- coding: utf-8 -*-
"""指标字段映射表 —— 各平台后台导出的列名千奇百怪，靠这张表做模糊匹配。
新增平台或新列名时，直接往 METRIC_ALIASES 里加别名即可，不用改主程序。
"""

# 指标定义：key -> (中文名, 类型, 单位说明)
# 类型: count 计数 / rate 百分比 / money 金额 / duration 秒 / text 文本
METRIC_META = {
    "date":             ("日期", "text", ""),
    "entity":           ("商品/内容", "text", ""),

    # 货架电商
    "impressions":      ("曝光量", "count", ""),
    "visitors":         ("访客数", "count", ""),
    "clicks":           ("点击量", "count", ""),
    "ctr":              ("点击率", "rate", "%"),
    "orders":           ("订单数", "count", ""),
    "cvr":              ("转化率", "rate", "%"),
    "gmv":              ("成交金额", "money", "元"),
    "uv_value":         ("UV价值", "money", "元"),
    "avg_price":        ("客单价", "money", "元"),
    "add_cart":         ("加购数", "count", ""),
    "favorites":        ("收藏数", "count", ""),
    "ad_cost":          ("广告花费", "money", "元"),
    "ad_gmv":           ("广告成交额", "money", "元"),
    "roi":              ("ROI", "ratio", ""),
    "refund":           ("退款金额", "money", "元"),

    # 短视频
    "plays":            ("播放量", "count", ""),
    "completion_5s":    ("5秒完播率", "rate", "%"),
    "completion":       ("整体完播率", "rate", "%"),
    "bounce_2s":        ("2秒跳出率", "rate", "%"),
    "avg_watch":        ("平均播放时长", "duration", "秒"),
    "likes":            ("点赞", "count", ""),
    "comments":         ("评论", "count", ""),
    "shares":           ("转发", "count", ""),
    "collects":         ("收藏", "count", ""),
    "new_fans":         ("新增粉丝", "count", ""),

    # 直播
    "viewers":          ("场观", "count", ""),
    "peak_online":      ("峰值在线", "count", ""),
    "avg_online":       ("平均在线", "count", ""),
    "avg_stay":         ("平均停留", "duration", "秒"),
    "gpm":              ("GPM", "money", "元"),
    "product_click_rate": ("商品点击率", "rate", "%"),
}

# 列名别名表 —— 匹配前会做归一化（去空格、转小写、去括号单位）
METRIC_ALIASES = {
    "date": ["日期", "统计日期", "数据日期", "时间", "统计时间", "date", "day", "自然日"],
    "entity": ["商品名称", "商品标题", "商品", "宝贝", "产品名称", "品名", "标题",
               "视频标题", "视频名称", "视频", "作品", "直播间", "场次", "直播标题"],

    "impressions": ["曝光量", "展现量", "展示量", "曝光", "展现", "展示次数",
                    "曝光次数", "展现次数", "impressions", "impr", "show"],
    "visitors": ["访客数", "访客量", "访客", "uv", "进店人数", "访问人数", "浏览人数",
                 "独立访客", "访问次数", "visitors", "uv数"],
    "clicks": ["点击量", "点击数", "点击次数", "点击", "clicks", "click"],
    "ctr": ["点击率", "ctr", "点击转化率", "曝光点击率"],
    "orders": ["订单数", "支付订单数", "成交订单数", "支付件数", "订单量", "成交笔数",
               "支付订单", "orders", "成交订单"],
    "cvr": ["转化率", "支付转化率", "成交转化率", "cvr", "下单转化率", "购买转化率"],
    "gmv": ["成交金额", "销售额", "gmv", "支付金额", "成交额", "交易额", "支付gmv",
            "成交金额元", "销售金额"],
    "uv_value": ["uv价值", "访客价值", "uvvalue", "人均成交"],
    "avg_price": ["客单价", "人均消费", "件单价", "单价", "平均成交价", "客单"],
    "add_cart": ["加购数", "加购人数", "加购", "加入购物车", "购物车"],
    "favorites": ["收藏数", "收藏人数", "收藏", "商品收藏"],
    "ad_cost": ["广告花费", "花费", "消耗", "推广花费", "广告消耗", "直通车花费",
                "推广消耗", "cost", "spend"],
    "ad_gmv": ["广告成交额", "推广成交额", "广告销售额", "推广成交"],
    "roi": ["roi", "投产比", "回报率", "投入产出比", "广告roi"],
    "refund": ["退款金额", "退款", "退款额", "成功退款金额"],

    "plays": ["播放量", "播放次数", "播放数", "视频播放量", "plays", "vv"],
    "completion_5s": ["5秒完播率", "五秒完播率", "5s完播率", "5秒完播", "前5秒完播率"],
    "completion": ["完播率", "整体完播率", "完整播放率", "完播", "视频完播率"],
    "bounce_2s": ["2秒跳出率", "两秒跳出率", "2s跳出率", "2秒划走率", "前2秒跳出率"],
    "avg_watch": ["平均播放时长", "平均观看时长", "人均播放时长", "播放时长", "观看时长"],
    "likes": ["点赞", "点赞数", "点赞量", "likes"],
    "comments": ["评论", "评论数", "评论量", "comments"],
    "shares": ["转发", "转发数", "分享", "分享数", "shares"],
    "collects": ["收藏", "收藏数", "收藏量", "视频收藏"],
    "new_fans": ["新增粉丝", "涨粉", "涨粉数", "新增关注", "关注数"],

    "viewers": ["场观", "观看人数", "直播间观看人数", "进入人数", "累计观看人数", "viewers"],
    "peak_online": ["峰值在线", "最高在线", "最高在线人数", "在线峰值"],
    "avg_online": ["平均在线", "平均在线人数", "均在线人数"],
    "avg_stay": ["平均停留", "平均停留时长", "人均停留时长", "停留时长", "观看时长直播"],
    "gpm": ["gpm", "千次观看成交", "千次观看成交额"],
    "product_click_rate": ["商品点击率", "商品曝光点击率", "讲解点击率", "点击率商品"],
}

# 可由原始计数推导的比率指标：rate_key -> (分子, 分母)
RATE_FROM_COUNTS = {
    "ctr": ("clicks", "impressions"),
    "cvr": ("orders", "visitors"),
    "avg_price": ("gmv", "orders"),
    "uv_value": ("gmv", "visitors"),
    "roi": ("ad_gmv", "ad_cost"),
    "gpm": ("gmv", "viewers"),  # 需 ×1000
}

# 异动判定阈值：(需关注, 显著异动, 立即干预) —— 相对 7 日均值的变动幅度
THRESHOLDS = {
    "impressions": (0.15, 0.30, 0.50),
    "visitors":    (0.15, 0.30, 0.50),
    "clicks":      (0.15, 0.30, 0.50),
    "ctr":         (0.10, 0.20, 0.35),
    "cvr":         (0.10, 0.20, 0.35),
    "avg_price":   (0.08, 0.15, 0.25),
    "gmv":         (0.15, 0.30, 0.50),
    "gpm":         (0.15, 0.30, 0.50),
    "orders":      (0.15, 0.30, 0.50),
    "viewers":     (0.15, 0.30, 0.50),
    "plays":       (0.20, 0.40, 0.60),
    "completion":  (0.10, 0.20, 0.35),
    "completion_5s": (0.10, 0.20, 0.35),
    "avg_stay":    (0.15, 0.30, 0.50),
    "ad_cost":     (0.20, 0.40, 0.60),
}
DEFAULT_THRESHOLD = (0.15, 0.30, 0.50)

# 平台识别：文件名/列名关键词
PLATFORM_HINTS = {
    "拼多多": ["拼多多", "pdd", "pinduoduo", "多多"],
    "抖店": ["抖店", "抖音", "douyin", "dy", "jinritemai", "巨量"],
    "淘宝天猫": ["淘宝", "天猫", "taobao", "tmall"],
    "京东": ["京东", "jd"],
    "小红书": ["小红书", "xhs"],
    "Temu": ["temu"],
}

# 场景识别：命中哪些指标即判定为该场景
SCENE_HINTS = {
    "直播": ["viewers", "gpm", "avg_stay", "peak_online", "avg_online", "product_click_rate"],
    "短视频": ["plays", "completion", "completion_5s", "bounce_2s", "avg_watch"],
    "货架": ["impressions", "visitors", "ctr", "cvr", "orders", "gmv"],
}

# 诊断核心指标（每个场景最该看的），用于摘要排序
CORE_METRICS = {
    "货架": ["impressions", "visitors", "ctr", "cvr", "orders", "avg_price", "gmv",
             "uv_value", "ad_cost", "roi"],
    "直播": ["viewers", "avg_stay", "gpm", "gmv", "product_click_rate", "avg_online",
             "peak_online", "new_fans"],
    "短视频": ["plays", "bounce_2s", "completion_5s", "completion", "avg_watch",
               "likes", "comments", "shares", "new_fans"],
}

# 外部归因必需的补充字段（缺失时要在摘要里提醒）
EXTERNAL_FIELDS = ["ad_cost", "roi", "refund", "add_cart"]
