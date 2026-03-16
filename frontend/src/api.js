import axios from 'axios'

const client = axios.create({
  baseURL: '/api',
  timeout: 60000,
  headers: { 'Content-Type': 'application/json' },
})

export async function analyzeStock(ticker, options = {}) {
  const { signal, ...rest } = options
  const { data } = await client.post('/analyze', {
    ticker,
    data_source: 'yfinance',
    growth_rate: rest.growthRate ?? 0.05,
    update_method: rest.updateMethod ?? 'pass',
  }, { signal })
  return data
}

export async function runDDM(ticker, config = {}) {
  const { data } = await client.post('/ddm', {
    ticker,
    data_source: 'yfinance',
    ...config,
  })
  return data
}

export async function healthCheck() {
  const { data } = await client.get('/health')
  return data
}
