import { Component } from 'react'
import './App.css'
import TickerSearch from './components/TickerSearch'
import SummaryCards from './components/SummaryCards'
import MetricsPanel from './components/MetricsPanel'
import DDMConfigPanel from './components/DDMConfigPanel'
import PriceYieldComboChart from './components/charts/PriceYieldComboChart'
import YieldVsTreasuryChart from './components/charts/YieldVsTreasuryChart'
import YieldZScoreChart from './components/charts/YieldZScoreChart'
import DividendHistoryChart from './components/charts/DividendHistoryChart'
import GrowthHistoryChart from './components/charts/GrowthHistoryChart'
import ValuationCompareChart from './components/charts/ValuationCompareChart'
import { useAnalysis } from './hooks/useAnalysis'
import { BarChart3 } from 'lucide-react'

class ErrorBoundary extends Component {
  constructor(props) {
    super(props)
    this.state = { hasError: false, error: null }
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, error }
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="error-banner">
          <p>Chart rendering error. Please try a different ticker or reload the page.</p>
          <button onClick={() => this.setState({ hasError: false, error: null })}>Retry</button>
        </div>
      )
    }
    return this.props.children
  }
}

function App() {
  const { data, ddmResult, loading, error, analyze, recalculateDDM } = useAnalysis()
  const currency = data?.currency ?? 'USD'

  return (
    <div className="app">
      <header className="app-header">
        <div className="header-brand">
          <BarChart3 size={22} />
          <h1>Dividend Analysis</h1>
        </div>
        <TickerSearch onSearch={analyze} loading={loading} />
      </header>

      {error && (
        <div className="error-banner">
          <p>{error}</p>
        </div>
      )}

      {loading && !data && (
        <div className="loading-screen">
          <div className="loading-spinner" />
          <p>Analyzing dividend data...</p>
        </div>
      )}

      {data && (
        <>
          <div className="ticker-badge">
            <span className="badge-ticker">{data.ticker}</span>
            <span className="badge-market">{data.market}</span>
          </div>

          <SummaryCards data={data} ddmResult={ddmResult} />

          <div className="main-grid">
            <div className="chart-column">
              <ErrorBoundary>
                <PriceYieldComboChart
                  series={data.price_yield_series}
                  fairValue={ddmResult?.fair_value ?? data.fair_value}
                  safetyLv1={data.safety_margin_lv1}
                  safetyLv2={data.safety_margin_lv2}
                  currency={currency}
                />
                <YieldVsTreasuryChart
                  yieldSeries={data.price_yield_series}
                  treasurySeries={data.treasury_series}
                />
                <YieldZScoreChart series={data.price_yield_series} />
                <DividendHistoryChart yearlyDividends={data.yearly_dividends} ddmResult={ddmResult} currency={currency} />
                <GrowthHistoryChart yearlyDividends={data.yearly_dividends} ddmResult={ddmResult} />
                <ValuationCompareChart data={data} ddmResult={ddmResult} currency={currency} />
              </ErrorBoundary>
              <DDMConfigPanel ticker={data.ticker} onRecalculate={recalculateDDM} loading={loading} />
            </div>
            <div className="metrics-column">
              <MetricsPanel data={data} ddmResult={ddmResult} />
            </div>
          </div>
        </>
      )}

      {!data && !loading && !error && (
        <div className="empty-state">
          <BarChart3 size={48} strokeWidth={1} />
          <h2>Dividend Stock Analyzer</h2>
          <p>Enter a ticker symbol to start DDM-based valuation analysis</p>
        </div>
      )}
    </div>
  )
}

export default App
