import { DollarSign, Target, Percent, BarChart3 } from 'lucide-react'

function formatCurrency(value, currency) {
  const symbol = currency === 'KRW' ? '\u20A9' : '$'
  return `${symbol}${value.toFixed(2)}`
}

function formatPercent(value) {
  return `${(value * 100).toFixed(2)}%`
}

function Card({ label, value, sub, icon: Icon, trend }) {
  const trendClass = trend === 'up' ? 'positive' : trend === 'down' ? 'negative' : ''

  return (
    <div className="summary-card">
      <div className="card-header">
        <Icon size={16} className="card-icon" />
        <span className="card-label">{label}</span>
      </div>
      <div className={`card-value ${trendClass}`}>{value}</div>
      {sub && <div className="card-sub">{sub}</div>}
    </div>
  )
}

export default function SummaryCards({ data, ddmResult }) {
  const fairValue = ddmResult?.fair_value ?? data.fair_value
  const irr = ddmResult?.irr ?? data.irr
  const upside = data.current_price > 0 ? fairValue / data.current_price - 1 : 0

  return (
    <div className="summary-cards">
      <Card
        label="Current Price"
        value={formatCurrency(data.current_price, data.currency)}
        sub={`${data.market} Market`}
        icon={DollarSign}
      />
      <Card
        label="Fair Value (DDM)"
        value={formatCurrency(fairValue, data.currency)}
        sub={`Upside: ${formatPercent(upside)}`}
        icon={Target}
        trend={upside >= 0 ? 'up' : 'down'}
      />
      <Card
        label="Expected IRR"
        value={formatPercent(irr)}
        sub={`Required: ${formatPercent(data.demand_return)}`}
        icon={BarChart3}
        trend={irr >= data.demand_return ? 'up' : 'down'}
      />
      <Card
        label="Dividend Yield"
        value={formatPercent(data.current_yield)}
        sub={`Avg: ${formatPercent(data.avg_yield)}`}
        icon={Percent}
        trend={data.current_yield >= data.avg_yield ? 'up' : 'down'}
      />
    </div>
  )
}
