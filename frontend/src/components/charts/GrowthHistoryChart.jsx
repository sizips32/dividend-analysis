import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell, ReferenceLine } from 'recharts'

function CustomTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null
  const val = payload[0].value
  return (
    <div className="chart-tooltip">
      <p className="tooltip-label">{label}</p>
      <p>Growth: {(val * 100).toFixed(2)}%</p>
    </div>
  )
}

export default function GrowthHistoryChart({ yearlyDividends, ddmResult }) {
  const currentYear = new Date().getFullYear()

  const historyData = yearlyDividends
    .filter((d) => d.growth_rate != null)
    .map((d) => ({ ...d, type: 'history' }))

  const projectionData = ddmResult?.growth_schedule
    ? ddmResult.growth_schedule.map((g, i) => ({
        year: currentYear + i + 1,
        growth_rate: g,
        type: 'projection',
      }))
    : []

  const data = [...historyData.slice(-15), ...projectionData]

  return (
    <div className="chart-container">
      <h3 className="chart-title">Dividend Growth Rate</h3>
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
            tickFormatter={(v) => `${(v * 100).toFixed(0)}%`}
          />
          <Tooltip content={<CustomTooltip />} />
          <ReferenceLine y={0} stroke="var(--text-muted)" strokeDasharray="3 3" />
          <Bar dataKey="growth_rate" radius={[3, 3, 0, 0]}>
            {data.map((entry, i) => {
              let fill = entry.type === 'projection' ? '#00d97e' : '#4dabf7'
              if (entry.growth_rate < 0) fill = '#ff6b6b'
              return <Cell key={i} fill={fill} opacity={entry.type === 'projection' ? 0.7 : 1} />
            })}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}
