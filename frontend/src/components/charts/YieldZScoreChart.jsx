import { useMemo } from 'react'
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, ReferenceLine,
} from 'recharts'

function computeRollingZScore(series, window = 52) {
  const yields = series.map((p) => p.yield)
  const result = []

  for (let i = 0; i < yields.length; i++) {
    if (i < window - 1) {
      result.push({ date: series[i].date, zscore: null })
      continue
    }

    const windowSlice = yields.slice(i - window + 1, i + 1)
    const mean = windowSlice.reduce((a, b) => a + b, 0) / window
    const variance = windowSlice.reduce((a, b) => a + (b - mean) ** 2, 0) / window
    const std = Math.sqrt(variance)

    const zscore = std > 0 ? (yields[i] - mean) / std : 0
    result.push({ date: series[i].date, zscore })
  }

  return result
}

function CustomTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null
  const val = payload[0].value
  return (
    <div className="chart-tooltip">
      <p className="tooltip-label">{label}</p>
      <p>Z-Score: {val?.toFixed(3) ?? 'N/A'}</p>
    </div>
  )
}

export default function YieldZScoreChart({ series }) {
  const data = useMemo(() => computeRollingZScore(series, 52), [series])

  return (
    <div className="chart-container">
      <h3 className="chart-title">Dividend Yield Z-Score (52-Week Rolling)</h3>
      <ResponsiveContainer width="100%" height={280}>
        <LineChart data={data} margin={{ top: 5, right: 10, left: 0, bottom: 5 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" />
          <XAxis
            dataKey="date"
            tick={{ fill: 'var(--text-secondary)', fontSize: 10 }}
            axisLine={{ stroke: 'var(--border)' }}
            tickFormatter={(d) => d.slice(0, 7)}
            interval={Math.floor(data.length / 8)}
          />
          <YAxis
            tick={{ fill: 'var(--text-secondary)', fontSize: 11 }}
            axisLine={{ stroke: 'var(--border)' }}
            domain={[-3, 3]}
          />
          <Tooltip content={<CustomTooltip />} />

          <ReferenceLine y={0} stroke="var(--text-muted)" strokeDasharray="5 5" />
          <ReferenceLine y={2} stroke="#ff6b6b" strokeDasharray="3 3" label={{ value: '+2\u03C3', fill: '#ff6b6b', fontSize: 10 }} />
          <ReferenceLine y={-2} stroke="#00d97e" strokeDasharray="3 3" label={{ value: '-2\u03C3', fill: '#00d97e', fontSize: 10 }} />

          <Line
            dataKey="zscore"
            stroke="#b197fc"
            strokeWidth={2}
            dot={false}
            connectNulls
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}
