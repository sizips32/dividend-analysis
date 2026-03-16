"""
FastAPI backend for Dividend Analysis.

Exposes the DividendAnalysis engine as REST endpoints,
using yfinance as the primary data source.

Run: uvicorn api:app --host 127.0.0.1 --port 8000 --reload
"""
import io
import math
import os
import sys
from contextlib import redirect_stdout
from typing import List, Literal, Optional

import numpy_financial as num_finance
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from config_control import DDMConfig
from div_core import DividendAnalysis

app = FastAPI(
    title="Dividend Analysis API",
    version="1.0.0",
    description="DDM-based dividend stock valuation and analysis",
)

# CORS for frontend dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)


# --- Pydantic Models --- #

DIVIDEND_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dividends.h5')

class AnalyzeRequest(BaseModel):
    ticker: str = Field(..., examples=["AAPL"], description="Stock ticker symbol")
    data_source: Literal['yfinance', 'hdf5'] = Field(default='yfinance')
    update_method: Literal['manual', 'average', 'latest', 'pass'] = Field(default='pass')
    manual_dividend_value: Optional[float] = Field(default=None)
    n_years_average: int = Field(default=5, ge=1, le=20)
    growth_rate: float = Field(default=0.05, ge=-0.5, le=1.0, description="Annual growth rate assumption")


class DDMRequest(AnalyzeRequest):
    g_strategy: Literal['fixed', 'two_stage', 'three_stage', 'custom_list'] = Field(default='fixed')
    years: int = Field(default=10, ge=1, le=50)
    switch_year1: int = Field(default=3, ge=1)
    switch_year2: int = Field(default=7, ge=1)
    scale_g2: float = Field(default=0.6, ge=0.0, le=1.0)
    scale_g3: float = Field(default=0.3, ge=0.0, le=1.0)
    custom_growths: Optional[List[float]] = Field(default=None)
    cost_discount_rate: float = Field(default=0.0, ge=0.0, le=1.0)
    demand_return: float = Field(default=0.05, ge=0.0, le=1.0)


class YearlyDividendRecord(BaseModel):
    year: int
    dividend_sum: float
    dividend_count: float
    growth_rate: Optional[float] = None


class GrowthEstimateRecord(BaseModel):
    method: str
    growth_rate: str
    stability_index: str
    outlier_count: str


class AnalyzeResponse(BaseModel):
    ticker: str
    market: str
    currency: str

    # Price
    current_price: float

    # Yield stats
    current_yield: float
    avg_yield: float
    median_yield: float
    min_yield: float
    max_yield: float
    yield_percentile: float
    yield_spread: float

    # Consecutive info
    consecutive_dividends: int
    consecutive_growth: int

    # Special events
    cut_years: List[int]
    special_dividend_years: List[int]

    # Growth estimates
    growth_summary: List[GrowthEstimateRecord]

    # DDM results
    fair_value: float
    safety_margin_lv1: float
    safety_margin_lv2: float
    upside_potential: float
    irr: float
    irr_lv1: float
    irr_lv2: float
    npv: float
    demand_return: float

    # Historical data (for frontend charts)
    yearly_dividends: List[YearlyDividendRecord]

    # Time-series data (for line charts, last 7 years, weekly sampled)
    price_yield_series: List[dict]
    treasury_series: List[dict]


class DDMResponse(BaseModel):
    ticker: str
    fair_value: float
    growth_schedule: List[float]
    projected_dividends: List[float]
    irr: float
    npv: float


class HealthResponse(BaseModel):
    status: str
    version: str


# --- Helper --- #

def _create_analysis(req: AnalyzeRequest) -> DividendAnalysis:
    """Factory: create DividendAnalysis in non-interactive API mode."""
    da = DividendAnalysis(
        ticker=req.ticker,
        dividend_path=DIVIDEND_PATH,
        auto_init=False,
        data_source=req.data_source,
    )

    # Suppress print output from analysis library
    with redirect_stdout(io.StringIO()):
        da.init_for_api(
            method=req.update_method,
            manual_value=req.manual_dividend_value,
            n_years=req.n_years_average,
            growth_rate=req.growth_rate,
        )

    return da


def _build_ddm_config(req: DDMRequest) -> DDMConfig:
    """Build DDMConfig from API request."""
    return DDMConfig(
        g=req.growth_rate,
        g_strategy=req.g_strategy,
        years=req.years,
        switch_year1=req.switch_year1,
        switch_year2=req.switch_year2,
        scale_g2=req.scale_g2,
        scale_g3=req.scale_g3,
        custom_growths=req.custom_growths,
        cost_discount_rate=req.cost_discount_rate,
        demand_return=req.demand_return,
    )


# --- Endpoints --- #

@app.get("/api/health", response_model=HealthResponse)
def health_check():
    return HealthResponse(status="ok", version="1.0.0")


