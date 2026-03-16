import { useState } from 'react'
import { Search, Loader2 } from 'lucide-react'

export default function TickerSearch({ onSearch, loading }) {
  const [ticker, setTicker] = useState('')

  const handleSubmit = (e) => {
    e.preventDefault()
    const trimmed = ticker.trim().toUpperCase()
    if (trimmed) {
      onSearch(trimmed)
    }
  }

  return (
    <form className="ticker-search" onSubmit={handleSubmit}>
      <div className="search-input-wrapper">
        <Search size={18} className="search-icon" />
        <input
          type="text"
          value={ticker}
          onChange={(e) => setTicker(e.target.value)}
          placeholder="Enter ticker (e.g. AAPL, MSFT)"
          disabled={loading}
        />
      </div>
      <button type="submit" disabled={loading || !ticker.trim()}>
        {loading ? <Loader2 size={18} className="spin" /> : 'Analyze'}
      </button>
    </form>
  )
}
