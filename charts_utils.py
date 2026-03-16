import pandas as pd 
import plotly.graph_objects as go 
import plotly.subplots as sp 
import plotly.io as pio
from typing import Dict 

class VisualUtils:
    """
    Utility class for generating standardized visualizations with consistent styling.
    Supports dividend and valuation analysis visuals.
    """
    # Class-level shared configuration
    _config = {
        'colors' : {
            'price' : 'blue',
            'dividend_yield' : 'red',
            'Fair Value' : 'green',
            'Safety Margin Lv1' : 'orange',
            'Safety Margin Lv2' : 'purple',
        },
        'currency_symbol': '$', # Default symbol is USD; dynamically updated based on user input from dividend_analysis
        'currency_unit': 'USD',
        'layout' : {
            'template' : 'plotly_white',
            'font' : {'family' : 'Arial', 'size' : 12},
            'legend' : dict(orientation = 'h', yanchor = 'bottom', y = 1.02, xanchor = 'right', x = 1)
        }
    }
    
    
    @classmethod
    def create_price_dividend_combo_chart(cls, daily_yield_df: pd.DataFrame, fair_values: Dict[str, float], strip_years: int=7) -> str:
        """
        Create a combo chart showing price and dividend yield trends.

        Args:
            daily_yield_df (pd.DataFrame): DataFrame containing 'date', 'Close', and 'dividend yield' columns.
            fair_values (dict): Dictionary of fair value lines to draw. Example: {'Fair Value': 100, 'Safety Margin Lv1': 90}
            strip_years (int): Number of most recent years to include in the chart.

        Returns:
            str: HTML string of the Plotly chart.
        """
        # Filter to recent years to improve visual clarity
        end_date = daily_yield_df['date'].max()
        start_date = end_date - pd.DateOffset(years=strip_years)
        df = daily_yield_df[daily_yield_df['date'] >= start_date]

        # Initialize subplot with dual y-axes
        fig = sp.make_subplots(specs=[[{"secondary_y": True}]])

        # Add price trace
        price_hovertemplate = f"%{{x|%Y-%m-%d}}<br>{cls._config['currency_symbol']}%{{y:.2f}}<extra></extra>"
        fig.add_trace(
            go.Scatter(
                x=df['date'], y=df['Close'], name='Price',
                line=dict(color=cls._config['colors']['price']),
                hovertemplate=price_hovertemplate
            ),
            secondary_y=False
        )

        # Add dividend yield trace
        dividend_hovertemplate = "%{x|%Y-%m-%d}<br>%{y:.2f}%<extra></extra>"
        fig.add_trace(
            go.Scatter(
                x=df['date'], y=df['dividend yield'] * 100, name='Dividend Yield',
                line=dict(color=cls._config['colors']['dividend_yield'], width=1),
                hovertemplate=dividend_hovertemplate
            ),
            secondary_y=True
        )

        # Add fair value reference lines
        for label, value in fair_values.items():
            fig.add_trace(
                go.Scatter(
                    x=[df['date'].min(), df['date'].max()],
                    y=[value, value],
                    name=f'{label}: {cls._config["currency_symbol"]}{value:.2f}',
                    line=dict(
                        color=cls._config['colors'][label],
                        width=2,
                        dash='dash' if 'Safety' in label else 'solid'
                    ),
                    hovertemplate=f"{cls._config['currency_symbol']}%{{y:.2f}}<extra></extra>"
                ),
                secondary_y=False
            )

        # Configure layout and axes
        fig.update_layout(
            xaxis_title="Date",
            **cls._config['layout'],
        )
        fig.update_yaxes(
            title_text=f"Price ({cls._config['currency_symbol']})",
            secondary_y=False,
            tickprefix=cls._config['currency_symbol']
        )
        fig.update_yaxes(title_text="Dividend Yield (%)", secondary_y=True, ticksuffix="%")

        return pio.to_html(fig, full_html=False)
    

    @classmethod
    def create_yield_vs_riskfree_chart(cls, daily_yield_df: pd.DataFrame, risk_free_series: pd.Series) -> str:
        """
        Create a line chart comparing dividend yield with the 10-year Treasury yield.

        Args:
            daily_yield_df (pd.DataFrame): DataFrame containing 'date' and 'dividend yield' columns.
            risk_free_series (pd.Series): Series indexed by date with 10-year Treasury yields.

        Returns:
            str: HTML string of the Plotly chart.
        """
        # Merge dividend yield data with risk-free yield series 
        df = daily_yield_df.merge(risk_free_series.rename("Risk-Free Yield"), left_on="date", right_index=True, how="left")
        df = df.dropna(subset=["Risk-Free Yield"])
        end_date = df['date'].max()
        start_date = end_date - pd.DateOffset(years=7)
        df = df[df['date'] >= start_date]

        dividend_hovertemplate = "%{x|%Y-%m-%d}<br>%{y:.2f}%<extra></extra>"
        fig = go.Figure()
        fig.add_trace(
            go.Scatter(
                x=df["date"], y=df["dividend yield"] * 100,
                name="Dividend Yield",
                line=dict(color=cls._config["colors"]["dividend_yield"]),
                hovertemplate=dividend_hovertemplate
            )
        )
        fig.add_trace(
            go.Scatter(
                x=df["date"], y=df["Risk-Free Yield"],
                name="10Y Treasury Yield",
                line=dict(color="gray", dash="dot"),
                hovertemplate=dividend_hovertemplate
            )
        )

        fig.update_layout(
            xaxis_title="Date",
            yaxis_title="Yield (%)",
            height=400,
            **cls._config["layout"]
        )

        return pio.to_html(fig, full_html=False)
        
    
    @classmethod 
    def create_dividend_yield_zscore_charts(cls, rolling_yield_zscore: pd.Series) -> str:
        """
        Generate a Z-Score chart for dividend yield.

        Args:
            rolling_yield_zscore (pd.Series): Series indexed by date representing rolling Z-Scores of dividend yield.

        Returns:
            str: HTML string of the Plotly chart.
        """
        fig = go.Figure()
        
        fig.add_trace(
            go.Scatter(
                x=rolling_yield_zscore.index, 
                y=rolling_yield_zscore.values,
                name='Z-Score (Dividend Yield)',
                line=dict(color='purple'),
                hovertemplate="%{x|%Y-%m-%d}<br>%{y:.2f}σ<extra></extra>",
                opacity=0.7
            )
        )
        
        # Add mean and standard deviation lines without legend entries
        fig.add_hline(y=0, line=dict(dash='dash', color='gray'))
        fig.add_hline(y=2, line=dict(dash='dot', color='green'))
        fig.add_hline(y=-2, line=dict(dash='dot', color='red'))
        
        fig.update_layout(
            xaxis_title="Date",
            yaxis_title="Z-Score",
            height=400,
            **cls._config['layout'],
        )
        
        return pio.to_html(fig, full_html=False)
    
    @classmethod 
    def create_dividend_history_chart(cls, yearly_dividends, fcf: list):
        """
        Create a chart showing historical dividends and projected future dividends.

        Args:
            yearly_dividends (pd.DataFrame): DataFrame indexed by year with a 'dividend sum' column.
            fcf (list): List of projected future dividends (excluding terminal value).
        
        Returns:
            str: HTML string of the Plotly chart.
        """
        years = yearly_dividends.index.tolist() 
        dividends_history = yearly_dividends['dividend sum'].tolist() 
        
        future_dividends = fcf[:-1]  # Exclude terminal value for pure dividend projection
        future_years = [years[-1] + i + 1 for i in range(len(future_dividends))]
        
        fig = go.Figure() 
        
        fig.add_trace(
            go.Bar(
                x=years,
                y=dividends_history,
                name='Historical Dividends',
                marker_color='blue',
                hovertemplate="%{x}<br>%{y:.2f}<extra></extra>",
                opacity=0.7,
            )
        )
        
        fig.add_trace(
            go.Bar(
                x=future_years,
                y=future_dividends,
                name='Projected Dividends',
                marker_color='green',
                hovertemplate="%{x}<br>%{y:.2f}<extra></extra>",
                opacity=0.7,
            )
        )
        
        fig.update_layout(
            xaxis_title="Year",
            yaxis_title=f"Dividends ({cls._config['currency_symbol']})",
            barmode='group',
            **cls._config['layout'],
        )
        
        return pio.to_html(fig, full_html=False) 
    
    @classmethod
    def create_growth_history_chart(cls, yearly_dividens: pd.DataFrame, growth_schedule: list):
        """
        Create a chart showing historical and projected dividend growth rates.

        Args:
            yearly_dividens (pd.DataFrame): DataFrame indexed by year with a 'growth rate' column.
            growth_schedule (list): List of projected future dividend growth rates.

        Returns:
            str: HTML string of the Plotly chart.
        """
        years = yearly_dividens.index.tolist() 
        growth_rates = yearly_dividens['growth rate'].tolist()
        
        future_growth_rates = growth_schedule
        future_years = [years[-1] + i + 1 for i in range(len(future_growth_rates))]
        
        fig = go.Figure() 
        
        fig.add_trace(
            go.Bar(
                x=years[1:],  # Exclude first year as it has no growth rate
                y=[g * 100 for g in growth_rates[1:]],
                name='Historical Growth Rate',
                marker_color='blue',
                hovertemplate="%{x}<br>%{y:.2f}%<extra></extra>",
                opacity=0.7,
            )
        )
        
        fig.add_trace(
            go.Bar(
                x=future_years,
                y=[g * 100 for g in future_growth_rates],
                name='Projected Growth Rate',
                marker_color='green',
                hovertemplate="%{x}<br>%{y:.2f}%<extra></extra>",
                opacity=0.7,
            )
        )
        
        fig.update_layout(
            xaxis_title="Year",
            yaxis_title="Growth Rate (%)",
            barmode='group',
            **cls._config['layout'],
        )
        
        return pio.to_html(fig, full_html=False)
    
    @classmethod
    def create_price_irr_chart(cls, current_price, fair_price, safety_margin_1, safety_margin_2, irr, irr_lv1, irr_lv2, demand_return):
        """
        Create a chart comparing current price, fair value, safety margins, and IRR metrics.

        Args:
            current_price (float): Current price.
            fair_price (float): Fair value price.
            safety_margin_1 (float): Safety margin level 1 price.
            safety_margin_2 (float): Safety margin level 2 price.
            irr (float): Expected internal rate of return.
            irr_lv1 (float): IRR at safety margin level 1.
            irr_lv2 (float): IRR at safety margin level 2.
            demand_return (float): Required rate of return.

        Returns:
            str: HTML string of the Plotly chart.
        """
        colors = ['blue', 'green', 'orange', 'red']
        
        price_data = [current_price, fair_price, safety_margin_1, safety_margin_2]
        price_labels = ['Current Price', 'Fair Value', 'Safety Margin Lv1', 'Safety Margin Lv2']
        
        irr_data = [demand_return * 100, irr * 100, irr_lv1 * 100, irr_lv2 * 100]
        irr_labels = ['Required Return', 'Expected IRR', 'IRR (Safety Lv1)', 'IRR (Safety Lv2)']
        
        fig = sp.make_subplots(rows=1, cols=2, subplot_titles=("Price Comparison", "IRR Comparison"))
        
        price_hovertemplate = f"%{{x}}<br>{cls._config['currency_symbol']}%{{y:.2f}}<extra></extra>"
        fig.add_trace(
            go.Bar(
                x=price_labels,
                y=price_data,
                marker_color=colors,
                hovertemplate=price_hovertemplate,
                opacity=0.7,
            ),
            row=1, col=1
        )
        # Annotate price differences relative to current price
        for i, price in enumerate(price_data[1:], start=1):
            diff = ((price / current_price) - 1) * 100
            fig.add_annotation(
                x=i, y=price, text=f"{diff:.1f}%", showarrow=False, yshift=10,
                row=1, col=1
            )
        
        irr_hovertemplate = "%{x}<br>%{y:.2f}%<extra></extra>"
        fig.add_trace(
            go.Bar(
                x=irr_labels,
                y=irr_data,
                marker_color=colors,
                hovertemplate=irr_hovertemplate,
                opacity=0.7,
            ),
            row=1, col=2
        )
        # Annotate IRR differences relative to required return
        for i, rate in enumerate(irr_data[1:], start=1):
            diff = rate - irr_data[0]
            fig.add_annotation(
                x=i, y=rate, text=f"{diff:.1f}%", showarrow=False, yshift=10,
                row=1, col=2
            )
        
        fig.update_layout(
            height=500,
            showlegend=False,
        )
        fig.update_yaxes(title_text=f"Price ({cls._config['currency_symbol']})", row=1, col=1)
        fig.update_yaxes(title_text="IRR (%)", row=1, col=2)
        
        return pio.to_html(fig, full_html=False)