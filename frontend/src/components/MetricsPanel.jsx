import { useState } from 'react'
import { HelpCircle } from 'lucide-react'

const DESCRIPTIONS = {
  // Dividend Metrics
  'Current Yield': '현재 주가 대비 연간 배당금 비율. 은행 이자율처럼 생각하면 됩니다. 높을수록 같은 돈으로 더 많은 배당을 받습니다.',
  'Average Yield': '과거 전체 기간의 평균 배당수익률. 현재 수익률이 평균보다 높으면 상대적으로 저평가일 수 있습니다.',
  'Median Yield': '중앙값 수익률. 극단적인 값에 영향을 덜 받아 "보통 때의 수익률"을 더 잘 보여줍니다.',
  'Min Yield': '역사적으로 가장 낮았던 수익률. 주가가 가장 비쌌던 시기를 반영합니다.',
  'Max Yield': '역사적으로 가장 높았던 수익률. 주가가 가장 쌌거나 특별 배당이 있었던 시기입니다.',
  'Yield Percentile': '현재 수익률이 역사적으로 몇 %에 위치하는지. 30%면 역사적으로 70%의 시간보다 수익률이 낮다는 뜻입니다.',
  'Yield Spread': '배당수익률에서 10년 국채금리를 뺀 값. 양수면 배당이 국채보다 높은 수익을 줍니다.',
  'Consecutive Dividends': '연속으로 배당을 지급한 연수. 길수록 안정적인 배당 기업입니다.',
  'Consecutive Growth': '연속으로 배당금을 올린 연수. 25년 이상이면 "배당 귀족"이라 불립니다.',
  'Dividend Cuts': '배당금이 삭감된 연도. 삭감 이력이 없을수록 배당 신뢰도가 높습니다.',
  'Special Dividends': '비정상적으로 큰 배당이 지급된 연도. 일회성 이벤트이므로 미래 예측 시 제외해야 합니다.',

  // Valuation Metrics
  'Current Price': '현재 주식의 시장 가격입니다.',
  'Fair Value (DDM)': '배당할인모델(DDM)로 계산한 적정 주가. 미래 받을 배당금을 현재 가치로 환산한 것입니다. 현재가보다 높으면 저평가 신호입니다.',
  'Safety Margin L1': '성장률 0%로 보수적으로 계산한 적정가. "배당이 전혀 안 늘어도 이 가격이면 괜찮다"는 기준입니다.',
  'Safety Margin L2': '성장률 0% + 20% 추가 할인. 최악의 시나리오에서도 안전한 매수 가격입니다.',
  'Upside Potential': '적정가와 현재가의 차이 비율. 양수면 저평가(매수 기회), 음수면 고평가 상태입니다.',
  'Expected IRR': '현재 가격에 매수 시 기대할 수 있는 내부수익률. 은행 적금 금리와 비교하면 됩니다.',
  'IRR (Safety L1)': '보수적 시나리오(성장 0%)에서의 내부수익률입니다.',
  'IRR (Safety L2)': '최악 시나리오(성장 0% + 할인)에서의 내부수익률입니다.',
  'NPV': '순현재가치. 양수면 투자 가치가 있다는 뜻입니다. 미래 배당금의 현재 가치 합계에서 현재 주가를 뺀 것입니다.',
  'Required Return': '투자자가 요구하는 최소 수익률. IRR이 이보다 높으면 투자 매력이 있습니다.',

  // Growth Methods
  '전체 평균': '전체 기간의 배당 성장률 단순 평균. 이상치에 영향을 받을 수 있습니다.',
  '전체 중앙값': '전체 기간의 성장률 중앙값. 극단적인 연도를 무시하여 "보통 성장률"을 보여줍니다.',
  'IQR 필터링 평균': '사분위 범위(IQR) 밖의 이상치를 제거한 후 계산한 평균. 비정상적인 해를 빼고 본 성장률입니다.',
  'Z-Score': 'Z-Score 기준으로 극단값을 제거한 평균. 통계적으로 비정상인 연도를 제외합니다.',
  'Percentile': '상하위 극단값을 잘라낸 후의 평균. 가장 좋았던 해와 나빴던 해를 빼고 본 성장률입니다.',
  '회귀 기반 성장률': '통계적 회귀분석으로 추정한 성장 추세선. 장기적인 성장 방향을 보여줍니다.',
}

