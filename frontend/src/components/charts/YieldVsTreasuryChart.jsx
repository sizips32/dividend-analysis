import {
  LineChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, Legend,
} from 'recharts'

function mergeByDate(yieldSeries, treasurySeries) {
  const treasuryMap = new Map(treasurySeries.map((t) => [t.date, t.rate]))

  return yieldSeries.map((p) => ({
    date: p.date,
    dividendYield: p.yield,
    treasuryRate: treasuryMap.get(p.date) ?? null,
  }))
}

function CustomTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null
  return (
    <div className="chart-tooltip">
      <p className="tooltip-label">{label}</p>
      {payload.map((p) => (
        <p key={p.dataKey} style={{ color: p.color }}>
          {p.name}: {(p.value * 100).toFixed(2)}%
        </p>
      ))}
    </div>
  )
}

export default function YieldVsTreasuryChart({ yieldSeries, treasurySeries }) {
  if (!yieldSeries?.length || !treasurySeries?.length) return null
  const data = mergeByDate(yieldSeries, treasurySeries)

  return (
    <div className="chart-container">
      <h3 className="chart-title">Dividend Yield vs 10Y Treasury</h3>
      <ResponsiveContainer width="100%" height={280}>
        <LineChart data={data} margin={{ top: 5, right: 10, left: 0, bottom: 5 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" />
          <XAxis
            dataKey="date"
            tick={{ fill: 'var(--text-secondary)', fontSize: 10 }}
            axisLine={{ stroke: 'var(--border)' }}
            tickFormatter={(d) => d.slice(0, 7)}
            interval={Math.max(1, Math.floor(data.length / 8))}
          />
          <YAxis
            tick={{ fill: 'var(--text-secondary)', fontSize: 11 }}
            axisLine={{ stroke: 'var(--border)' }}
            tickFormatter={(v) => `${(v * 100).toFixed(1)}%`}
          />
          <Tooltip content={<CustomTooltip />} />
          <Legend
            verticalAlign="top"
            height={30}
            wrapperStyle={{ fontSize: 12, color: 'var(--text-secondary)' }}
          />
          <Line
            dataKey="dividendYield"
            name="Dividend Yield"
            stroke="#ff6b6b"
            strokeWidth={2}
            dot={false}
            connectNulls
          />
          <Line
            dataKey="treasuryRate"
            name="10Y Treasury"
            stroke="#8b8fa3"
            strokeWidth={1.5}
            strokeDasharray="4 4"
            dot={false}
            connectNulls
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}
