# 参考：迅投QMT/知乎《基于macd的日内回转交易策略》与示例代码思路
# 链接：https://zhuanlan.zhihu.com/p/624341942
# 原策略（摘要）：
#   - 先建立底仓（如 10000 股）；
#   - 在 60s/分钟线用 talib.MACD(12,26,9)，取 [0] 为 MACD 快慢线差（即通常所说的 MACD 线 / DIF）；
#   - 当 macd>0 且 macd_pre<0 时买入固定手数；macd<0 且 macd_pre>0 时卖出；且 14:55 之后该分支不再下 MACD 单；
#   - 14:55 当根做“回转”把仓位调回开盘前；每日成交量限制等需账户状态，QMT 内实现。
# 本文件适用于 QuantDinger「指标 IDE」：仅向引擎提供 df['buy'] / df['sell'] 与副图，不含 order_shares、底仓/回转单。
# 不支持 import talib，MACD[0] 用 EMA(12)−EMA(26) 与 TA-Lib 常见约定一致；禁用时区见参数 apply_cn_time。

# @strategy stopLossPct 0.02
# @strategy takeProfitPct 0.04
# @strategy entryPct 0.2
# @strategy tradeDirection long

# @param fast int 12 MACD 快线
# @param slow int 26 MACD 慢线
# @param signal int 9 DEA 周期（作图用，与原文信号一致用 [0] 线穿零）
# @param apply_cn_time bool true 在 A 股时启用 14:55/14:56 规则；非 A 股(crypto 等)自动忽略
# 与「[示例] MACD 柱穿零轴」不同：本指标是 DIF 线穿零，彼为柱状线(hist)穿零

my_indicator_name = "[示例] QMT MACD 零轴日内回转"
my_indicator_description = "DIF 线穿零。14:55 规则仅 A 股 market；SOL 等 7x24 不判时段。"

df = df.copy()
fast = int(params.get("fast", 12))
slow = int(params.get("slow", 26))
sig_n = int(params.get("signal", 9))
apply_cn_time = str(params.get("apply_cn_time", "true")).lower() in ("1", "true", "yes", "on")

def _is_cn_ashare():
    try:
        m = str((backtest_params or {}).get("market", "") or "").strip().lower()
    except NameError:
        m = ""
    return m in ("cnstock", "a_share", "ashare", "cn_stock", "cn-a", "cna")

use_1455_halt = apply_cn_time and _is_cn_ashare()

close = df["close"].astype("float64")

# 等同 talib.MACD(close)[0]：DIF
ema_f = close.ewm(span=fast, adjust=False).mean()
ema_s = close.ewm(span=slow, adjust=False).mean()
macd = ema_f - ema_s
macd_pre = macd.shift(1)
dea = macd.ewm(span=sig_n, adjust=False).mean()
hist = 2.0 * (macd - dea)

# 原文：macd > 0 且 macd_pre < 0 买入；macd < 0 且 macd_pre > 0 卖出
raw_buy = (macd > 0) & (macd_pre < 0)
raw_sell = (macd < 0) & (macd_pre > 0)

# 仅 A 股：>1455 不交易、14:55 当根不跑 MACD（与 QMT 例程一致）
if use_1455_halt:
    hhmm = None
    if "time" in df.columns:
        tt = pd.to_datetime(df["time"], errors="coerce")
        hhmm = tt.dt.hour * 100 + tt.dt.minute
    elif isinstance(df.index, pd.DatetimeIndex):
        hhmm = (df.index.hour * 100 + df.index.minute).astype(int)
    if hhmm is not None:
        after_close = hhmm > 1455
        at_1455 = hhmm == 1455
        block = after_close | at_1455
        raw_buy = raw_buy & (~block)
        raw_sell = raw_sell & (~block)

# 边沿去重（避免同一条件连续为 True 的极窄情况）
df["buy"] = (raw_buy.fillna(False) & (~raw_buy.shift(1).fillna(False))).astype(bool)
df["sell"] = (raw_sell.fillna(False) & (~raw_sell.shift(1).fillna(False))).astype(bool)

n = len(df)
zero_line = [0.0] * n
buy_marks = [
    float(df["low"].iloc[i] * 0.998) if bool(df["buy"].iloc[i]) else None for i in range(n)
]
sell_marks = [
    float(df["high"].iloc[i] * 1.002) if bool(df["sell"].iloc[i]) else None for i in range(n)
]

output = {
    "name": my_indicator_name,
    "plots": [
        {
            "name": "MACD( talib[0] )",
            "data": macd.replace([float("inf"), float("-inf")], float("nan")).fillna(0.0).tolist(),
            "color": "#2196F3",
            "overlay": False,
            "type": "line",
        },
        {
            "name": "DEA",
            "data": dea.replace([float("inf"), float("-inf")], float("nan")).fillna(0.0).tolist(),
            "color": "#FF9800",
            "overlay": False,
            "type": "line",
        },
        {
            "name": "2*(DIF-DEA)",
            "data": hist.replace([float("inf"), float("-inf")], float("nan")).fillna(0.0).tolist(),
            "color": "#9E9E9E",
            "overlay": False,
            "type": "line",
        },
        {"name": "零轴", "data": zero_line, "color": "#BDBDBD", "overlay": False, "type": "line"},
    ],
    "signals": [
        {"type": "buy", "text": "MACD>0&pre<0", "color": "#00C853", "data": buy_marks},
        {"type": "sell", "text": "MACD<0&pre>0", "color": "#FF1744", "data": sell_marks},
    ],
    "calculatedVars": {
        "ref": "https://zhuanlan.zhihu.com/p/624341942",
        "a_share_1455": use_1455_halt,
    },
}
