import { useState } from 'react'
import { Settings, ChevronDown, ChevronUp, Loader2 } from 'lucide-react'

const STRATEGIES = [
  { value: 'fixed', label: 'Fixed Growth' },
  { value: 'two_stage', label: 'Two-Stage' },
  { value: 'three_stage', label: 'Three-Stage' },
]

export default function DDMConfigPanel({ ticker, onRecalculate, loading }) {
  const [open, setOpen] = useState(false)
  const [config, setConfig] = useState({
    growth_rate: 0.05,
    g_strategy: 'fixed',
    years: 10,
    demand_return: 0.05,
    switch_year1: 3,
    switch_year2: 7,
    scale_g2: 0.6,
    scale_g3: 0.3,
  })

  const updateField = (field, value) => {
    setConfig({ ...config, [field]: value })
  }

  const handleSubmit = () => {
    if (config.demand_return <= 0) return
    if (config.g_strategy === 'three_stage' && config.switch_year2 <= config.switch_year1) return
    if (config.years < 1) return
    onRecalculate(ticker, config)
  }

  return (
    <div className="ddm-panel">
      <button className="ddm-toggle" onClick={() => setOpen(!open)}>
        <Settings size={16} />
        <span>DDM Configuration</span>
        {open ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
      </button>

      {open && (
        <div className="ddm-content">
          <div className="ddm-grid">
            <label>
              <span>Growth Rate</span>
              <input
                type="number"
                step="0.01"
                value={config.growth_rate}
                onChange={(e) => updateField('growth_rate', parseFloat(e.target.value) || 0)}
              />
            </label>

            <label>
              <span>Strategy</span>
              <select
                value={config.g_strategy}
                onChange={(e) => updateField('g_strategy', e.target.value)}
              >
                {STRATEGIES.map((s) => (
                  <option key={s.value} value={s.value}>{s.label}</option>
                ))}
              </select>
            </label>

            <label>
              <span>Years</span>
              <input
                type="number"
                min="1"
                max="50"
                value={config.years}
                onChange={(e) => updateField('years', parseInt(e.target.value) || 10)}
              />
            </label>

            <label>
              <span>Required Return</span>
              <input
                type="number"
                step="0.01"
                value={config.demand_return}
                min="0.01"
                onChange={(e) => updateField('demand_return', Math.max(0.01, parseFloat(e.target.value) || 0.05))}
              />
            </label>

            {config.g_strategy !== 'fixed' && (
              <>
                <label>
                  <span>Switch Year 1</span>
                  <input
                    type="number"
                    min="1"
                    value={config.switch_year1}
                    onChange={(e) => updateField('switch_year1', parseInt(e.target.value) || 3)}
                  />
                </label>
                <label>
                  <span>Stage 2 Scale</span>
                  <input
                    type="number"
                    step="0.1"
                    min="0"
                    max="1"
                    value={config.scale_g2}
                    onChange={(e) => updateField('scale_g2', parseFloat(e.target.value) || 0.6)}
                  />
                </label>
              </>
            )}

            {config.g_strategy === 'three_stage' && (
              <>
                <label>
                  <span>Switch Year 2</span>
                  <input
                    type="number"
                    min="1"
                    value={config.switch_year2}
                    onChange={(e) => updateField('switch_year2', parseInt(e.target.value) || 7)}
                  />
                </label>
                <label>
                  <span>Stage 3 Scale</span>
                  <input
                    type="number"
                    step="0.1"
                    min="0"
                    max="1"
                    value={config.scale_g3}
                    onChange={(e) => updateField('scale_g3', parseFloat(e.target.value) || 0.3)}
                  />
                </label>
              </>
            )}
          </div>

          <button className="ddm-submit" onClick={handleSubmit} disabled={loading}>
            {loading ? <Loader2 size={16} className="spin" /> : 'Recalculate DDM'}
          </button>
        </div>
      )}
    </div>
  )
}
