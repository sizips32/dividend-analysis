from typing import Dict, List, Optional, Tuple, Union
import numpy as np
import pandas as pd 
import pandas_datareader.data as web
import FinanceDataReader as fdr 
import numpy_financial as num_finance 
from tabulate import tabulate
from dataclasses import replace
from jinja2 import Template 
from datetime import datetime 
import os 
from hdf5_control import HDF5StoreManager
import warnings 
from stats_utils import StatisticalUtils
from charts_utils import VisualUtils
from config_control import DDMConfig


class DividendAnalysis:
    
    def __init__(self, ticker: str, dividend_path: str, price_path: Optional[str] = None,
                 auto_init: bool = True, data_source: str = 'hdf5'):
        self.ticker = ticker
        self.dividend_path = dividend_path
        self.price_path = price_path
        self.data_source = data_source
        self._dividend = None
        self._price = None
        self._yearly_dividend = None
        self._treasury_rate = None
        self._is_updated = False # last_dividend updated flag
        self.user_growth = None
        self.cache = {} # cache dict for calculation result
        self.stats = StatisticalUtils()
        self.charts = VisualUtils()

        # Resolve template and metric description paths to same directory as this script
        base_dir = os.path.dirname(os.path.abspath(__file__))
        self.template_path = os.path.join(base_dir, 'base_template.html')
        self.metric_description_path = os.path.join(base_dir, 'metric_descriptions.txt')

        # Set Currency symbol
        self.currency_symbol = "₩" if self.classify_market() == "KR" else "$"
        self.currency_unit = "KRW" if self.classify_market() == "KR" else "USD"
        self.charts._config = {**self.charts._config, 'currency_symbol': self.currency_symbol, 'currency_unit': self.currency_unit}

        # Initiate User Prompt (only in interactive mode)
        if auto_init:
            self.run_user_prompt()

    @property 
    def dividend(self) -> pd.DataFrame:
        """Lazy loader for dividend data"""
        if self._dividend is None:
            self._load_data_once()
        return self._dividend

    @property 
    def price(self) -> pd.DataFrame:
        """Lazy loader for price data"""
        if self._price is None:
            self._load_data_once()
        return self._price

    @property 
    def yearly_dividend(self) -> pd.DataFrame:
        """Lazy loader for yearly dividend data"""
        if self._yearly_dividend is None:
            self._yearly_dividend = self.get_yearly_dividends(display_option=False)
        return self._yearly_dividend

    @property 
    def treasury_rate(self) -> pd.DataFrame:
        """Lazy loader for 10yr treasury rate data"""
        if self._treasury_rate is None:
            start = self.price.index.min()
            end = self.price.index.max()
            self._treasury_rate = web.DataReader('DGS10', 'fred', start, end)
            self._treasury_rate.index.name = 'date'
        return self._treasury_rate

    # --- Preparing Data For Analysis --- #
    def _load_data_once(self):
        """Utility for price, dividend data loading"""
        if self._dividend is None or self._price is None:
            if self.data_source == 'yfinance':
                self._load_from_yfinance()
            else:
                self._dividend, self._price = self.get_data()

    def _load_from_yfinance(self):
        """Load dividend and price data from yfinance (with HDF5 fallback if yfinance has no dividends)."""
        from yahoo_finance import fetch_yfinance_data, fetch_dividend_from_hdf5

        dividend_df, price_df = fetch_yfinance_data(self.ticker)

        if dividend_df is None:
            # yfinance returned no dividends — try HDF5 fallback
            try:
                dividend_df = fetch_dividend_from_hdf5(self.ticker, self.dividend_path)
            except Exception:
                raise ValueError(f"No dividend data available for '{self.ticker}'. This stock may not pay dividends.")

        self._dividend = dividend_df
        self._price = price_df

    def init_for_api(self, method: str = 'pass', manual_value: Optional[float] = None,
                     n_years: int = 5, growth_rate: Optional[float] = None):
        """
        Non-interactive initialization for API usage.
        Replaces run_user_prompt() without requiring input() calls.
        """
        self._update_latest_dividend_sum(method=method, manual_value=manual_value, n_years=n_years)
        if growth_rate is not None:
            self.user_growth = growth_rate

    def get_data(self) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """Get, Preprocess Price & Dividend Data for analysis"""
        stock_country = "KR" if self.currency_unit == 'KRW' else "US"
        try: 
            div_table = HDF5StoreManager(self.dividend_path).read(f'{stock_country}/dividends_0430')
            ticker_dividend = div_table.loc[self.ticker] # Database has to be in (ticker, date) multindex structure
            if not self.price_path:
                if stock_country == 'KR':
                    price_ticker = self.ticker.replace('.KS', '').replace('.KQ', '') # FinanceDataReader don't use .KS, .KQ for Korean Stocks
                else:
                    price_ticker = self.ticker
                ticker_price = fdr.DataReader(price_ticker)
                ticker_price = ticker_price[['Close']]
                ticker_price.index.name = 'date' 
                
            else:
                price_table = HDF5StoreManager(self.price_path).read('stocks/US')
                ticker_price = price_table.loc[self.ticker]
                if 'close' in ticker_price.columns:
                    ticker_price = ticker_price.rename(columns={'close' : 'Close'})
                ticker_price = ticker_price[['Close']]
                
            # Change index type and sort index 
            ticker_dividend.index = pd.to_datetime(ticker_dividend.index)
            ticker_dividend = ticker_dividend.sort_index()
            ticker_price.index = pd.to_datetime(ticker_price.index)
            ticker_price = ticker_price.sort_index()
            
            return ticker_dividend, ticker_price
    
        except Exception as e:
            print(f"❌ Data for ticker '{self.ticker}' not found.")
            raise ValueError(f"⚠️ '{self.ticker}'의 가격 또는 배당 데이터가 비어있습니다.")

    def get_yearly_dividends(self, display_option=True) -> pd.DataFrame:
        """Create Yearly Dividends Table"""
        # Use vectorized calculation 
        yearly_df = self.dividend.groupby(self.dividend.index.year).agg({
            'dividend': ['sum', 'count']
        })
        yearly_df.columns = ['dividend sum', 'dividend count']
        
        full_years = pd.Index(range(yearly_df.index.min(), yearly_df.index.max() + 1))
        
        missing_years = full_years.difference(yearly_df.index)
        
        if not missing_years.empty:
            print(f"ℹ️ 누락된 연도 발견: {missing_years.tolist()} → 0으로 채웁니다.")
            filler = pd.DataFrame({
                'dividend sum': 0.0,
                'dividend count': 0
            }, index=missing_years)
            yearly_df = pd.concat([yearly_df, filler]).sort_index()
            
        yearly_df.index.name = 'year' # When filling in missing years, index name disappears.. have to set name again 
            
        if display_option:
            print("✅ 연간 배당금 지급 현황")
            print(tabulate(yearly_df, headers='keys', tablefmt='psql'))

        return yearly_df

    # --- User Prompts --- # 
    def run_user_prompt(self):
        print("\n✅ 연간 배당금 지급 현황")
        print(tabulate(self.yearly_dividend, headers='keys', tablefmt='psql'))
        try:
            # 1. Check and update latest dividend 
            self._handle_dividend_prompt()

            # 2. Choose growth estimates 
            if self._is_updated: 
                print("\n📈 배당 성장률 추정치 요약")
                self.summarize_growth_estimates(display_option=True)
                self.user_growth = self._prompt_with_validation("\n🎯 연간 성장률 입력 (예: 0.05): ", value_type=float, allow_empty=False)

            # 3. Set DDM variables and create tearsheet 
            if self.user_growth: 
                run_tearsheet = input("\n📊 DDM 모델 생성과 Tearsheet 생성을 진행할까요? (y/n): ").strip().lower()
                if run_tearsheet in ['y', 'yes']:
                    config = self._handle_config_prompt()
                    print("\n📄 Tearsheet 생성 중...")
                    self._create_tearsheet(save_file=True, ddm_config=config)
                    
        except Exception as e:
            print(f"⚠️ 배당 입력 처리 중 오류 발생: {e}")
          
    def _prompt_with_validation(self, prompt_text, default=None, value_type=str, allow_empty=True, choices=None, case_sensitive=False): 
        """
        Validate user input and return only valid values according to provided rules.
    
        Args:
            prompt_text (str): Prompt message to display to the user
            default: Default value if input is empty and allow_empty is True
            value_type: Type to convert input into (e.g., str, int, float)
            allow_empty (bool): Whether empty input is allowed
            choices (list): List of acceptable values
            case_sensitive (bool): Whether value comparison should be case-sensitive
    
        Returns:
            Validated user input
        """
        while True:
            user_input = input(prompt_text).strip()
            if not user_input:
                if allow_empty:
                    return default
                print("⚠️ 값을 입력해야 합니다.")
                continue
            try:
                value = value_type(user_input)
            except ValueError:
                print(f"⚠️ {value_type.__name__} 타입으로 입력해주세요.")
                continue

            if choices:
                compare_value = value if case_sensitive else str(value).lower()
                valid_choices = [c if case_sensitive else str(c).lower() for c in choices]
                if compare_value not in valid_choices:
                    print(f"⚠️ 허용된 값 중 하나를 입력해주세요: {choices}")
                    continue

            return value

    def _handle_dividend_prompt(self):
        """Prompt for Dividend Update"""
        latest_year = self.yearly_dividend.index[-1]
        print("\n📥 배당 총액을 업데이트할 방법을 선택하세요:")
        print("1. 수동 입력 (manual)")
        print("2. 최근 N년 평균으로 추정 (average)")
        print("3. 직전 연도 복사 (latest)")
        print("4. 업데이트 생략 (pass)")
        method_map = {'1': 'manual', '2': 'average', '3': 'latest', '4': 'pass'}

        user_input = self._prompt_with_validation(
            "→ 방법 번호 또는 키워드 입력 (예: 1 또는 manual): ",
            choices=list(method_map.values()) + list(method_map.keys()),
            case_sensitive=False
        ).lower()
        method = method_map.get(user_input, user_input)

        if method == 'manual':
            manual_value = self._prompt_with_validation(f"{latest_year}년 배당 총액을 입력하세요 (예: 1.24): ", value_type=float, allow_empty=False)
            self._update_latest_dividend_sum(method='manual', manual_value=manual_value)
        elif method == 'average':
            n_years = self._prompt_with_validation("최근 몇 년 평균으로 추정할까요? (기본값: 5): ", default=5, value_type=int)
            self._update_latest_dividend_sum(method='average', n_years=n_years)
        elif method == 'latest':
            self._update_latest_dividend_sum(method='latest')
        elif method == 'pass':
            self._update_latest_dividend_sum(method='pass')

    def _handle_config_prompt(self, from_repeat_prompt: bool = False) -> DDMConfig:
        """
        Prompt the user for DDM configuration inputs.

        Args:
            from_repeat_prompt (bool): Whether the function is being called in a repeat testing context.
                If True and a previously entered growth rate exists, the user will be asked whether to reuse it.

        Returns:
            DDMConfig: The fully populated configuration object.
        """
        config = DDMConfig()
        config.years = self._prompt_with_validation("예측할 연도 수 설정 (기본값: 10): ", default=10, value_type=int)
        config.g_strategy = self._prompt_with_validation("성장률 스케쥴 방식 (fixed, two_stage, three_stage, custom_list) (기본값: fixed): ", default='fixed', choices=['fixed', 'two_stage', 'three_stage', 'custom_list'], case_sensitive=False)

        if self.user_growth is not None and from_repeat_prompt:
            use_existing = input(f"💡 Previously entered growth rate is {self.user_growth:.2%}. Use this value? (y/n): ").strip().lower()
            if use_existing in ['y', 'yes']:
                config.g = self.user_growth
            else:
                config.g = self._prompt_with_validation("Enter new growth rate (e.g., 0.05): ", value_type=float, allow_empty=False)
        else:
            config.g = self.user_growth if self.user_growth is not None else self._prompt_with_validation("Enter growth rate (e.g., 0.05): ", value_type=float, allow_empty=False)
        
        if config.g_strategy == 'two_stage':
            config.switch_year1 = self._prompt_with_validation("첫 전환 연도 (기본 3): ", default=3, value_type=int)
            config.scale_g2 = self._prompt_with_validation("2단계 성장률 배율 (기본 0.6): ", default=0.6, value_type=float)
        elif config.g_strategy == 'three_stage':
            config.switch_year1 = self._prompt_with_validation("첫 전환 연도 (기본 3): ", default=3, value_type=int)
            config.switch_year2 = self._prompt_with_validation("두 번째 전환 연도 (기본 7): ", default=7, value_type=int)
            config.scale_g2 = self._prompt_with_validation("2단계 성장률 배율 (기본 0.6): ", default=0.6, value_type=float)
            config.scale_g3 = self._prompt_with_validation("3단계 성장률 배율 (기본 0.3): ", default=0.3, value_type=float)
        elif config.g_strategy == 'custom_list':
            while True:
                try:
                    raw_input_ = input("사용자 지정 성장률을 입력하세요 (쉼표 구분): ").strip()
                    config.custom_growths = [float(x) for x in raw_input_.split(',') if x.strip()]
                    if len(config.custom_growths) != config.years:
                        print(f"⚠️ 성장률 리스트는 {config.years}개여야 합니다.")
                        continue
                    break
                except ValueError:
                    print("⚠️ 숫자(실수)를 쉼표로 구분하여 입력해주세요.")

        config.cost_discount_rate = self._prompt_with_validation("매각 비용 비율 (기본 0): ", default=0, value_type=float)
        config.demand_return = self._prompt_with_validation("요구 수익률 (기본 0.05): ", default=0.05, value_type=float)
        return config

    # --- Analysis Functions(User Functions) --- #
    def summarize_growth_estimates(self, recent_n_years: int = 3, z_thresh: float = 2.0, iqr_thresh: float = 1.5, percentile_thresh: int = 5, display_option: bool = True) -> pd.DataFrame:
        """
        Summarize estimated dividend growth rates using various statistical methods.
    
        Args:
            recent_n_years (int): Number of recent years to use for averaging
            z_thresh (float): Z-score threshold for outlier removal
            iqr_thresh (float): IQR multiplier for outlier removal
            percentile_thresh (int): Percentile threshold for trimming extremes
            display_option (bool): Whether to print the resulting table
    
        Returns:
            pd.DataFrame: Growth summary including growth rate, stability index, and outlier count
        """
        cache_key = f"growth_summary_{recent_n_years}_{z_thresh}_{iqr_thresh}_{percentile_thresh}"
        if cache_key in self.cache:
            return self.cache[cache_key]
        
        if not self._is_updated:
            raise ValueError("⚠️ 배당 데이터가 업데이트되지 않았습니다. 먼저 update_latest_dividend_sum()을 실행하세요.")

        df = self.yearly_dividend
        if len(df) < 2:
            print("⚠️ 배당금 데이터가 부족합니다.")
            return pd.DataFrame()
  
        growth_series = df['growth rate'].replace([np.inf, -np.inf], np.nan).dropna() # exclude inf, nan values for statistics calculation 
        if growth_series.empty:
            print("⚠️ 성장률 데이터가 없습니다.")
            return pd.DataFrame()
        
        results = [] 
      
        summary_methods = [
            {'label': '전체 평균', 'series': growth_series, 'use_median': False},
            {'label': '전체 중앙값', 'series': growth_series, 'use_median': True},
            {'label': f'최근 {recent_n_years}년 평균', 'series': growth_series.tail(recent_n_years), 'use_median': False},
            {'label': 'IQR 필터링 평균', 'series': growth_series, 'use_median': False, 'filter': ('iqr', iqr_thresh)},
            {'label': f'Z-Score ≤ {z_thresh} 평균', 'series': growth_series, 'use_median': False, 'filter': ('zscore', z_thresh)},
            {'label': f'Percentile({percentile_thresh}%) 필터링 평균', 'series': growth_series, 'use_median': False, 'filter': ('percentile', percentile_thresh)},
            {'label': '회귀 기반 성장률', 'series': df['dividend sum'], 'custom_func': lambda s: self.stats.compute_regression_growth(s).pct_change().mean()}
        ]

        for method in summary_methods:
            label = method['label']
            series = method['series']
            use_median = method.get('use_median', False)
            filter_cfg = method.get('filter', None)
            custom_func = method.get('custom_func', None)
            # If filter is present, apply and count outliers
            filtered_series = series
            outlier_count = '-'
            if filter_cfg is not None: # iqr, zscore, percentile filtered mean 
                filter_method, param = filter_cfg
                kwargs = {}
                if filter_method == 'zscore':
                    kwargs['z_threshold'] = param
                elif filter_method == 'iqr':
                    kwargs['iqr_threshold'] = param
                elif filter_method == 'percentile':
                    kwargs['percentile_threshold'] = param
                filtered_series = self.stats.remove_outliers(series, method=filter_method, **kwargs)
                self._validate_non_empty(filtered_series, label)
                outlier_count = self.stats.compute_outlier_count(original=series, filtered=filtered_series)
            # For recent N years, skip if not enough data
            if '최근' in label and len(series) < recent_n_years:
                continue
            # If custom_func exists, use it and skip stability index
            if custom_func is not None:
                try:
                    value = custom_func(series)
                except Exception as e:
                    value = np.nan
                results.append({
                    '구분': label,
                    '성장률(%)': f"{value*100:.2f}%" if value is not None and not np.isnan(value) else "-",
                    'Stability Index': '-',
                    '이상치 수': '-'
                })
            else:
                mean_or_median, stability = self.stats.cal_mean_and_stability(filtered_series, use_median=use_median)
                results.append({
                    '구분': label,
                    '성장률(%)': f"{mean_or_median*100:.2f}%",
                    'Stability Index': f"{stability:.2f}",
                    '이상치 수': outlier_count
                })

        summary_df = pd.DataFrame(results)
        if display_option:
            from tabulate import tabulate
            print(tabulate(summary_df, headers='keys', tablefmt='psql', showindex=False))

        self.cache[cache_key] = summary_df[['구분', '성장률(%)', 'Stability Index', '이상치 수']]
        return self.cache[cache_key]

    def analyze_consecutive_dividends(self, display_option: bool = True) -> Dict[str, int]:
        """
        Analyze consecutive years of dividend payments and dividend growth.

        Args:
            display_option (bool): If True, print a preview of the result.
    
        Returns:
            dict: Contains two values:
                - '연속 배당 횟수': Number of consecutive years with dividend payments.
                - '연속 배당 증가 횟수': Number of consecutive years with dividend growth.
        """
        cache_key = "consecutive_analysis"
        if cache_key in self.cache:
            return self.cache[cache_key]
        
        if not self._is_updated:
            raise ValueError("⚠️ 배당 데이터가 업데이트되지 않았습니다. 먼저 update_latest_dividend_sum()을 실행하세요.")

        # Make a copy for original data since this line manipulates the original data
        df = self.yearly_dividend.copy() 
        
        # Calculate consecutive dividend count 
        df['dividend paid'] = df['dividend sum'] > 0
        df['consecutive dividend count'] = (
            df['dividend paid']
            .groupby((df['dividend paid'] != df['dividend paid'].shift()).cumsum())
            .cumsum()
        )
        # Calculate Consecutive dividend growth 
        df['dividend growth'] = df['growth rate'] > 0
        df['consecutive growth'] = (
            df['dividend growth']
            .groupby((df['dividend growth'] != df['dividend growth'].shift()).cumsum())
            .cumsum()
        )

        latest_paid = df['consecutive dividend count'].iloc[-1]
        latest_growth = df['consecutive growth'].iloc[-1]
        
        result = {
            '연속 배당 횟수': int(latest_paid),
            '연속 배당 증가 횟수': int(latest_growth),
        }
        self.cache[cache_key] = result

        
        if display_option:
            print(f"📌 연속 배당 횟수: {int(latest_paid)}년")
            print(f"📌 연속 배당 증가 횟수: {int(latest_growth)}년")
            print(df[['dividend sum', 'growth rate', 'consecutive dividend count', 'consecutive growth']])

        return self.cache[cache_key]

    def detect_special_and_cut_by_amount(self,  drop_threshold: float = 0.0, spike_threshold_ratio: float = 2.0, display_option: bool = True) -> Dict[str, List[int]]:
        """
        Detect dividend cuts and special dividends based on absolute dividend values.
    
        Args:
            drop_threshold (float): Threshold below which a year is considered a dividend cut (default: 0.0).
            spike_threshold_ratio (float): Multiplier compared to the previous year to consider as a special dividend (default: 2.0).
            display_option (bool): Whether to print the detected years.
    
        Returns:
            dict: {
                'cut_dividend_years': List of years where dividends dropped to or below the threshold,
                'special_dividend_years': List of years where dividends spiked above the defined ratio
            }
        """
        cache_key = f"cut_special_{drop_threshold}_{spike_threshold_ratio}"
        if cache_key in self.cache:
            return self.cache[cache_key]
        
        if not self._is_updated:
            raise ValueError("⚠️ 배당 데이터가 업데이트되지 않았습니다. 먼저 update_latest_dividend_sum()을 실행하세요.")
        
        df = self.yearly_dividend['dividend sum']
        special_div_years = []
        cut_div_years = []

        for i in range(1, len(df)):
            prev, curr = df.iloc[i-1], df.iloc[i]
            year = df.index[i]

            if prev > 0 and curr <= drop_threshold:
                cut_div_years.append(year)
            elif prev > 0 and (curr / prev) >= spike_threshold_ratio:
                special_div_years.append(year)
                
        result = {
            'cut_dividend_years': cut_div_years,
            'special_dividend_years': special_div_years
        }
        self.cache[cache_key] = result

        if display_option:
            print(f"🔻 배당 컷 탐지 연도 (배당 → {drop_threshold} 이하): {cut_div_years}")
            print(f"🔺 특별 배당 탐지 연도 (전년 대비 {spike_threshold_ratio:.1f}배 이상): {special_div_years}")

        return self.cache[cache_key]

    def dividend_yield_generator(self, display_option=True) -> pd.DataFrame:
        """
        Generate daily dividend yield series by merging price and annual dividend data.
    
        Args:
            display_option (bool): If True, print a preview of the result.
    
        Returns:
            pd.DataFrame: A DataFrame containing date, close price, annual dividend sum, and dividend yield.
        """
        if not self._is_updated:
            raise ValueError("⚠️ Dividend data has not been updated. Please run update_latest_dividend_sum() first.")
        
        # Define cache key
        cache_key = "daily_yield_df"
        if cache_key in self.cache:
            return self.cache[cache_key]
        
        # Step 1: Copy annual dividend sums (copy is not strictly necessary as no mutation)
        yearly_dividend = self.yearly_dividend[['dividend sum']].reset_index()
        
        # Step 2: Add 'year' column to price data
        data_close = self.price.copy()  # Copy since we're modifying the raw price data
        data_close['year'] = data_close.index.year
        data_close = data_close.reset_index()
        
        # Step 3: Merge price and dividend data on 'year'
        merged_df = pd.merge(data_close, yearly_dividend, on='year', how='left')
        
        # Step 4: Fill missing dividend values using forward fill
        # (assumes future dividend payouts not yet known; use most recent available)
        merged_df['dividend sum'] = merged_df['dividend sum'].ffill()
        merged_df = merged_df.dropna()  # Drop any rows still missing after forward fill
        
        # Step 5: Calculate dividend yield
        merged_df['dividend yield'] = merged_df['dividend sum'] / merged_df['Close']
        
        result_df = merged_df[['date', 'Close', 'dividend sum', 'dividend yield']]
        
        if display_option:
            print("📈 Dividend Yield Data Preview:")
            print(result_df.head())
    
        self.cache[cache_key] = result_df
        return result_df

    def run_ddm_with_custom_config(self):
        """
        Prompt the user to enter DDM configuration, then run DDM calculation and print the results.

        Useful for testing different assumptions interactively without regenerating the full tearsheet.
        """
        print("\n🧩 사용자 정의 DDM 설정을 시작합니다.")
        config = self._handle_config_prompt(from_repeat_prompt=True)
        result = self._calc_ddm_projection(config)

        print("\n📘 사용자 정의 DDM 계산 결과:")
        print(f"- 적정 주가 (Fair Value): {result['sum_fcf']:.2f}")
        print(f"- 성장률 스케쥴: {[f'{g:.2%}' for g in result['growth_schedule']]}")
        print(f"- 예상 배당 흐름: {[f'{d:.2f}' for d in result['fcf']]}")

        return result 

    def make_custom_tearhseet(self):
        """
        Prompt the user to enter advanced configuration settings for growth estimates and DDM,
        then generate a new tearsheet with those parameters.
        """
        print("\n🧩 Generate a custom tearsheet with new parameters.")

        # Ask user whether to update DDM settings
        use_custom_ddm = input("📐 Would you like to enter a new DDM configuration? (y/n): ").strip().lower()
        if use_custom_ddm in ['y', 'yes']:
            ddm_config = self._handle_config_prompt(from_repeat_prompt=True)
        else:
            ddm_config = None

        # Generate the tearsheet with new config
        print("\n📄 Creating custom tearsheet...")
        self._create_tearsheet(save_file=True, ddm_config=ddm_config)
            
    # --- Utility Functions(Dividend Analysis Exclusive) --- #
    def _update_latest_dividend_sum(self, method: str = 'manual', manual_value: Optional[float] = None, n_years: int = 5):
        """
        Update the total dividend amount for the most recent year.
        
        This method is used only when the current year's dividend payment is ongoing (i.e., the year has begun 
        but not all dividend payments have been made). If the year's payments are complete or there's no data, 
        estimation is unnecessary.
    
        Args:
            method (str): Method to estimate the current year's dividend. Options: 'manual', 'average', 'latest', 'pass'.
            manual_value (Optional[float]): Manually provided dividend value (used only with 'manual' method).
            n_years (int): Number of recent years to average for estimation (used with 'average' method).
        """
        updated = self.yearly_dividend.copy()
        latest_year = updated.index[-1]

        if method == 'manual':
            updated.loc[latest_year, 'dividend sum'] = manual_value
            print(f"🛠️ 수동 입력값으로 {latest_year}년 배당 총액을 {manual_value:.2f} 로 업데이트했습니다.")

        elif method == 'average':
            target_years = updated.index[:-1][-n_years:]
            avg_div = updated.loc[target_years, 'dividend sum'].mean()
            updated.loc[latest_year, 'dividend sum'] = avg_div
            print(f"✅ 과거 {n_years}년 평균을 기반으로 {latest_year}년 배당 총액을 {avg_div:.2f} 로 설정했습니다.")

        elif method == 'latest':
            previous_year = updated.index[-2]
            previous_dividend = updated.loc[previous_year, 'dividend sum']
            updated.loc[latest_year, 'dividend sum'] = previous_dividend
            print(f"✅ 직전 연도({previous_year})의 배당 총액 {previous_dividend:.2f}를 {latest_year}년 배당 총액으로 설정했습니다.")

        elif method == 'pass': # if update is not needed
            pass

        self._is_updated = True # Set flag that most recent dividend is updated

        # After updating, compute growth rates immediately to use them later in the process
        updated['growth rate'] = self.stats.calculate_growth_rates(updated['dividend sum'])
        self._yearly_dividend = updated

    def _calc_ddm_projection(self, config: DDMConfig) -> Dict[str, Union[float, List[float]]]:
        """
        Run Dividend Discount Model (DDM) projection with configurable multi-stage growth.

        Args:
            config (DDMConfig): Configuration object defining growth strategy, discount rate, and other assumptions.

        Returns:
            dict: A dictionary containing:
                - 'sum_fcf': The fair value based on discounted dividends.
                - 'fcf': List of projected future dividends.
                - 'growth_schedule': List of applied growth rates for each year.
        """
        if not self._is_updated:
            raise ValueError("⚠️ 배당 데이터가 업데이트되지 않았습니다. 먼저 update_latest_dividend_sum()을 실행하세요.")

        config.validate()

        cache_key = (
            f"ddm_{config.g}_{config.g_strategy}_{config.years}_{config.switch_year1}_"
            f"{config.switch_year2}_{config.scale_g2}_{config.scale_g3}_"
            f"{config.cost_discount_rate}_{config.demand_return}"
        )

        if cache_key in self.cache:
            return self.cache[cache_key]

        # Create growth schedule array 
        if config.g_strategy == 'fixed':
            g_list = [config.g] * config.years
        elif config.g_strategy == 'two_stage':
            g1 = config.g
            g2 = config.g * config.scale_g2
            g_list = [g1] * config.switch_year1 + [g2] * (config.years - config.switch_year1)
        elif config.g_strategy == 'three_stage':
            g1 = config.g
            g2 = config.g * config.scale_g2
            g3 = config.g * config.scale_g3
            g_list = (
                [g1] * config.switch_year1 +
                [g2] * (config.switch_year2 - config.switch_year1) +
                [g3] * (config.years - config.switch_year2)
            )
        elif config.g_strategy == 'custom_list':
            if not config.custom_growths or len(config.custom_growths) != config.years:
                raise ValueError(f"custom_growths는 {config.years}개 성장률 리스트여야 합니다.")
            g_list = config.custom_growths

        # Calculate Future Dividends
        initial_dividend = self.yearly_dividend['dividend sum'].iloc[-1]
        growth_factors = np.cumprod(np.array([1 + g for g in g_list]))
        future_dividends = initial_dividend * growth_factors
        discount_factors = np.power(1 + config.demand_return, np.arange(1, config.years + 1))
        present_values = future_dividends / discount_factors
        terminal_value = float(self.price.iloc[-1, 0]) * (1 - config.cost_discount_rate)
        future_dividends[-1] += terminal_value
        present_values[-1] = future_dividends[-1] / discount_factors[-1]

        result = {
            'sum_fcf': sum(present_values),
            'fcf': future_dividends.tolist(),
            'growth_schedule': g_list,
        }
        self.cache[cache_key] = result
        return result

    def _create_tearsheet(self, save_file=True, ddm_config: Optional[DDMConfig] = None):
        """
        Generate the full dividend analysis tearsheet.

        Args:
            save_file (bool): Whether to save the resulting HTML file.
            ddm_config (Optional[DDMConfig]): Optional DDMConfig object for custom configuration.

        Returns:
            str: Rendered HTML content.
        """
        # 1. Prepare all data required for the tearsheet
        data = self._prepare_tearsheet_data(ddm_config=ddm_config)

        # 2. Generate all charts needed for the tearsheet visualization
        charts = self._create_tearsheet_charts(data)

        # 3. Generate summary metrics for display
        metrics = self._create_tearsheet_metrics(data)

        # 4. Render and optionally save the HTML template
        rendered_html = self._render_template(charts, metrics, save_file=save_file)

        if not save_file:
            return rendered_html 

    def _prepare_tearsheet_data(self, ddm_config: Optional[DDMConfig] = None):
        """
        Prepare all necessary data for the tearsheet.

        Returns:
            dict: Contains all calculated metrics, DDM results, yield stats, and IRR/NPV summaries.
        """
        data = {}
        config = ddm_config if ddm_config is not None else DDMConfig()
        config.validate()

        ## Prepare Data 
        # Summarize estimated dividend growth rates using default settings 
        data['growth_summarization'] = self.summarize_growth_estimates(display_option=False)

        # DDM projections: base, conservative, and very conservative scenarios
        data['ddm_results'] = self._calc_ddm_projection(config)
        data['ddm_results_lv1'] = self._calc_ddm_projection(replace(config, g=0))
        data['ddm_results_lv2'] = self._calc_ddm_projection(replace(config, g=0, cost_discount_rate=0.2))

        # Price & Dividend Yield Data
        data['daily_yield_df'] = self.dividend_yield_generator(display_option=False)
        data['current_price'] = float(data['daily_yield_df']['Close'].iloc[-1])
        data['current_yield'] = float(data['daily_yield_df']['dividend yield'].iloc[-1])
        data['avg_yield'] = data['daily_yield_df']['dividend yield'].mean()
        data['min_yield'] = data['daily_yield_df']['dividend yield'].min()
        data['median_yield'] = data['daily_yield_df']['dividend yield'].median()
        data['max_yield'] = data['daily_yield_df']['dividend yield'].max()
        data['yield_percentile'] = (data['daily_yield_df']['dividend yield'] < data['current_yield']).mean()
        data['yield_spread'] = data['current_yield'] - (self.treasury_rate['DGS10'].iloc[-1]/100)

        # Consecutive Dividend paid, growth count data 
        data['consecutive_dividend'] = self.analyze_consecutive_dividends(display_option=False)

        # Special Dividends, and Dividend cut data         
        data['special_and_cut'] = self.detect_special_and_cut_by_amount(display_option=False)

        # IRR Data for each scenario and npv value & demand return value 
        data['irr'] = self._calculate_irr(data['ddm_results']['fcf'], data['current_price'])
        data['irr_lv1'] = self._calculate_irr(data['ddm_results_lv1']['fcf'], data['current_price'])
        data['irr_lv2'] = self._calculate_irr(data['ddm_results_lv2']['fcf'], data['current_price'])
        data['npv'] = num_finance.npv(config.demand_return, data['ddm_results'].get('fcf'))
        data['demand_return'] = config.demand_return
        
        return data 

    def _create_tearsheet_charts(self, data):
        """
        Generate all charts required for the tearsheet visualization.

        Args:
            data (dict): Data dictionary prepared by _prepare_tearsheet_data.

        Returns:
            dict: Dictionary of chart HTML blocks.
        """
        charts = {}

        # Price vs. Fair Value: Shows price history, DDM fair value, and safety margin levels
        charts['Price & Dividend Combo Chart'] = VisualUtils.create_price_dividend_combo_chart(
            daily_yield_df=data['daily_yield_df'],
            fair_values={
                'Fair Value': data['ddm_results']['sum_fcf'],
                'Safety Margin Lv1': data['ddm_results_lv1']['sum_fcf'],
                'Safety Margin Lv2': data['ddm_results_lv2']['sum_fcf'],
            },
            strip_years=7
        )

        # Yield vs. Treasury: Compares historical dividend yield to the US 10-year Treasury rate
        charts['Dividend Yield vs 10Y Treasury'] = VisualUtils.create_yield_vs_riskfree_chart(
            daily_yield_df=data['daily_yield_df'],
            risk_free_series=self.treasury_rate['DGS10']
        )

        # Z-Score: Visualizes how current yield compares to its historical distribution (rolling z-score)
        rolling_yield_zscore = self.stats.calculate_moving_stats(
            data['daily_yield_df']['dividend yield'], window=252, min_periods=30
        ).get('moving_zscore')
        charts['Dividend Yield Z-Score (Rolling Mean)'] = VisualUtils.create_dividend_yield_zscore_charts(
            rolling_yield_zscore=rolling_yield_zscore
        )

        # Dividend Projection: Shows historical annual dividends and projected future dividends (DDM)
        charts['Yearly Dividend History & Projection'] = VisualUtils.create_dividend_history_chart(
            yearly_dividends=self.yearly_dividend,
            fcf=data['ddm_results']['fcf']
        )

        # Growth Projection: Shows annual dividend growth rates and projected growth schedule
        charts['Yearly Growth History & Projection'] = VisualUtils.create_growth_history_chart(
            yearly_dividens=self.yearly_dividend,
            growth_schedule=data['ddm_results']['growth_schedule']
        )

        # IRR Comparisons: Compares current price, DDM fair values, and IRR for each scenario
        charts['Price and IRR Comparison'] = VisualUtils.create_price_irr_chart(
            current_price=data['current_price'],
            fair_price=data['ddm_results']['sum_fcf'],
            safety_margin_1=data['ddm_results_lv1']['sum_fcf'],
            safety_margin_2=data['ddm_results_lv2']['sum_fcf'],
            irr=data['irr'],
            irr_lv1=data['irr_lv1'],
            irr_lv2=data['irr_lv2'],
            demand_return=data['demand_return']
        )

        return charts

    def _create_tearsheet_metrics(self, data):
        """
        Create the metric tables to be displayed in the tearsheet.

        Args:
            data (dict): Dictionary containing all precomputed values needed for display.

        Returns:
            dict: Dictionary mapping section names to their corresponding HTML tables.
        """
        metrics = {}
        descriptions = self._load_metric_descriptions()

        # Dividend-related metrics
        dividend_metrics = [
            ('Average Dividend Yield', f"{data['avg_yield']:.2%}"),
            ('Median Dividend Yield', f"{data['median_yield']:.2%}"),
            ('Maximum Dividend Yield', f"{data['max_yield']:.2%}"),
            ('Minimum Dividend Yield', f"{data['min_yield']:.2%}"),
            ('Current Dividend Yield', f"{data['current_yield']:.2%}"),
            ('Current Yield Percentile', f"{data['yield_percentile']:.2%}"),
            ('Yield Spread', f"{data['yield_spread']:.2%}"),
            ('Special Dividend Occurrences', f"{len(data['special_and_cut']['special_dividend_years'])} times"),
            ('Has Dividend Cut Occurred?', 'Yes' if data['special_and_cut']['cut_dividend_years'] else 'No'),
            ('Consecutive Dividends Paid', f"{data['consecutive_dividend']['연속 배당 횟수']} years"),
            ('Consecutive Dividend Growth', f"{data['consecutive_dividend']['연속 배당 증가 횟수']} years"),
        ]

        # Valuation-related metrics
        valuation_metrics = [
            ('Current Price', f"{self.currency_symbol}{data['current_price']:.2f}"),
            ('Fair Value (DDM)', f"{self.currency_symbol}{data['ddm_results']['sum_fcf']:.2f}"),
            ('Safety Margin L1', f"{self.currency_symbol}{data['ddm_results_lv1']['sum_fcf']:.2f}"),
            ('Safety Margin L2', f"{self.currency_symbol}{data['ddm_results_lv2']['sum_fcf']:.2f}"),
            ('Upside Potential', f"{((data['ddm_results']['sum_fcf'] / data['current_price']) - 1):.2%}"),
            ('NPV', f"{self.currency_symbol}{data['npv']:.2f}"),
            ('Expected IRR', f"{data['irr']:.2%}"),
            ('Required Return', f"{data['demand_return']:.2%}"),
        ]

        growth_summary_df = data.get('growth_summarization')

        metrics['Dividend Metrics'] = self._generate_metrics_table_with_tooltip(dividend_metrics, descriptions)
        metrics['Valuation Metrics'] = self._generate_metrics_table_with_tooltip(valuation_metrics, descriptions)
        metrics['Growth Summary'] = growth_summary_df.to_html(index=False, escape=False)
        return metrics

    def _render_template(self, charts, metrics, save_file=True):
        """
        Render the HTML tearsheet using the Jinja2 template and optionally save it.

        Args:
            charts (dict): Dictionary of chart HTML blocks.
            metrics (dict): Dictionary of metrics HTML blocks.
            save_file (bool): Whether to save the rendered HTML to file.

        Returns:
            str or None: The rendered HTML string or None if rendering fails.
        """
        current_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        base_dir = os.path.dirname(os.path.abspath(__file__))
        save_path = os.path.join(base_dir, f'{self.ticker}_{current_date}.html')
        try:
            # Check if the template file exists
            if not os.path.exists(self.template_path):
                raise FileNotFoundError(f"Template file not found: {self.template_path}")

            # Read the template content
            with open(self.template_path, 'r', encoding='utf-8') as f:
                template_content = f.read()
                template = Template(template_content)
                rendered_html = template.render(
                    ticker=self.ticker,
                    current_date=current_date,
                    charts=charts,
                    metrics=metrics,
                )

                if save_file:
                    with open(save_path, 'w', encoding='utf-8') as f:
                        f.write(rendered_html)
                    print(f"✅ Tearsheet saved to: {save_path}")

                return rendered_html
        except Exception as e:
            print(f"⚠️ Error occurred while rendering the template: {e}")
            return None
    
    # --- Utility Functions(Possible for other classes) --- #
    def classify_market(self) -> str: 
        """Check ticker and define region"""
        return 'KR' if self.ticker.endswith(('.KS', '.KQ')) else 'US'
    
    def _validate_non_empty(self, series: pd.Series, label: str): 
        """Check If series is empty """
        if series.empty:
            raise ValueError(f"{label} 필터링 후 데이터가 없습니다.")

    def _calculate_irr(self, cash_flows, current_price):
        """
        Calculate internal rate of return (IRR) based on projected cash flows and initial investment.

        Args:
            cash_flows (list): List of projected future dividend flows.
            current_price (float): Current stock price as the initial investment.

        Returns:
            float: Estimated IRR value.
        """
        try:
            # Add negative initial investment to the front of the cash flow list
            flows = [-current_price] + cash_flows
            return num_finance.irr(flows)
        except Exception:
            # If IRR fails, return a rough estimate using average growth approximation
            return (sum(cash_flows) / current_price) ** (1 / len(cash_flows)) - 1

    def _load_metric_descriptions(self) -> Dict[str, str]:
        """
        Load metric descriptions from a text file.

        Each line in the file should be formatted as "Metric : Description".

        Returns:
            dict: Dictionary mapping metric names to their descriptions.
        """
        try:
            with open(self.metric_description_path, 'r', encoding='utf-8') as f:
                descriptions = {}
                for line in f:
                    if ':' in line:
                        key, value = line.strip().split(':', 1)
                        descriptions[key.strip()] = value.strip()
                return descriptions
        except FileNotFoundError:
            print("⚠️ Metric description file not found.")
            return {}

    def _generate_metrics_table_with_tooltip(self, rows, descriptions):
        """
        Generate an HTML table with optional tooltips for each metric.

        Args:
            rows (list): A list of tuples in the form (label, value).
            descriptions (dict): A dictionary mapping metric labels to tooltip descriptions.

        Returns:
            str: HTML string representing the table with tooltips where applicable.
        """
        html_rows = []
        for label, value in rows:
            desc = descriptions.get(label)
            if desc:
                html_label = f'<span class="tooltip" data-tooltip="{desc}">{label}</span>'
            else:
                html_label = label
            html_rows.append(f"<tr><td>{html_label}</td><td>{value}</td></tr>")
        return "<table>\n" + "\n".join(html_rows) + "\n</table>"


if __name__ == "__main__":
    ticker = 'MSFT'
    dividend_path = '/Users/soonjaekim/Desktop/SGR/HD5/dividend-analysis/dividends.h5'
    test = DividendAnalysis(ticker, dividend_path)
    