from typing import Tuple
import numpy as np
import pandas as pd
from scipy.stats import zscore

class StatisticalUtils:
    """
    Statistical Utilities Module
    ---------------------------
    This module provides various statistical tools for financial and time series analysis, including:

    - Outlier detection and removal using Z-Score, IQR, and Percentile methods.
    - Series normalization methods: Z-Score, Min-Max scaling, and logarithmic transformation.
    - Calculation of rolling (moving) statistics such as moving average and moving standard deviation.
    - Growth rate calculations using percent change and log differences.
    - Summary statistics including mean and stability index.
    - Outlier count computations.
    - Regression-based growth estimation for time-indexed series.

    Guidance:
    - Use Z-Score outlier detection for normally distributed data; typical thresholds are 2 or 3.
    - IQR-based outlier detection is robust to non-normal distributions.
    - Percentile-based methods are useful for detecting extreme values.
    - Choose normalization based on data distribution and analysis goals.
    - Moving averages help identify trends and reduce short-term volatility.
    """
    @staticmethod
    def remove_outliers(series, method='zscore', z_threshold=2.0, iqr_threshold=1.5, percentile_threshold=5.0):
        """
        Remove outliers from a data series using the specified method.

        Args:
            series (pd.Series): Input series.
            method (str): Outlier detection method: 'zscore', 'iqr', or 'percentile'.
            z_threshold (float): Z-Score threshold for outlier removal.
            iqr_threshold (float): IQR multiplier for outlier removal.
            percentile_threshold (float): Percentile threshold (e.g., 5 for 5%) for outlier removal.

        Returns:
            pd.Series: Series with outliers removed.
        """
        if method == 'zscore':
            z_scores = zscore(series.dropna())
            mask = np.abs(z_scores) <= z_threshold
            return series[mask]
        elif method == 'iqr':
            q1, q3 = series.quantile([0.25, 0.75])
            iqr = q3 - q1
            lower_bound = q1 - iqr_threshold * iqr
            upper_bound = q3 + iqr_threshold * iqr
            return series[(series >= lower_bound) & (series <= upper_bound)]
        elif method == 'percentile':
            lower = series.quantile(percentile_threshold / 100)
            upper = series.quantile(1 - percentile_threshold / 100)
            return series[(series >= lower) & (series <= upper)]
        return series

    @staticmethod
    def normalize_series(series, method='zscore'):
        """
        Normalize a series using the specified method.

        Args:
            series (pd.Series): Series to normalize.
            method (str): Normalization method: 'zscore', 'minmax', or 'log'.

        Returns:
            pd.Series: Normalized series.
        """
        if method == 'zscore':
            return (series - series.mean()) / series.std()
        elif method == 'minmax':
            return (series - series.min()) / (series.max() - series.min())
        elif method == 'log':
            return np.log1p(series)
        return series

    @staticmethod
    def calculate_moving_stats(series, window=252, min_periods=30):
        """
        Calculate moving average, moving standard deviation, and moving Z-Score for a series.

        Rolling statistics are preferred over full-period statistics to better reflect recent trends and local volatility.

        Args:
            series (pd.Series): Input series.
            window (int): Rolling window size.
            min_periods (int): Minimum number of observations in window required to have a value.

        Returns:
            dict: Dictionary with 'moving_avg', 'moving_std', and 'moving_zscore' as keys.
        """
        moving_avg = series.rolling(window=window, min_periods=min_periods).mean()
        moving_std = series.rolling(window=window, min_periods=min_periods).std()
        moving_zscore = (series - moving_avg) / moving_std
        return {
            'moving_avg': moving_avg,
            'moving_std': moving_std,
            'moving_zscore': moving_zscore,
        }

    @staticmethod
    def calculate_growth_rates(series, periods=1, method='pct_change'):
        """
        Calculate growth rates for a series.

        Args:
            series (pd.Series): Input series.
            periods (int): Number of periods over which to calculate growth.
            method (str): Method for growth calculation: 'pct_change' or 'log_diff'.

        Returns:
            pd.Series: Series of growth rates.
        """
        if method == 'pct_change':
            return series.pct_change(periods=periods)
        elif method == 'log_diff':
            return np.log(series / series.shift(periods))
        return series.pct_change(periods=periods)

    @staticmethod
    def cal_mean_and_stability(series: pd.Series, use_median: bool = False) -> Tuple[float, float]:
        """
        Compute the central value (mean or median) and stability index (standard deviation divided by absolute center) for a series.

        Args:
            series (pd.Series): Input series.
            use_median (bool, optional): If True, use the median instead of the mean for the center and stability calculation. Defaults to False.

        Returns:
            Tuple[float, float]: (center, stability index)
        """
        center = series.median() if use_median else series.mean()
        stability = series.std() / abs(center) if center != 0 else 0
        return center, stability

    @staticmethod
    def compute_outlier_count(original: pd.Series, filtered: pd.Series) -> int:
        """
        Count the number of outliers removed from the original series.

        Args:
            original (pd.Series): Original series.
            filtered (pd.Series): Series after outlier removal.

        Returns:
            int: Number of outliers removed.
        """
        return len(original) - len(filtered)

    @staticmethod
    def compute_regression_growth(series: pd.Series) -> pd.Series:
        """
        Estimate regression-based growth from a time-indexed series.
        The index must be numeric (e.g., years) or convertible to float.

        Args:
            series (pd.Series): Series with a numeric index and strictly positive values.

        Returns:
            pd.Series: Fitted values based on exponential regression model.
        """
        # Step 1: Remove non-positive values (log is undefined for zero/negative)
        series = series[series > 0].copy()

        # Step 2: Ensure there is enough data for regression
        if series.shape[0] < 2:
            raise ValueError("Insufficient data for regression-based growth.")

        # Step 3: Convert index to float (time dimension)
        time_index = series.index.astype(float)

        # Step 4: Take log of the values to linearize exponential growth
        log_values = np.log(series.values)

        # Step 5: Fit linear regression: log(y) = a * t + b
        coef = np.polyfit(time_index, log_values, deg=1)

        # Step 6: Predict log values using the regression coefficients
        predicted_log = np.polyval(coef, time_index)

        # Step 7: Transform predicted log values back to original scale
        fitted_values = np.exp(predicted_log)

        # Step 8: Return fitted exponential curve as Series
        return pd.Series(fitted_values, index=series.index, name='regression_growth_fit')