@app.post("/api/analyze", response_model=AnalyzeResponse)
def analyze(req: AnalyzeRequest):
    try:
        da = _create_analysis(req)
        config = DDMConfig(g=req.growth_rate)

        with redirect_stdout(io.StringIO()):
            data = da._prepare_tearsheet_data(ddm_config=config)
            yearly_df = da.yearly_dividend
            growth_df = da.summarize_growth_estimates(display_option=False)
            treasury_df = da.treasury_rate

        # Build time-series for charts (last 7 years, weekly sampled to keep payload small)
        import pandas as pd
        daily_yield_raw = data['daily_yield_df'].copy()
        daily_yield_raw['date'] = pd.to_datetime(daily_yield_raw['date'])
        daily_yield_indexed = daily_yield_raw.set_index('date')
        cutoff = daily_yield_indexed.index.max() - pd.DateOffset(years=7)
        daily_yield_7y = daily_yield_indexed.loc[daily_yield_indexed.index >= cutoff]
        daily_yield_weekly = daily_yield_7y.resample('W').last().dropna()

        price_yield_series = [
            {
                'date': idx.strftime('%Y-%m-%d'),
                'price': float(row['Close']),
                'yield': float(row['dividend yield']),
            }
            for idx, row in daily_yield_weekly.iterrows()
        ]

        treasury_weekly = treasury_df.resample('W').last().dropna()
        cutoff_t = treasury_weekly.index.max() - pd.DateOffset(years=7)
        treasury_7y = treasury_weekly.loc[treasury_weekly.index >= cutoff_t]
        treasury_series = [
            {'date': idx.strftime('%Y-%m-%d'), 'rate': float(row['DGS10']) / 100}
            for idx, row in treasury_7y.iterrows()
        ]

        # Build yearly dividend records
        yearly_records = []
        for year_idx, row in yearly_df.iterrows():
            growth_val = row.get('growth rate')
            yearly_records.append(YearlyDividendRecord(
                year=int(year_idx),
                dividend_sum=float(row['dividend sum']),
                dividend_count=float(row['dividend count']),
                growth_rate=float(growth_val) if growth_val is not None and math.isfinite(growth_val) else None,
            ))

        # Build growth estimate records
        growth_records = []
        for _, row in growth_df.iterrows():
            growth_records.append(GrowthEstimateRecord(
                method=str(row.iloc[0]),
                growth_rate=str(row.iloc[1]),
                stability_index=str(row.iloc[2]) if len(row) > 2 else '-',
                outlier_count=str(row.iloc[3]) if len(row) > 3 else '-',
            ))

        fair_value = float(data['ddm_results']['sum_fcf'])
        current_price = float(data['current_price'])

        return AnalyzeResponse(
            ticker=req.ticker,
            market=da.classify_market(),
            currency=da.currency_unit,
            current_price=current_price,
            current_yield=float(data['current_yield']),
            avg_yield=float(data['avg_yield']),
            median_yield=float(data['median_yield']),
            min_yield=float(data['min_yield']),
            max_yield=float(data['max_yield']),
            yield_percentile=float(data['yield_percentile']),
            yield_spread=float(data['yield_spread']),
            consecutive_dividends=data['consecutive_dividend']['연속 배당 횟수'],
            consecutive_growth=data['consecutive_dividend']['연속 배당 증가 횟수'],
            cut_years=data['special_and_cut']['cut_dividend_years'],
            special_dividend_years=data['special_and_cut']['special_dividend_years'],
            growth_summary=growth_records,
            fair_value=fair_value,
            safety_margin_lv1=float(data['ddm_results_lv1']['sum_fcf']),
            safety_margin_lv2=float(data['ddm_results_lv2']['sum_fcf']),
            upside_potential=(fair_value / current_price) - 1 if current_price > 0 else 0,
            irr=float(data['irr']),
            irr_lv1=float(data['irr_lv1']),
            irr_lv2=float(data['irr_lv2']),
            npv=float(data['npv']),
            demand_return=float(data['demand_return']),
            yearly_dividends=yearly_records,
            price_yield_series=price_yield_series,
            treasury_series=treasury_series,
        )

    except ValueError as e:
        msg = str(e)
        if 'possibly delisted' in msg or 'No price data' in msg:
            msg = (
                f"Ticker '{req.ticker}' not found. "
                "For Korean stocks, use Yahoo Finance format: e.g. 005930.KS (KOSPI), 035720.KQ (KOSDAQ)"
            )
        raise HTTPException(status_code=400, detail=msg)
    except Exception:
        raise HTTPException(status_code=500, detail="Analysis failed. Please check the ticker symbol and try again.")


@app.post("/api/ddm", response_model=DDMResponse)
def ddm_calculation(req: DDMRequest):
    try:
        da = _create_analysis(req)
        config = _build_ddm_config(req)

        with redirect_stdout(io.StringIO()):
            result = da._calc_ddm_projection(config)
            current_price = float(da.price.iloc[-1, 0])
            irr = da._calculate_irr(result['fcf'], current_price)
            npv_val = num_finance.npv(req.demand_return, result['fcf'])

        return DDMResponse(
            ticker=req.ticker,
            fair_value=float(result['sum_fcf']),
            growth_schedule=[float(g) for g in result['growth_schedule']],
            projected_dividends=[float(d) for d in result['fcf']],
            irr=float(irr),
            npv=float(npv_val),
        )

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception:
        raise HTTPException(status_code=500, detail="DDM calculation failed. Please check the parameters and try again.")
