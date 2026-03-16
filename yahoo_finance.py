"""
Yahoo Finance data fetcher for DividendAnalysis integration.

Provides dividend and price data in the exact format expected by DividendAnalysis.get_data():
- dividend_df: DataFrame(index=DatetimeIndex(name='date'), columns=['dividend'])
- price_df: DataFrame(index=DatetimeIndex(name='date'), columns=['Close'])

Supports both US and KR stocks via yfinance, with HDF5 fallback for KR dividends.
"""
from typing import Optional, Tuple

import pandas as pd
import yfinance as yf

from hdf5_control import HDF5StoreManager


def detect_market(ticker: str) -> str:
    """Detect market based on ticker suffix. Returns 'KR' or 'US'."""
    return 'KR' if ticker.endswith(('.KS', '.KQ')) else 'US'


def fetch_yfinance_data(ticker: str) -> Tuple[Optional[pd.DataFrame], pd.DataFrame]:
    """
    Fetch dividend and price data from yfinance.

    Supports both US and KR stocks. For KR stocks, yfinance now provides
    reliable dividend data. Returns dividend_df=None only if the stock
    has no dividend history (e.g., growth stocks).

    Args:
        ticker: Stock ticker symbol (e.g., 'AAPL', '005930.KS')

    Returns:
        (dividend_df, price_df) where dividend_df may be None if stock pays no dividends.

    Raises:
        ValueError: If ticker not found or no data available.
    """
    yf_ticker = yf.Ticker(ticker)

    # Fetch price history (max period for comprehensive analysis)
    history = yf_ticker.history(period='max')

    if history.empty:
        raise ValueError(f"No price data found for ticker '{ticker}'")

    # Extract price data
    price_df = history[['Close']].copy()
    price_df.index = _normalize_index(price_df.index)
    price_df.index.name = 'date'
    price_df = price_df.sort_index()

    # Extract dividend data (works for both US and KR stocks)
    dividends = yf_ticker.dividends
    dividend_df = None

    if not dividends.empty:
        dividend_df = dividends.to_frame(name='dividend')
        dividend_df = dividend_df[dividend_df['dividend'] > 0]
        dividend_df.index = _normalize_index(dividend_df.index)
        dividend_df.index.name = 'date'
        dividend_df = dividend_df.sort_index()

    return dividend_df, price_df


def fetch_dividend_from_hdf5(ticker: str, hdf5_path: str) -> pd.DataFrame:
    """
    Fallback: fetch dividend data from HDF5 store for Korean stocks.

    Args:
        ticker: Stock ticker symbol (e.g., '005930.KS')
        hdf5_path: Path to HDF5 file containing dividend data.

    Returns:
        DataFrame(index=DatetimeIndex(name='date'), columns=['dividend'])

    Raises:
        ValueError: If ticker data not found in HDF5.
    """
    market = detect_market(ticker)
    country_key = 'KR' if market == 'KR' else 'US'

    store = HDF5StoreManager(hdf5_path)
    div_table = store.read(f'{country_key}/dividends_0430')

    if div_table is None:
        raise ValueError(f"HDF5 key '{country_key}/dividends_0430' not found in {hdf5_path}")

    try:
        ticker_dividend = div_table.loc[ticker]
    except KeyError:
        raise ValueError(f"Ticker '{ticker}' not found in HDF5 dividend data")

    ticker_dividend.index = pd.to_datetime(ticker_dividend.index)
    ticker_dividend.index.name = 'date'
    ticker_dividend = ticker_dividend.sort_index()

    return ticker_dividend


def _normalize_index(index: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """Remove timezone info from DatetimeIndex if present."""
    if index.tz is not None:
        return index.tz_localize(None)
    return index
