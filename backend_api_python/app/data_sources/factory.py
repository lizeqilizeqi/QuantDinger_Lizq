"""
数据源工厂
根据市场类型返回对应的数据源
"""
from typing import Dict, List, Any, Optional

from app.data_sources.base import BaseDataSource
from app.utils.logger import get_logger

logger = get_logger(__name__)

# 工厂内部与缓存仅使用这些规范键
_CANONICAL_MARKETS = ("Crypto", "CNStock", "HKStock", "USStock", "Forex", "Futures")


def _normalize_market_to_canonical(market: str) -> str:
    """
    将前端/路由可能传入的别名统一为 _create_source 使用的规范名。

    典型问题：回测请求体里 market 为 "crypto"（小写）时，旧逻辑直接查不到数据源，
    get_kline 会吞掉 ValueError 并返回空列表，表现为「有日期却无 K 线」。
    """
    raw = (market or "").strip()
    if not raw:
        raise ValueError("市场类型不能为空")

    key = raw.lower()
    alias_map: Dict[str, str] = {
        "crypto": "Crypto",
        "cryptocurrency": "Crypto",
        "cryptocurrencies": "Crypto",
        "cnstock": "CNStock",
        "cn_stock": "CNStock",
        "a_share": "CNStock",
        "ashare": "CNStock",
        "a股": "CNStock",
        "hkstock": "HKStock",
        "hk_stock": "HKStock",
        "h_share": "HKStock",
        "usstock": "USStock",
        "us_stock": "USStock",
        "forex": "Forex",
        "fx": "Forex",
        "futures": "Futures",
    }
    if key in alias_map:
        return alias_map[key]
    for c in _CANONICAL_MARKETS:
        if raw.lower() == c.lower():
            return c
    if raw in _CANONICAL_MARKETS:
        return raw
    raise ValueError(f"不支持的市场类型: {market}")


class DataSourceFactory:
    """数据源工厂"""
    
    _sources: Dict[str, BaseDataSource] = {}
    
    @classmethod
    def get_source(cls, market: str) -> BaseDataSource:
        """
        获取指定市场的数据源
        
        Args:
            market: 市场类型 (Crypto, USStock, Forex, Futures)
            
        Returns:
            数据源实例
        """
        canonical = _normalize_market_to_canonical(market)
        if canonical not in cls._sources:
            cls._sources[canonical] = cls._create_source(canonical)
        return cls._sources[canonical]

    @classmethod
    def get_data_source(cls, name: str) -> BaseDataSource:
        """
        Backward compatible alias used by older code paths.

        Some modules historically called `get_data_source("binance")` to fetch a crypto data source.
        In the localized Python backend we primarily use `get_source("Crypto")`.
        """
        key = (name or "").strip().lower()
        if key in ("crypto", "binance", "okx", "bybit", "bitget", "kucoin", "gate", "mexc", "kraken", "coinbase"):
            return cls.get_source("Crypto")
        if key in ("futures",):
            return cls.get_source("Futures")
        # Default to Crypto for safety (most callers want a ticker for crypto pairs).
        return cls.get_source("Crypto")
    
    @classmethod
    def _create_source(cls, market: str) -> BaseDataSource:
        """创建数据源实例"""
        if market == 'Crypto':
            from app.data_sources.crypto import CryptoDataSource
            return CryptoDataSource()
        elif market == 'CNStock':
            from app.data_sources.cn_stock import CNStockDataSource
            return CNStockDataSource()
        elif market == 'HKStock':
            from app.data_sources.hk_stock import HKStockDataSource
            return HKStockDataSource()
        elif market == 'USStock':
            from app.data_sources.us_stock import USStockDataSource
            return USStockDataSource()
        elif market == 'Forex':
            from app.data_sources.forex import ForexDataSource
            return ForexDataSource()
        elif market == 'Futures':
            from app.data_sources.futures import FuturesDataSource
            return FuturesDataSource()
        else:
            raise ValueError(f"不支持的市场类型: {market}")
    
    @classmethod
    def get_kline(
        cls,
        market: str,
        symbol: str,
        timeframe: str,
        limit: int,
        before_time: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        获取K线数据的便捷方法
        
        Args:
            market: 市场类型
            symbol: 交易对/股票代码
            timeframe: 时间周期
            limit: 数据条数
            before_time: 获取此时间之前的数据
            
        Returns:
            K线数据列表
        """
        try:
            source = cls.get_source(market)
            klines = source.get_kline(symbol, timeframe, limit, before_time)
            
            # 确保数据按时间排序
            klines.sort(key=lambda x: x['time'])
            
            return klines
        except Exception as e:
            logger.error(f"Failed to fetch K-lines {market}:{symbol} - {str(e)}")
            return []
    
    @classmethod
    def get_ticker(cls, market: str, symbol: str) -> Dict[str, Any]:
        """
        获取实时报价的便捷方法
        
        Args:
            market: 市场类型
            symbol: 交易对/股票代码
            
        Returns:
            实时报价数据: {
                'last': 最新价,
                'change': 涨跌额,
                'changePercent': 涨跌幅,
                ...
            }
        """
        try:
            source = cls.get_source(market)
            return source.get_ticker(symbol)
        except NotImplementedError:
            logger.warning(f"get_ticker not implemented for market: {market}")
            return {'last': 0, 'symbol': symbol}
        except Exception as e:
            logger.error(f"Failed to fetch ticker {market}:{symbol} - {str(e)}")
            return {'last': 0, 'symbol': symbol}

