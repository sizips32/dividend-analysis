import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from 'recharts'

const COLORS = { history: '#4dabf7', projection: '#00d97e' }

function currencySymbol(currency) {
  return currency === 'KRW' ? '\u20A9' : '$'
}

function CustomTooltip({ active, payload, label, currency }) {
  if (!active || !payload?.length) return null
  const d = payload[0].payload
  const sym = currencySymbol(currency)
  return (
    <div className="chart-tooltip">
      <p className="tooltip-label">{label}</p>
      <p>Dividend: {sym}{d.dividend_sum.toFixed(2)}</p>
      <p>Payments: {d.dividend_count}</p>
    </div>
  )
}

export default function DividendHistoryChart({ yearlyDividends, ddmResult, currency = 'USD' }) {
  const currentYear = new Date().getFullYear()
  const sym = currencySymbol(currency)

  const historyData = yearlyDividends.map((d) => ({
    ...d,
    type: 'history',
  }))

  const projectionData = ddmResult
    ? ddmResult.projected_dividends.map((div, i) => ({
        year: currentYear + i + 1,
        dividend_sum: div,
        dividend_count: 0,
        type: 'projection',
      }))
    : []

  const data = [...historyData.slice(-15), ...projectionData]

  return (
    <div className="chart-container">
      <h3 className="chart-title">Yearly Dividend History</h3>
      <ResponsiveContainer width="100%" height={280}>
        <BarChart data={data} margin={{ top: 5, right: 10, left: 0, bottom: 5 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" />
          <XAxis
            dataKey="year"
            tick={{ fill: 'var(--text-secondary)', fontSize: 11 }}
            axisLine={{ stroke: 'var(--border)' }}
          />
          <YAxis
            tick={{ fill: 'var(--text-secondary)', fontSize: 11 }}
            axisLine={{ stroke: 'var(--border)' }}
            tickFormatter={(v) => `${sym}${v.toFixed(1)}`}
          />
          <Tooltip content={<CustomTooltip currency={currency} />} />
          <Bar dataKey="dividend_sum" radius={[3, 3, 0, 0]}>
            {data.map((entry, i) => (
              <Cell key={i} fill={entry.type === 'projection' ? COLORS.projection : COLORS.history} opacity={entry.type === 'projection' ? 0.7 : 1} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}
