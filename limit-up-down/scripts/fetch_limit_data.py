#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A股涨停 / 跌停 / 炸板数据采集与连板情绪指标计算。

只使用 Python 标准库，数据来自公开行情接口，不需要登录或 API Key。

数据源：
  东方财富 push2ex   涨停池 / 炸板池 / 跌停池 / 昨日涨停池
  同花顺涨停揭秘      涨停原因 / 板型 / 封板成功率（可选，失败不影响主流程）
  腾讯行情            三大指数 / 最近交易日

示例：
  python3 fetch_limit_data.py
  python3 fetch_limit_data.py --date 20261202
  python3 fetch_limit_data.py --format json --out data.json
  python3 fetch_limit_data.py --no-reason

注意：
  * 接口字段与口径可能变化；脚本只做数据采集和基础指标计算，不构成投资建议。
  * 交易日 15:00 前运行时为盘中数据，封板率、炸板率、晋级率会继续变化。
  * 非交易日或接口异常时返回空池并给出 warning，由调用方决定是否降级。
"""

import argparse
import json
import math
import re
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

CN_TZ = timezone(timedelta(hours=8))
UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0 Safari/537.36"
)
EM_UT = "7eea3edcaed734bea9cbfc24409ed989"
EM_REFERER = "https://quote.eastmoney.com/"
# 2026-07-06 起，沪深主板 ST/*ST 涨跌幅由 5% 调整为 10%。
ST_MAIN_10_FROM = "2026-07-06"
_ANALYSIS_DATE = None


def set_analysis_date(date_text):
    """记录复盘日期，供 classify_board 判断历史 ST 涨跌幅规则。"""
    global _ANALYSIS_DATE
    _ANALYSIS_DATE = date_text

POOL_ENDPOINTS = {
    "zt": ("getTopicZTPool", "fbt:asc"),
    "zb": ("getTopicZBPool", "fbt:asc"),
    "dt": ("getTopicDTPool", "fund:asc"),
    "yzt": ("getYesterdayZTPool", "zs:desc"),
}


class DataError(RuntimeError):
    """数据接口不可用或返回格式异常。"""


def _get(url, params=None, headers=None, timeout=15, retries=2):
    if params:
        url = url + ("&" if "?" in url else "?") + urlencode(params)
    request_headers = {"User-Agent": UA}
    if headers:
        request_headers.update(headers)
    last_error = None
    for attempt in range(retries + 1):
        try:
            request = Request(url, headers=request_headers)
            with urlopen(request, timeout=timeout) as response:
                return response.read()
        except (HTTPError, URLError, TimeoutError, OSError) as exc:
            last_error = exc
            if attempt < retries:
                time.sleep(1.0 + attempt)
    raise DataError("请求失败：{}（{}）".format(url.split("?")[0], last_error))


def _get_json(url, params=None, headers=None, timeout=15, retries=2):
    raw = _get(url, params=params, headers=headers, timeout=timeout, retries=retries)
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise DataError("返回内容不是合法 JSON：{}（{}）".format(url.split("?")[0], exc))


def _norm_name(value):
    return re.sub(r"\s+", "", str(value or ""))


def _num(value, default=0.0):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    if math.isnan(number) or math.isinf(number):
        return default
    return number


def _round(value, digits=2):
    return round(_num(value), digits)


def _hhmmss(value):
    if value in (None, "", 0):
        return ""
    try:
        text = str(int(value)).zfill(6)
    except (TypeError, ValueError):
        return ""
    return "{}:{}:{}".format(text[:2], text[2:4], text[4:6])


def _zt_stat(value):
    if not isinstance(value, dict):
        return ""
    days = value.get("days")
    count = value.get("ct")
    if days is None or count is None:
        return ""
    return "{}天{}板".format(days, count)


def classify_board(code, name):
    """返回 (板块, 涨跌幅限制百分比)。仅用于展示和跨板比较。

    主板 ST/*ST：2026-07-06 起为 10%，此前为 5%；创业板/科创板 ST 为 20%，
    北交所 ST 为 30%。日期由 set_analysis_date() 记录。
    """
    code = str(code or "").zfill(6)
    upper_name = str(name or "").upper()
    if code.startswith(("300", "301")):
        return "创业板", 20
    if code.startswith(("688", "689")):
        return "科创板", 20
    if code.startswith("920") or code.startswith(("4", "8")):
        return "北交所", 30
    if "ST" in upper_name:
        if _ANALYSIS_DATE and _ANALYSIS_DATE < ST_MAIN_10_FROM:
            return "主板", 5
        return "主板", 10
    return "主板", 10


def normalize_zt(item):
    code = str(item.get("c", "")).zfill(6)
    name = _norm_name(item.get("n"))
    board, limit_pct = classify_board(code, name)
    amount = _round(item.get("amount"))
    seal_amount = _round(item.get("fund"))
    return {
        "code": code,
        "name": name,
        "price": _round(_num(item.get("p")) / 1000.0),
        "pct": _round(item.get("zdp")),
        "amount": amount,
        "float_cap": _round(item.get("ltsz")),
        "total_cap": _round(item.get("tshare")),
        "turnover": _round(item.get("hs")),
        "boards": int(_num(item.get("lbc"))),
        "first_seal": _hhmmss(item.get("fbt")),
        "last_seal": _hhmmss(item.get("lbt")),
        "seal_amount": seal_amount,
        "seal_ratio": _round(seal_amount / amount * 100.0, 2) if amount else None,
        "break_times": int(_num(item.get("zbc"))),
        "industry": str(item.get("hybk") or ""),
        "board": board,
        "limit_pct": limit_pct,
        "is_st": "ST" in name.upper(),
        "zt_stat": _zt_stat(item.get("zttj")),
        "reason": "待补充",
        "board_type": "",
        "seal_success_rate": None,
        "ths_high_days": "",
        "is_again": None,
    }


def normalize_zb(item):
    code = str(item.get("c", "")).zfill(6)
    name = _norm_name(item.get("n"))
    board, limit_pct = classify_board(code, name)
    return {
        "code": code,
        "name": name,
        "price": _round(_num(item.get("p")) / 1000.0),
        "limit_price": _round(_num(item.get("ztp")) / 1000.0),
        "pct": _round(item.get("zdp")),
        "amount": _round(item.get("amount")),
        "turnover": _round(item.get("hs")),
        "first_seal": _hhmmss(item.get("fbt")),
        "break_times": int(_num(item.get("zbc"))),
        "amplitude": _round(item.get("zf")),
        "speed": _round(item.get("zs")),
        "industry": str(item.get("hybk") or ""),
        "board": board,
        "limit_pct": limit_pct,
        "zt_stat": _zt_stat(item.get("zttj")),
    }


def normalize_dt(item):
    code = str(item.get("c", "")).zfill(6)
    name = _norm_name(item.get("n"))
    board, limit_pct = classify_board(code, name)
    amount = _round(item.get("amount"))
    seal_amount = _round(item.get("fund"))
    return {
        "code": code,
        "name": name,
        "price": _round(_num(item.get("p")) / 1000.0),
        "pct": _round(item.get("zdp")),
        "amount": amount,
        "turnover": _round(item.get("hs")),
        "seal_amount": seal_amount,
        "seal_ratio": _round(seal_amount / amount * 100.0, 2) if amount else None,
        "board_amount": _round(item.get("fba")),
        "last_seal": _hhmmss(item.get("lbt")),
        "dt_days": int(_num(item.get("days"))),
        "open_times": int(_num(item.get("oc"))),
        "industry": str(item.get("hybk") or ""),
        "board": board,
        "limit_pct": limit_pct,
        "is_st": "ST" in name.upper(),
    }


def normalize_yzt(item):
    code = str(item.get("c", "")).zfill(6)
    name = _norm_name(item.get("n"))
    board, limit_pct = classify_board(code, name)
    return {
        "code": code,
        "name": name,
        "price": _round(_num(item.get("p")) / 1000.0),
        "pct": _round(item.get("zdp")),
        "amount": _round(item.get("amount")),
        "turnover": _round(item.get("hs")),
        "amplitude": _round(item.get("zf")),
        "speed": _round(item.get("zs")),
        "y_first_seal": _hhmmss(item.get("yfbt")),
        "y_boards": max(1, int(_num(item.get("ylbc")))),
        "industry": str(item.get("hybk") or ""),
        "board": board,
        "limit_pct": limit_pct,
        "zt_stat": _zt_stat(item.get("zttj")),
    }


def fetch_pool(kind, date, timeout):
    endpoint, sort = POOL_ENDPOINTS[kind]
    params = {
        "ut": EM_UT,
        "dpt": "wz.ztzt",
        "Pageindex": 0,
        "pagesize": 10000,
        "sort": sort,
        "date": date,
    }
    doc = _get_json(
        "https://push2ex.eastmoney.com/" + endpoint,
        params=params,
        headers={"Referer": EM_REFERER},
        timeout=timeout,
    )
    data = doc.get("data")
    if not data:
        return {"tc": 0, "pool": [], "available": False}
    return {
        "tc": int(_num(data.get("tc"))),
        "pool": data.get("pool") or [],
        "available": True,
    }


def fetch_ths_reasons(date, timeout):
    """同花顺涨停揭秘：涨停原因、板型、封板成功率。失败时返回空字典。

    同花顺该接口单页上限 200 条，这里按 page 翻页取全。返回结构以代码为键。
    """
    result = {}
    page = 1
    total = None
    while page <= 10:
        params = {
            "page": page,
            "limit": 200,
            "field": (
                "199112,10,9001,330323,330324,330325,9002,330329,133971,"
                "133970,1968584,3475914,9003,9004"
            ),
            "filter": "HS,GEM2STAR",
            "order_field": "330324",
            "order_type": "0",
            "date": date,
        }
        doc = _get_json(
            "https://data.10jqka.com.cn/dataapi/limit_up/limit_up_pool",
            params=params,
            headers={"Referer": "https://data.10jqka.com.cn/"},
            timeout=timeout,
            retries=1,
        )
        if doc.get("status_code") not in (0, None):
            raise DataError(
                "同花顺返回 status_code={}：{}".format(
                    doc.get("status_code"), doc.get("status_msg") or "unknown"
                )
            )
        data = doc.get("data") or {}
        info = data.get("info") or []
        if total is None:
            total = int(_num((data.get("page") or {}).get("total")))
        for item in info:
            code = str(item.get("code", "")).zfill(6)
            first_time = ""
            timestamp = item.get("first_limit_up_time")
            if timestamp:
                try:
                    first_time = datetime.fromtimestamp(
                        int(timestamp), CN_TZ
                    ).strftime("%H:%M:%S")
                except (TypeError, ValueError, OSError):
                    first_time = ""
            result[code] = {
                "reason": str(item.get("reason_type") or ""),
                "board_type": str(item.get("limit_up_type") or ""),
                "seal_rate": item.get("limit_up_suc_rate"),
                "open_times": item.get("open_num"),
                "is_again": item.get("is_again_limit"),
                "high_days": str(item.get("high_days") or ""),
                "first_time": first_time,
                "is_new": item.get("is_new"),
            }
        if not info or total is None or len(result) >= total:
            break
        page += 1
        time.sleep(0.2)
    return result


def fetch_indices(timeout):
    raw = _get(
        "https://qt.gtimg.cn/q=sh000001,sz399001,sz399006",
        headers={"Referer": "https://gu.qq.com/"},
        timeout=timeout,
        retries=1,
    )
    text = raw.decode("gbk", errors="replace")
    indices = []
    for match in re.finditer(r'v_\w+="([^"]*)"', text):
        parts = match.group(1).split("~")
        if len(parts) < 38:
            continue
        amount = 0.0
        try:
            amount = float(parts[35].split("/")[-1])
        except (TypeError, ValueError, IndexError):
            try:
                amount = float(parts[37]) * 10000
            except (TypeError, ValueError):
                amount = 0.0
        timestamp = parts[30]
        formatted_time = ""
        if len(timestamp) >= 14:
            formatted_time = "{}-{}-{} {}:{}:{}".format(
                timestamp[0:4],
                timestamp[4:6],
                timestamp[6:8],
                timestamp[8:10],
                timestamp[10:12],
                timestamp[12:14],
            )
        indices.append(
            {
                "code": parts[2],
                "name": _norm_name(parts[1]),
                "price": _round(parts[3]),
                "pct": _round(parts[32]),
                "high": _round(parts[33]),
                "low": _round(parts[34]),
                "amount": _round(amount),
                "time": formatted_time,
            }
        )
    return indices


def fetch_trading_dates(timeout):
    doc = _get_json(
        "https://web.ifzq.gtimg.cn/appstock/app/fqkline/get",
        params={"param": "sh000001,day,,,180,qfq"},
        timeout=timeout,
        retries=1,
    )
    node = ((doc.get("data") or {}).get("sh000001") or {})
    rows = node.get("day") or node.get("qfqday") or []
    dates = []
    for row in rows:
        if isinstance(row, list) and row and re.match(r"^\d{4}-\d{2}-\d{2}$", str(row[0])):
            dates.append(str(row[0]))
    return sorted(set(dates))


def resolve_date(date_arg, trading_dates, timeout):
    warnings = []
    if date_arg:
        date_arg = date_arg.replace("-", "").strip()
        if not re.match(r"^\d{8}$", date_arg):
            raise DataError("--date 必须是 YYYYMMDD 或 YYYY-MM-DD 格式，例如 20261202")
        try:
            requested = datetime.strptime(date_arg, "%Y%m%d").date()
        except ValueError:
            raise DataError("--date 不是合法日期：{}".format(date_arg))
        date_text = requested.isoformat()
        if trading_dates and date_text not in trading_dates:
            warnings.append("{} 不在腾讯行情返回的交易日列表中，可能为非交易日；请核对。".format(date_text))
    else:
        if trading_dates:
            date_text = trading_dates[-1]
        else:
            now_cn = datetime.now(CN_TZ)
            date_text = now_cn.date().isoformat()
            if now_cn.weekday() >= 5:
                date_text = (now_cn.date() - timedelta(days=now_cn.weekday() - 4)).isoformat()
            warnings.append("未能获取交易日列表，按北京时间推断日期为 {}。".format(date_text))
            trading_dates = [date_text]
    previous = None
    for candidate in trading_dates:
        if candidate < date_text:
            previous = candidate
        else:
            break
    return date_text, previous, warnings


def _time_bucket(value):
    if not value:
        return "未知"
    try:
        stamp = int(value.replace(":", ""))
    except ValueError:
        return "未知"
    if stamp <= 93000:
        return "09:25-09:30"
    if stamp <= 100000:
        return "09:30-10:00"
    if stamp <= 113000:
        return "10:00-11:30"
    if stamp <= 140000:
        return "13:00-14:00"
    return "14:00-15:00"


def _score_zt_count(value):
    if value >= 120:
        return 100
    if value >= 90:
        return 90
    if value >= 70:
        return 80
    if value >= 50:
        return 65
    if value >= 30:
        return 45
    if value >= 15:
        return 25
    return 10


def _score_dt_count(value):
    if value <= 1:
        return 100
    if value <= 4:
        return 90
    if value <= 9:
        return 75
    if value <= 19:
        return 55
    if value <= 39:
        return 35
    if value <= 79:
        return 15
    return 0


def _score_seal_rate(value):
    if value >= 85:
        return 100
    if value >= 80:
        return 95
    if value >= 75:
        return 85
    if value >= 70:
        return 70
    if value >= 60:
        return 50
    if value >= 50:
        return 30
    return 10


def _score_break_rate(value):
    if value <= 10:
        return 100
    if value <= 15:
        return 90
    if value <= 20:
        return 75
    if value <= 25:
        return 60
    if value <= 35:
        return 35
    if value <= 50:
        return 15
    return 0


def _score_max_height(value):
    if value >= 7:
        return 100
    if value == 6:
        return 90
    if value == 5:
        return 80
    if value == 4:
        return 65
    if value == 3:
        return 50
    if value == 2:
        return 30
    if value == 1:
        return 15
    return 0


def _score_promotion(value):
    if value >= 60:
        return 100
    if value >= 50:
        return 90
    if value >= 40:
        return 75
    if value >= 30:
        return 60
    if value >= 20:
        return 40
    if value >= 10:
        return 20
    return 5


def _score_yzt_avg(value):
    if value >= 6:
        return 100
    if value >= 4:
        return 85
    if value >= 2:
        return 70
    if value >= 0:
        return 50
    if value >= -2:
        return 30
    if value >= -4:
        return 15
    return 0


def _score_yzt_red(value):
    if value >= 70:
        return 100
    if value >= 60:
        return 85
    if value >= 50:
        return 70
    if value >= 40:
        return 55
    if value >= 30:
        return 25
    if value >= 20:
        return 10
    return 0


def compute_sentiment(metrics):
    """按固定权重计算 0-100 的情绪温度，仅作启发式参考。"""
    if metrics["zt_count"] == 0 and metrics["zb_count"] == 0 and metrics["dt_count"] == 0:
        return {
            "temperature": None,
            "level": "数据不足",
            "components": [],
            "weight_used": 0,
        }
    candidates = [
        ("zt_count", "涨停家数", 0.15, metrics["zt_count"], _score_zt_count(metrics["zt_count"]), "{} 家".format(metrics["zt_count"])),
        ("dt_count", "跌停家数", 0.15, metrics["dt_count"], _score_dt_count(metrics["dt_count"]), "{} 家".format(metrics["dt_count"])),
        ("seal_rate", "封板率", 0.15, metrics["seal_rate"], _score_seal_rate(metrics["seal_rate"]), "{:.1f}%".format(metrics["seal_rate"])),
        ("break_rate", "炸板率", 0.10, metrics["break_rate"], _score_break_rate(metrics["break_rate"]), "{:.1f}%".format(metrics["break_rate"])),
        ("max_height", "最高连板", 0.10, metrics["max_height"], _score_max_height(metrics["max_height"]), "{} 板".format(metrics["max_height"])),
    ]
    promotion = metrics.get("promotion") or {}
    first_board = promotion.get("first_board") or {}
    if first_board.get("rate") is not None:
        candidates.append(
            ("first_board", "1进2晋级率", 0.15, first_board["rate"], _score_promotion(first_board["rate"]), "{:.1f}%".format(first_board["rate"]))
        )
    elif promotion.get("rate") is not None:
        candidates.append(
            ("promotion", "昨日涨停晋级率", 0.15, promotion["rate"], _score_promotion(promotion["rate"]), "{:.1f}%".format(promotion["rate"]))
        )
    yesterday = metrics.get("yesterday_zt") or {}
    if yesterday.get("avg_pct") is not None:
        candidates.append(
            ("yzt_avg", "昨涨停平均涨幅", 0.10, yesterday["avg_pct"], _score_yzt_avg(yesterday["avg_pct"]), "{:+.2f}%".format(yesterday["avg_pct"]))
        )
    if yesterday.get("red_rate") is not None:
        candidates.append(
            ("yzt_red", "昨涨停红盘率", 0.10, yesterday["red_rate"], _score_yzt_red(yesterday["red_rate"]), "{:.1f}%".format(yesterday["red_rate"]))
        )

    weight_used = sum(item[2] for item in candidates)
    if weight_used <= 0:
        return {"temperature": None, "level": "数据不足", "components": [], "weight_used": 0}
    total = 0.0
    components = []
    for key, label, weight, value, score, detail in candidates:
        normalized_weight = weight / weight_used
        weighted = score * normalized_weight
        total += weighted
        components.append(
            {
                "key": key,
                "label": label,
                "value": _round(value),
                "score": score,
                "weight": round(normalized_weight, 4),
                "weighted": _round(weighted),
                "detail": detail,
            }
        )
    total = _round(total, 1)
    if total < 20:
        level = "冰点"
    elif total < 40:
        level = "偏冷"
    elif total < 60:
        level = "中性"
    elif total < 80:
        level = "偏热"
    else:
        level = "过热"
    return {
        "temperature": total,
        "level": level,
        "components": components,
        "weight_used": round(weight_used, 2),
    }


def build_report(date_text, previous_date, zt, dt, zb, yzt, warnings, api_counts, full=False):
    zt_count = len(zt)
    zb_count = len(zb)
    dt_count = len(dt)
    reach = zt_count + zb_count
    seal_rate = (zt_count / reach * 100.0) if reach else 0.0
    break_rate = (zb_count / reach * 100.0) if reach else 0.0
    ladder = Counter(item["boards"] for item in zt)
    max_height = max(ladder) if ladder else 0

    by_height = []
    for height in sorted(ladder, reverse=True):
        stocks = [item for item in zt if item["boards"] == height]
        stocks.sort(key=lambda item: (-(item["seal_amount"] or 0), item["first_seal"]))
        by_height.append(
            {
                "height": height,
                "count": ladder[height],
                "stocks": [item["name"] for item in stocks] if full else [item["name"] for item in stocks[:50]],
                "stock_details": stocks if full else stocks[:10],
            }
        )

    dt_ladder = Counter(item["dt_days"] for item in dt)
    max_dt_days = max(dt_ladder) if dt_ladder else 0

    zt_codes = {item["code"] for item in zt}
    dt_codes = {item["code"] for item in dt}
    zt_by_code = {item["code"]: item for item in zt}
    for item in yzt:
        item["today_boards"] = (
            zt_by_code[item["code"]]["boards"] if item["code"] in zt_by_code else 0
        )

    promotion = None
    yesterday = None
    if yzt:
        grouped = defaultdict(lambda: {"yesterday_count": 0, "promoted": 0, "stocks": []})
        promoted = []
        for item in yzt:
            height = item["y_boards"]
            bucket = grouped[height]
            bucket["yesterday_count"] += 1
            if item["code"] in zt_codes:
                bucket["promoted"] += 1
                today_height = next(
                    (stock["boards"] for stock in zt if stock["code"] == item["code"]), height + 1
                )
                bucket["stocks"].append(item["name"])
                promoted.append(
                    {
                        "code": item["code"],
                        "name": item["name"],
                        "from_height": height,
                        "today_height": today_height,
                    }
                )
        rows = []
        for height in sorted(grouped):
            bucket = grouped[height]
            count = bucket["yesterday_count"]
            rate = (bucket["promoted"] / count * 100.0) if count else 0.0
            rows.append(
                {
                    "from_height": height,
                    "to_height": height + 1,
                    "yesterday_count": count,
                    "promoted": bucket["promoted"],
                    "rate": _round(rate, 1),
                    "stocks": bucket["stocks"],
                }
            )
        total = len(yzt)
        promoted_total = sum(1 for item in yzt if item["code"] in zt_codes)
        overall_rate = (promoted_total / total * 100.0) if total else 0.0
        dt_hits = sum(1 for item in yzt if item["code"] in dt_codes)
        first_board = next((row for row in rows if row["from_height"] == 1), None)
        streak_rows = [row for row in rows if row["from_height"] >= 2]
        streak_count = sum(row["yesterday_count"] for row in streak_rows)
        streak_promoted = sum(row["promoted"] for row in streak_rows)
        streak_rate = (streak_promoted / streak_count * 100.0) if streak_count else 0.0
        promotion = {
            "yesterday_count": total,
            "promoted_count": promoted_total,
            "rate": _round(overall_rate, 1),
            "dt_count": dt_hits,
            "dt_rate": _round(dt_hits / total * 100.0, 1) if total else 0.0,
            "first_board": first_board,
            "streak": {
                "yesterday_count": streak_count,
                "promoted": streak_promoted,
                "rate": _round(streak_rate, 1),
            },
            "by_height": rows,
            "promoted_stocks": promoted,
        }

        pcts = [item["pct"] for item in yzt]
        sorted_pcts = sorted(pcts)
        count = len(pcts)
        median = 0.0
        if count:
            middle = count // 2
            median = (
                sorted_pcts[middle]
                if count % 2
                else (sorted_pcts[middle - 1] + sorted_pcts[middle]) / 2.0
            )
        yesterday = {
            "count": count,
            "avg_pct": _round(sum(pcts) / count, 2) if count else 0.0,
            "median_pct": _round(median, 2),
            "red_rate": _round(sum(1 for value in pcts if value > 0) / count * 100.0, 1) if count else 0.0,
            "limit_rate": promotion["rate"] if promotion else None,
            "dt_rate": promotion["dt_rate"] if promotion else None,
            "top": sorted(yzt, key=lambda item: item["pct"], reverse=True)[:5],
            "bottom": sorted(yzt, key=lambda item: item["pct"])[:5],
        }

    board_order = ["主板", "创业板", "科创板", "北交所"]
    by_board = {}
    for board in board_order:
        zt_board = [item for item in zt if item["board"] == board]
        zb_board = [item for item in zb if item["board"] == board]
        dt_board = [item for item in dt if item["board"] == board]
        reach_board = len(zt_board) + len(zb_board)
        board_ladder = Counter(item["boards"] for item in zt_board)
        board_promotion = None
        if yzt:
            yzt_board = [item for item in yzt if item["board"] == board]
            if yzt_board:
                promoted_board = [item for item in yzt_board if item["code"] in zt_codes]
                first_board_items = [item for item in yzt_board if item["y_boards"] == 1]
                streak_items = [item for item in yzt_board if item["y_boards"] >= 2]
                first_promoted = [item for item in first_board_items if item["code"] in zt_codes]
                streak_promoted = [item for item in streak_items if item["code"] in zt_codes]
                board_promotion = {
                    "yesterday_count": len(yzt_board),
                    "promoted_count": len(promoted_board),
                    "rate": _round(len(promoted_board) / len(yzt_board) * 100.0, 1),
                    "first_board": {
                        "yesterday_count": len(first_board_items),
                        "promoted": len(first_promoted),
                        "rate": _round(len(first_promoted) / len(first_board_items) * 100.0, 1)
                        if first_board_items
                        else 0.0,
                    },
                    "streak": {
                        "yesterday_count": len(streak_items),
                        "promoted": len(streak_promoted),
                        "rate": _round(len(streak_promoted) / len(streak_items) * 100.0, 1)
                        if streak_items
                        else 0.0,
                    },
                }
        by_board[board] = {
            "zt_count": len(zt_board),
            "zb_count": len(zb_board),
            "dt_count": len(dt_board),
            "reach_count": reach_board,
            "seal_rate": _round(len(zt_board) / reach_board * 100.0, 1) if reach_board else 0.0,
            "break_rate": _round(len(zb_board) / reach_board * 100.0, 1) if reach_board else 0.0,
            "max_height": max(board_ladder) if board_ladder else 0,
            "ladder": {str(key): value for key, value in sorted(board_ladder.items(), reverse=True)},
            "promotion": board_promotion,
        }

    industries = defaultdict(lambda: {"zt_count": 0, "dt_count": 0, "zt_stocks": [], "dt_stocks": []})
    for item in zt:
        if item["industry"]:
            industries[item["industry"]]["zt_count"] += 1
            industries[item["industry"]]["zt_stocks"].append(item["name"])
    for item in dt:
        if item["industry"]:
            industries[item["industry"]]["dt_count"] += 1
            industries[item["industry"]]["dt_stocks"].append(item["name"])
    industry_rows = []
    for name, bucket in industries.items():
        industry_rows.append(
            {
                "industry": name,
                "zt_count": bucket["zt_count"],
                "dt_count": bucket["dt_count"],
                "zt_stocks": bucket["zt_stocks"],
                "dt_stocks": bucket["dt_stocks"],
            }
        )
    industry_rows.sort(key=lambda item: (-item["zt_count"], -item["dt_count"], item["industry"]))

    time_distribution = Counter(_time_bucket(item["first_seal"]) for item in zt)
    board_distribution = Counter(item["board"] for item in zt)
    dt_board_distribution = Counter(item["board"] for item in dt)

    metrics = {
        "zt_count": zt_count,
        "zb_count": zb_count,
        "dt_count": dt_count,
        "reach_count": reach,
        "seal_rate": _round(seal_rate, 1),
        "break_rate": _round(break_rate, 1),
        "max_height": max_height,
        "ladder": {str(key): value for key, value in sorted(ladder.items(), reverse=True)},
        "dt_ladder": {str(key): value for key, value in sorted(dt_ladder.items(), reverse=True)},
        "max_dt_days": max_dt_days,
        "promotion": promotion,
        "yesterday_zt": yesterday,
        "by_board": by_board,
        "board_distribution": dict(board_distribution),
        "dt_board_distribution": dict(dt_board_distribution),
        "time_distribution": {key: time_distribution.get(key, 0) for key in ["09:25-09:30", "09:30-10:00", "10:00-11:30", "13:00-14:00", "14:00-15:00", "未知"]},
    }
    metrics["sentiment"] = compute_sentiment(metrics)

    for stock in zt:
        if stock["boards"] >= 4:
            stock["risk_note"] = "高位板，注意断板与监管风险"
        elif stock["boards"] == 3:
            stock["risk_note"] = "三板分水岭，注意分歧"
        else:
            stock["risk_note"] = ""

    high_stocks = sorted(zt, key=lambda item: (-item["boards"], -(item["seal_amount"] or 0)))[:10]
    seal_top = sorted(zt, key=lambda item: -(item["seal_amount"] or 0))[:10]
    broke_top = sorted(zb, key=lambda item: (-item["break_times"], -(item["amount"] or 0)))[:10]
    dt_top = sorted(dt, key=lambda item: (-item["dt_days"], -(item["seal_amount"] or 0)))[:10]

    if api_counts.get("zt") and api_counts["zt"] != zt_count:
        warnings.append("涨停池接口 tc={} 与实际返回 {} 条不一致，请核对分页。".format(api_counts["zt"], zt_count))
    if not zt and not zb and not dt:
        warnings.append("涨停 / 炸板 / 跌停池均为空：可能是非交易日、尚未开盘或接口异常。")
    if dt_count == 0:
        warnings.append("跌停池为 0：可能是当日无跌停，也可能是接口未覆盖该板块，报告需注明。")
    if max_height >= 6:
        warnings.append("最高连板达到 {} 板，处于高位加速区间，断板风险显著上升。".format(max_height))
    if date_text == datetime.now(CN_TZ).date().isoformat() and datetime.now(CN_TZ).hour < 15:
        warnings.append("当前为北京时间 15:00 前，数据为盘中快照，封板率 / 炸板率 / 晋级率仍会变化。")

    return {
        "meta": {
            "date": date_text,
            "previous_trading_date": previous_date,
            "generated_at": datetime.now(CN_TZ).strftime("%Y-%m-%d %H:%M:%S"),
            "timezone": "Asia/Shanghai",
            "compact": not full,
            "sources": [
                "东方财富涨停板行情中心 push2ex",
                "同花顺涨停揭秘（可选）",
                "腾讯行情",
            ],
            "warnings": warnings,
        },
        "indices": [],
        "metrics": metrics,
        "stocks": {
            "zt": zt if full else [],
            "zb": zb if full else [],
            "dt": dt if full else [],
            "yzt": yzt if full else [],
        },
        "highlights": {
            "by_height": by_height,
            "high_stocks": high_stocks,
            "seal_top": seal_top,
            "broke_top": broke_top,
            "dt_top": dt_top,
            "industries": industry_rows[:15],
        },
    }


def _fmt_yi(value):
    if value in (None, ""):
        return "-"
    return "{:.2f}亿".format(_num(value) / 100000000.0)


def _fmt_pct(value):
    if value in (None, ""):
        return "-"
    return "{:+.2f}%".format(_num(value))


def _fmt_plain_pct(value):
    if value in (None, ""):
        return "-"
    return "{:.1f}%".format(_num(value))


def _names(stocks, limit=12):
    names = [item["name"] for item in stocks[:limit]]
    if len(stocks) > limit:
        names.append("等{}只".format(len(stocks)))
    return "、".join(names) if names else "-"


def _yzt_label(item):
    if item.get("today_boards"):
        return "今日{}板".format(item["today_boards"])
    return "昨{}板".format(item.get("y_boards", 1))


def render_markdown(report):
    meta = report["meta"]
    metrics = report["metrics"]
    highlights = report["highlights"]
    lines = []
    lines.append("# A股涨停跌停复盘 · {}".format(meta["date"]))
    lines.append("")
    has_reason = any(
        item.get("reason") and item.get("reason") != "待补充"
        for item in report["stocks"]["zt"]
    )
    source_text = "东方财富涨停板行情中心、腾讯行情"
    if has_reason:
        source_text += "、同花顺涨停揭秘"
    lines.append(
        "> 数据采集：{}（北京时间）｜数据源：{}".format(meta["generated_at"], source_text)
    )
    lines.append("> 口径：涨停/炸板/跌停为收盘口径；连板高度为连续涨停交易日数；晋级率为昨日 N 板今日仍涨停的比例。")
    lines.append("")
    lines.append("## 一、市场概览")
    lines.append("")
    lines.append("| 指标 | 数值 |")
    lines.append("|---|---:|")
    lines.append("| 涨停家数 | {} |".format(metrics["zt_count"]))
    lines.append("| 炸板家数 | {} |".format(metrics["zb_count"]))
    lines.append("| 跌停家数 | {} |".format(metrics["dt_count"]))
    lines.append("| 封板率 | {} |".format(_fmt_plain_pct(metrics["seal_rate"])))
    lines.append("| 炸板率 | {} |".format(_fmt_plain_pct(metrics["break_rate"])))
    lines.append("| 最高连板 | {} 板 |".format(metrics["max_height"]))
    if metrics.get("promotion"):
        promotion = metrics["promotion"]
        lines.append("| 昨日涨停晋级率 | {} |".format(_fmt_plain_pct(promotion["rate"])))
        first_board = promotion.get("first_board") or {}
        if first_board:
            lines.append("| 1进2晋级率 | {} |".format(_fmt_plain_pct(first_board.get("rate"))))
        streak = promotion.get("streak") or {}
        if streak:
            lines.append("| 连板晋级率（≥2板） | {} |".format(_fmt_plain_pct(streak.get("rate"))))
    if metrics.get("yesterday_zt"):
        lines.append("| 昨日涨停今日平均涨幅 | {} |".format(_fmt_pct(metrics["yesterday_zt"]["avg_pct"])))
        lines.append("| 昨日涨停今日红盘率 | {} |".format(_fmt_plain_pct(metrics["yesterday_zt"]["red_rate"])))
    sentiment = metrics.get("sentiment") or {}
    if sentiment.get("temperature") is not None:
        lines.append("| 情绪温度（启发式） | {} / 100（{}） |".format(sentiment["temperature"], sentiment["level"]))
    lines.append("")

    by_board = metrics.get("by_board") or {}
    if by_board:
        lines.append("### 分板统计")
        lines.append("")
        lines.append("| 板块 | 涨停 | 炸板 | 跌停 | 封板率 | 炸板率 | 最高板 | 昨涨停晋级率 |")
        lines.append("|---|---:|---:|---:|---:|---:|---:|---:|")
        for board in ["主板", "创业板", "科创板", "北交所"]:
            item = by_board.get(board) or {}
            board_promotion = item.get("promotion") or {}
            lines.append(
                "| {} | {} | {} | {} | {} | {} | {} | {} |".format(
                    board,
                    item.get("zt_count", 0),
                    item.get("zb_count", 0),
                    item.get("dt_count", 0),
                    _fmt_plain_pct(item.get("seal_rate")),
                    _fmt_plain_pct(item.get("break_rate")),
                    item.get("max_height", 0),
                    _fmt_plain_pct(board_promotion.get("rate")),
                )
            )
        lines.append("")
        lines.append("> 顶层封板率、炸板率、晋级率、情绪温度为全市场混算；分板判断用上表，跨板比较用累计涨幅。")
        lines.append("")

    if report["indices"]:
        lines.append("### 指数")
        lines.append("")
        lines.append("| 指数 | 收盘 | 涨跌幅 | 成交额 |")
        lines.append("|---|---:|---:|---:|")
        for item in report["indices"]:
            lines.append(
                "| {} | {} | {} | {} |".format(
                    item["name"], item["price"], _fmt_pct(item["pct"]), _fmt_yi(item["amount"])
                )
            )
        lines.append("")

    lines.append("## 二、连板梯队")
    lines.append("")
    lines.append("| 高度 | 家数 | 个股 |")
    lines.append("|---:|---:|---|")
    for row in highlights["by_height"]:
        lines.append("| {}板 | {} | {} |".format(row["height"], row["count"], _names(row["stock_details"], 15)))
    if not highlights["by_height"]:
        lines.append("| - | 0 | - |")
    lines.append("")

    lines.append("## 三、高标与封单")
    lines.append("")
    lines.append("| 名称 | 代码 | 连板 | 涨幅 | 封单 | 封成比 | 首封 | 换手 | 行业 | 板型/原因 |")
    lines.append("|---|---|---:|---:|---:|---:|---|---:|---|---|")
    for item in highlights["high_stocks"]:
        reason = item.get("board_type") or item.get("reason") or "待补充"
        if item.get("reason") and item.get("reason") != "待补充" and item.get("board_type"):
            reason = "{} / {}".format(item["board_type"], item["reason"])
        seal_ratio = item.get("seal_ratio")
        lines.append(
            "| {} | {} | {} | {} | {} | {} | {} | {}% | {} | {} |".format(
                item["name"],
                item["code"],
                item["boards"],
                _fmt_pct(item["pct"]),
                _fmt_yi(item["seal_amount"]),
                "{:.2f}%".format(seal_ratio) if seal_ratio is not None else "-",
                item["first_seal"] or "-",
                item["turnover"],
                item["industry"] or "-",
                reason or "待补充",
            )
        )
    if not highlights["high_stocks"]:
        lines.append("| - | - | - | - | - | - | - | - | - | - |")
    lines.append("")

    if metrics.get("promotion"):
        promotion = metrics["promotion"]
        lines.append("## 四、晋级率（昨日涨停 → 今日）")
        lines.append("")
        lines.append("| 昨日高度 | 昨日涨停数 | 今日晋级 | 晋级率 | 晋级个股 |")
        lines.append("|---:|---:|---:|---:|---|")
        for row in promotion["by_height"]:
            lines.append(
                "| {}板→{}板 | {} | {} | {} | {} |".format(
                    row["from_height"],
                    row["to_height"],
                    row["yesterday_count"],
                    row["promoted"],
                    _fmt_plain_pct(row["rate"]),
                    "、".join(row["stocks"][:12]) or "-",
                )
            )
        lines.append("| **合计** | **{}** | **{}** | **{}** | - |".format(
            promotion["yesterday_count"], promotion["promoted_count"], _fmt_plain_pct(promotion["rate"])
        ))
        lines.append("")
        if metrics.get("yesterday_zt"):
            yesterday = metrics["yesterday_zt"]
            lines.append("### 昨日涨停今日表现")
            lines.append("")
            lines.append(
                "平均涨幅 {} ｜ 中位数 {} ｜ 红盘率 {} ｜ 今日涨停率 {} ｜ 今日跌停率 {}".format(
                    _fmt_pct(yesterday["avg_pct"]),
                    _fmt_pct(yesterday["median_pct"]),
                    _fmt_plain_pct(yesterday["red_rate"]),
                    _fmt_plain_pct(yesterday["limit_rate"]),
                    _fmt_plain_pct(yesterday["dt_rate"]),
                )
            )
            lines.append("")
            if yesterday.get("top"):
                lines.append("强势：{}".format("、".join(
                    "{} {}({})".format(item["name"], _fmt_pct(item["pct"]), _yzt_label(item))
                    for item in yesterday["top"]
                )))
                lines.append("")
            if yesterday.get("bottom"):
                lines.append("弱势：{}".format("、".join(
                    "{} {}({})".format(item["name"], _fmt_pct(item["pct"]), _yzt_label(item))
                    for item in yesterday["bottom"]
                )))
                lines.append("")
    else:
        lines.append("## 四、晋级率（昨日涨停 → 今日）")
        lines.append("")
        lines.append("昨日涨停池不可用，晋级率待补充。")
        lines.append("")

    lines.append("## 五、跌停与炸板")
    lines.append("")
    if metrics["dt_count"]:
        lines.append("跌停 {} 家，最高连续跌停 {} 天。".format(metrics["dt_count"], metrics["max_dt_days"]))
        lines.append("")
        lines.append("| 名称 | 代码 | 连续跌停 | 跌幅 | 封单 | 开板次数 | 行业 |")
        lines.append("|---|---|---:|---:|---:|---:|---|")
        for item in highlights["dt_top"]:
            lines.append(
                "| {} | {} | {} | {} | {} | {} | {} |".format(
                    item["name"],
                    item["code"],
                    item["dt_days"],
                    _fmt_pct(item["pct"]),
                    _fmt_yi(item["seal_amount"]),
                    item["open_times"],
                    item["industry"] or "-",
                )
            )
    else:
        lines.append("跌停 0 家（或接口未返回）。")
    lines.append("")
    if metrics["zb_count"]:
        lines.append("炸板 {} 家，炸板率 {}。".format(metrics["zb_count"], _fmt_plain_pct(metrics["break_rate"])))
        lines.append("")
        lines.append("| 名称 | 代码 | 涨幅 | 炸板次数 | 振幅 | 首封 | 行业 |")
        lines.append("|---|---|---:|---:|---:|---|---|")
        for item in highlights["broke_top"]:
            lines.append(
                "| {} | {} | {} | {} | {}% | {} | {} |".format(
                    item["name"],
                    item["code"],
                    _fmt_pct(item["pct"]),
                    item["break_times"],
                    item["amplitude"],
                    item["first_seal"] or "-",
                    item["industry"] or "-",
                )
            )
    lines.append("")

    if metrics.get("time_distribution"):
        lines.append("## 六、涨停时间分布")
        lines.append("")
        lines.append("| 时段 | 家数 |")
        lines.append("|---|---:|")
        for key, value in metrics["time_distribution"].items():
            lines.append("| {} | {} |".format(key, value))
        lines.append("")

    if highlights["industries"]:
        lines.append("## 七、行业分布")
        lines.append("")
        lines.append("| 行业 | 涨停数 | 跌停数 | 涨停个股 |")
        lines.append("|---|---:|---:|---|")
        for item in highlights["industries"]:
            lines.append(
                "| {} | {} | {} | {} |".format(
                    item["industry"],
                    item["zt_count"],
                    item["dt_count"],
                    "、".join(item["zt_stocks"][:8]) or "-",
                )
            )
        lines.append("")

    if meta.get("warnings"):
        lines.append("## 八、数据提示")
        lines.append("")
        for warning in meta["warnings"]:
            lines.append("- {}".format(warning))
        lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("以上为公开行情数据与固定口径的机械化统计，不构成投资建议。市场有风险，投资需谨慎。")
    lines.append("")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="采集 A 股涨停 / 跌停 / 炸板数据并计算连板情绪指标。",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "示例：\n"
            "  python3 fetch_limit_data.py\n"
            "  python3 fetch_limit_data.py --date 20261202\n"
            "  python3 fetch_limit_data.py --format json --out data.json\n"
            "  python3 fetch_limit_data.py --format summary --date 20261127\n"
            "  python3 fetch_limit_data.py --no-reason --full"
        ),
    )
    parser.add_argument("--date", help="交易日 YYYYMMDD 或 YYYY-MM-DD；默认最近交易日")
    parser.add_argument(
        "--format",
        choices=["markdown", "json", "summary"],
        default="markdown",
        help="输出格式；summary 只输出 meta/indices/metrics，适合多日趋势比较",
    )
    parser.add_argument("--out", help="写入文件；默认输出到 stdout")
    parser.add_argument("--full", action="store_true", help="JSON 输出全部个股明细（默认只输出汇总与 Top 列表）")
    parser.add_argument("--no-reason", action="store_true", help="跳过同花顺涨停原因（更快、更稳）")
    parser.add_argument("--timeout", type=int, default=15, help="单次请求超时秒数，默认 15")
    args = parser.parse_args(argv)

    warnings = []
    try:
        trading_dates = []
        try:
            trading_dates = fetch_trading_dates(args.timeout)
        except DataError as exc:
            warnings.append("交易日列表获取失败：{}".format(exc))
        date_text, previous_date, date_warnings = resolve_date(args.date, trading_dates, args.timeout)
        warnings.extend(date_warnings)
        set_analysis_date(date_text)

        pools = {}
        api_counts = {}
        for kind in ["zt", "dt", "zb", "yzt"]:
            try:
                result = fetch_pool(kind, date_text.replace("-", ""), args.timeout)
                pools[kind] = result["pool"]
                api_counts[kind] = result["tc"]
                if not result["available"]:
                    warnings.append("{} 池接口返回空 data（可能为非交易日）。".format(kind))
            except DataError as exc:
                pools[kind] = []
                api_counts[kind] = 0
                warnings.append("{} 池获取失败：{}".format(kind, exc))
            time.sleep(0.2)

        zt = [normalize_zt(item) for item in pools.get("zt", [])]
        zb = [normalize_zb(item) for item in pools.get("zb", [])]
        dt = [normalize_dt(item) for item in pools.get("dt", [])]
        yzt = [normalize_yzt(item) for item in pools.get("yzt", [])]

        reason_map = {}
        if not args.no_reason:
            try:
                reason_map = fetch_ths_reasons(date_text.replace("-", ""), args.timeout)
            except DataError as exc:
                warnings.append("同花顺涨停原因获取失败，涨停原因/板型标注为待补充：{}".format(exc))
            if reason_map:
                ths_anomalies = []
                for stock in zt:
                    info = reason_map.get(stock["code"])
                    if not info:
                        continue
                    stock["reason"] = info["reason"] or "待补充"
                    stock["board_type"] = info["board_type"] or ""
                    stock["ths_high_days"] = info["high_days"] or ""
                    stock["is_again"] = info["is_again"]
                    if info.get("seal_rate") is not None:
                        seal_value = _num(info["seal_rate"]) * 100.0
                        if seal_value <= 0 and stock["break_times"] == 0:
                            ths_anomalies.append(stock["name"])
                        else:
                            stock["seal_success_rate"] = _round(seal_value, 1)
                if ths_anomalies:
                    warnings.append(
                        "同花顺封板成功率存在异常 0 值（收盘涨停且炸板 0 次却显示 0%），已忽略：{}。".format(
                            "、".join(ths_anomalies[:10])
                        )
                    )
                if len(reason_map) != len(zt):
                    warnings.append(
                        "同花顺涨停池 {} 条，与东财涨停池 {} 条存在口径差异，未匹配个股的原因待补充。".format(
                            len(reason_map), len(zt)
                        )
                    )
            elif not args.no_reason:
                warnings.append("同花顺涨停原因为空，涨停原因/板型标注为待补充。")
        else:
            for stock in zt:
                stock["reason"] = "待补充"
            warnings.append(
                "已跳过同花顺涨停原因（--no-reason）：原因/板型待补充，且未做东财与同花顺涨停池口径核对。"
            )

        indices = []
        try:
            indices = fetch_indices(args.timeout)
        except DataError as exc:
            warnings.append("指数行情获取失败：{}".format(exc))
        if indices:
            quote_date = (indices[0].get("time") or "")[:10]
            if quote_date and quote_date != date_text:
                warnings.append(
                    "指数行情为 {}，与复盘日期 {} 不一致，已省略指数数据。".format(
                        quote_date, date_text
                    )
                )
                indices = []

        full = args.full or args.format == "markdown"
        report = build_report(
            date_text, previous_date, zt, dt, zb, yzt, warnings, api_counts, full=full
        )
        report["indices"] = indices
        if not indices and not any("指数行情为" in warning for warning in warnings):
            warnings.append("指数行情为空，报告中的指数部分需标注待补充。")

        if args.format == "summary":
            output = json.dumps(
                {
                    "meta": report["meta"],
                    "indices": report["indices"],
                    "metrics": report["metrics"],
                },
                ensure_ascii=False,
                indent=2,
            )
        elif args.format == "json":
            output = json.dumps(report, ensure_ascii=False, indent=2)
        else:
            output = render_markdown(report)

        if args.out:
            with open(args.out, "w", encoding="utf-8") as handle:
                handle.write(output)
                if not output.endswith("\n"):
                    handle.write("\n")
        else:
            sys.stdout.write(output)
            if not output.endswith("\n"):
                sys.stdout.write("\n")

        if not zt and not zb and not dt:
            return 2
        return 0
    except DataError as exc:
        sys.stderr.write("数据采集失败：{}\n".format(exc))
        return 2
    except KeyboardInterrupt:
        sys.stderr.write("已中断。\n")
        return 130


if __name__ == "__main__":
    sys.exit(main())
