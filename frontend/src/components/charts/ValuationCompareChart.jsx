import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell, LabelList } from 'recharts'

const COLORS = ['#4dabf7', '#00d97e', '#ffd43b', '#ff6b6b']

function CustomTooltip({ active, payload }) {
  if (!active || !payload?.length) return null
  const d = payload[0].payload
  return (
    <div className="chart-tooltip">
      <p className="tooltip-label">{d.name}</p>
      <p>${d.value.toFixed(2)}</p>
    </div>
  )
}

export default function ValuationCompareChart({ data, ddmResult }) {
  const fairValue = ddmResult?.fair_value ?? data.fair_value

  const chartData = [
    { name: 'Current Price', value: data.current_price },
    { name: 'Fair Value', value: fairValue },
    { name: 'Safety L1', value: data.safety_margin_lv1 },
    { name: 'Safety L2', value: data.safety_margin_lv2 },
  ]

  return (
    <div className="chart-container">
      <h3 className="chart-title">Valuation Comparison</h3>
      <ResponsiveContainer width="100%" height={280}>
        <BarChart data={chartData} margin={{ top: 20, right: 10, left: 0, bottom: 5 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" />
          <XAxis
            dataKey="name"
            tick={{ fill: 'var(--text-secondary)', fontSize: 11 }}
            axisLine={{ stroke: 'var(--border)' }}
          />
          <YAxis
            tick={{ fill: 'var(--text-secondary)', fontSize: 11 }}
            axisLine={{ stroke: 'var(--border)' }}
            tickFormatter={(v) => `$${v.toFixed(0)}`}
          />
          <Tooltip content={<CustomTooltip />} />
          <Bar dataKey="value" radius={[5, 5, 0, 0]}>
            {chartData.map((_, i) => (
              <Cell key={i} fill={COLORS[i]} />
            ))}
            <LabelList
              dataKey="value"
              position="top"
              formatter={(v) => `$${v.toFixed(0)}`}
              style={{ fill: 'var(--text-secondary)', fontSize: 11 }}
            />
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}
