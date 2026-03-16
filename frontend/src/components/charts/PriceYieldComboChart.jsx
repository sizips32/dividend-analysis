import {
  ComposedChart, Line, Area, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, ReferenceLine,
} from 'recharts'

function currencySymbol(currency) {
  return currency === 'KRW' ? '\u20A9' : '$'
}

function CustomTooltip({ active, payload, label, currency }) {
  if (!active || !payload?.length) return null
  const sym = currencySymbol(currency)
  return (
    <div className="chart-tooltip">
      <p className="tooltip-label">{label}</p>
      {payload.map((p) => (
        <p key={p.dataKey} style={{ color: p.color }}>
          {p.name}: {p.dataKey === 'price' ? `${sym}${p.value.toFixed(2)}` : `${(p.value * 100).toFixed(2)}%`}
        </p>
      ))}
    </div>
  )
}

export default function PriceYieldComboChart({ series, fairValue, safetyLv1, safetyLv2, currency = 'USD' }) {
  const sym = currencySymbol(currency)

  return (
    <div className="chart-container">
      <h3 className="chart-title">Price & Dividend Yield</h3>
      <ResponsiveContainer width="100%" height={320}>
        <ComposedChart data={series} margin={{ top: 5, right: 10, left: 0, bottom: 5 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" />
          <XAxis
            dataKey="date"
            tick={{ fill: 'var(--text-secondary)', fontSize: 10 }}
            axisLine={{ stroke: 'var(--border)' }}
            tickFormatter={(d) => d.slice(0, 7)}
            interval={Math.max(1, Math.floor(series.length / 8))}
          />
          <YAxis
            yAxisId="price"
            tick={{ fill: 'var(--text-secondary)', fontSize: 11 }}
            axisLine={{ stroke: 'var(--border)' }}
            tickFormatter={(v) => `${sym}${v.toFixed(0)}`}
          />
          <YAxis
            yAxisId="yield"
            orientation="right"
            tick={{ fill: 'var(--text-secondary)', fontSize: 11 }}
            axisLine={{ stroke: 'var(--border)' }}
            tickFormatter={(v) => `${(v * 100).toFixed(1)}%`}
          />
          <Tooltip content={<CustomTooltip currency={currency} />} />

          <Area
            yAxisId="yield"
            dataKey="yield"
            name="Div Yield"
            fill="rgba(255, 107, 107, 0.1)"
            stroke="#ff6b6b"
            strokeWidth={1.5}
          />
          <Line
            yAxisId="price"
            dataKey="price"
            name="Price"
            stroke="#4dabf7"
            strokeWidth={2}
            dot={false}
          />

          {fairValue && (
            <ReferenceLine
              yAxisId="price"
              y={fairValue}
              stroke="#00d97e"
              strokeDasharray="5 5"
              label={{ value: `Fair: ${sym}${fairValue.toFixed(0)}`, fill: '#00d97e', fontSize: 10, position: 'right' }}
            />
          )}
          {safetyLv1 && (
            <ReferenceLine
              yAxisId="price"
              y={safetyLv1}
              stroke="#ffd43b"
              strokeDasharray="3 3"
            />
          )}
          {safetyLv2 && (
            <ReferenceLine
              yAxisId="price"
              y={safetyLv2}
              stroke="#ff6b6b"
              strokeDasharray="3 3"
            />
          )}
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  )
}
