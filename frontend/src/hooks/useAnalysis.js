import { useState, useCallback, useRef } from 'react'
import { analyzeStock, runDDM } from '../api'

export function useAnalysis() {
  const [data, setData] = useState(null)
  const [ddmResult, setDdmResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const abortRef = useRef(null)

  const analyze = useCallback(async (ticker) => {
    if (abortRef.current) abortRef.current.abort()
    const controller = new AbortController()
    abortRef.current = controller

    setLoading(true)
    setError(null)
    setDdmResult(null)
    try {
      const result = await analyzeStock(ticker, { signal: controller.signal })
      if (!controller.signal.aborted) setData(result)
    } catch (err) {
      if (err.name === 'CanceledError' || controller.signal.aborted) return
      const message = err.response?.data?.detail ?? err.message
      setError(message)
      setData(null)
    } finally {
      if (!controller.signal.aborted) setLoading(false)
    }
  }, [])

  const recalculateDDM = useCallback(async (ticker, config) => {
    setLoading(true)
    setError(null)
    try {
      const result = await runDDM(ticker, config)
      setDdmResult(result)
    } catch (err) {
      const message = err.response?.data?.detail ?? err.message
      setError(message)
    } finally {
      setLoading(false)
    }
  }, [])

  return { data, ddmResult, loading, error, analyze, recalculateDDM }
}