function MetricRow({ label, value }) {
  const [open, setOpen] = useState(false)
  const desc = DESCRIPTIONS[label]

  return (
    <>
      <tr className={open ? 'metric-row-active' : ''}>
        <td className="metric-label">
          {label}
          {desc && (
            <button
              className="help-btn"
              onClick={() => setOpen(!open)}
              aria-label={`${label} 설명`}
            >
              <HelpCircle size={13} />
            </button>
          )}
        </td>
        <td className="metric-value">{value}</td>
      </tr>
      {open && desc && (
        <tr className="metric-desc-row">
          <td colSpan={2}>
            <div className="metric-desc">{desc}</div>
          </td>
        </tr>
      )}
    </>
  )
}

function GrowthRow({ method, growthRate, stabilityIndex }) {
  const [open, setOpen] = useState(false)
  const desc = Object.entries(DESCRIPTIONS).find(([key]) => method.includes(key))?.[1]

  return (
    <>
      <tr className={open ? 'metric-row-active' : ''}>
        <td className="metric-label">
          {method}
          {desc && (
            <button
              className="help-btn"
              onClick={() => setOpen(!open)}
              aria-label={`${method} 설명`}
            >
              <HelpCircle size={13} />
            </button>
          )}
        </td>
        <td className="metric-value">{growthRate}</td>
        <td className="metric-value">{stabilityIndex}</td>
      </tr>
      {open && desc && (
        <tr className="metric-desc-row">
          <td colSpan={3}>
            <div className="metric-desc">{desc}</div>
          </td>
        </tr>
      )}
    </>
  )
}

function MetricSection({ title, rows }) {
  return (
    <div className="metric-section">
      <h3 className="section-title">{title}</h3>
      <table className="metric-table">
        <tbody>
          {rows.map(([label, value]) => (
            <MetricRow key={label} label={label} value={value} />
          ))}
        </tbody>
      </table>
    </div>
  )
}

function fmt(v) {
  if (v == null || !isFinite(v)) return '-'
  return `${(v * 100).toFixed(2)}%`
}

function fmtPrice(v, currency) {
  if (v == null || !isFinite(v)) return '-'
  const sym = currency === 'KRW' ? '\u20A9' : '$'
  return `${sym}${v.toFixed(2)}`
}

export default function MetricsPanel({ data, ddmResult }) {
  const fairValue = ddmResult?.fair_value ?? data.fair_value

  const dividendRows = [
    ['Current Yield', fmt(data.current_yield)],
    ['Average Yield', fmt(data.avg_yield)],
    ['Median Yield', fmt(data.median_yield)],
    ['Min Yield', fmt(data.min_yield)],
    ['Max Yield', fmt(data.max_yield)],
    ['Yield Percentile', fmt(data.yield_percentile)],
    ['Yield Spread', fmt(data.yield_spread)],
    ['Consecutive Dividends', `${data.consecutive_dividends} yrs`],
    ['Consecutive Growth', `${data.consecutive_growth} yrs`],
    ['Dividend Cuts', data.cut_years.length > 0 ? data.cut_years.join(', ') : 'None'],
    ['Special Dividends', data.special_dividend_years.length > 0 ? data.special_dividend_years.join(', ') : 'None'],
  ]

  const valuationRows = [
    ['Current Price', fmtPrice(data.current_price, data.currency)],
    ['Fair Value (DDM)', fmtPrice(fairValue, data.currency)],
    ['Safety Margin L1', fmtPrice(data.safety_margin_lv1, data.currency)],
    ['Safety Margin L2', fmtPrice(data.safety_margin_lv2, data.currency)],
    ['Upside Potential', fmt(data.current_price > 0 ? fairValue / data.current_price - 1 : 0)],
    ['Expected IRR', fmt(ddmResult?.irr ?? data.irr)],
    ['IRR (Safety L1)', fmt(data.irr_lv1)],
    ['IRR (Safety L2)', fmt(data.irr_lv2)],
    ['NPV', fmtPrice(ddmResult?.npv ?? data.npv, data.currency)],
    ['Required Return', fmt(data.demand_return)],
  ]

  return (
    <div className="metrics-panel">
      <MetricSection title="Dividend Metrics" rows={dividendRows} />
      <MetricSection title="Valuation" rows={valuationRows} />

      <div className="metric-section">
        <h3 className="section-title">Growth Estimates</h3>
        <table className="metric-table growth-table">
          <thead>
            <tr>
              <th>Method</th>
              <th>Growth</th>
              <th>Stability</th>
            </tr>
          </thead>
          <tbody>
            {data.growth_summary.map((row) => (
              <GrowthRow
                key={row.method}
                method={row.method}
                growthRate={row.growth_rate}
                stabilityIndex={row.stability_index}
              />
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
