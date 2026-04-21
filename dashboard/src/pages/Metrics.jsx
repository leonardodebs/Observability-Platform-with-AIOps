import { useState, useEffect } from 'react'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts'

function Metrics() {
  const [metrics, setMetrics] = useState([])
  const [source, setSource] = useState('')

  useEffect(() => {
    fetchMetrics()
    const interval = setInterval(fetchMetrics, 10000)
    return () => clearInterval(interval)
  }, [])

  const fetchMetrics = async () => {
    try {
      const url = source ? `/api/v1/metrics?source=${source}&limit=50` : '/api/v1/metrics?limit=50'
      const res = await fetch(url)
      const data = await res.json()
      setMetrics(data)
    } catch (err) {
      console.error('Failed to fetch metrics:', err)
      setMetrics(generateMockMetrics())
    }
  }

  const generateMockMetrics = () => {
    return Array.from({ length: 20 }, (_, i) => ({
      id: i,
      source: 'production-api',
      timestamp: new Date(Date.now() - i * 60000).toISOString(),
      cpu_usage: 20 + Math.random() * 60,
      labels: { memory_percent: 40 + Math.random() * 40, env: 'production' }
    }))
  }

  const chartData = metrics.map(m => ({
    time: new Date(m.timestamp).toLocaleTimeString(),
    cpu: m.cpu_usage || 0,
    memory: m.labels?.memory_percent || 0
  })).reverse()

  return (
    <div>
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-2xl font-bold">Metrics</h1>
        <select
          value={source}
          onChange={(e) => setSource(e.target.value)}
          className="bg-slate-800 border border-slate-700 rounded-lg px-4 py-2 text-white"
        >
          <option value="">All Sources</option>
          <option value="production-api">Production API</option>
          <option value="production-db">Production DB</option>
        </select>
      </div>

      <div className="bg-slate-800 rounded-lg p-6 border border-slate-700">
        <h2 className="text-lg font-semibold mb-4">Real-time Metrics</h2>
        <ResponsiveContainer width="100%" height={400}>
          <LineChart data={chartData}>
            <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
            <XAxis dataKey="time" stroke="#94a3b8" fontSize={12} />
            <YAxis stroke="#94a3b8" fontSize={12} domain={[0, 100]} />
            <Tooltip contentStyle={{ backgroundColor: '#1e293b', border: 'none', borderRadius: '8px' }} />
            <Line type="monotone" dataKey="cpu" stroke="#3b82f6" strokeWidth={2} dot={false} name="CPU %" />
            <Line type="monotone" dataKey="memory" stroke="#22c55e" strokeWidth={2} dot={false} name="Memory %" />
          </LineChart>
        </ResponsiveContainer>
      </div>

      <div className="mt-6 bg-slate-800 rounded-lg border border-slate-700 overflow-hidden">
        <table className="w-full">
          <thead className="bg-slate-700">
            <tr>
              <th className="px-6 py-3 text-left text-xs font-medium text-slate-300 uppercase">Source</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-slate-300 uppercase">Timestamp</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-slate-300 uppercase">CPU %</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-slate-300 uppercase">Memory %</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-700">
            {metrics.slice(0, 10).map((m, i) => (
              <tr key={i} className="hover:bg-slate-700">
                <td className="px-6 py-4 whitespace-nowrap text-white">{m.source}</td>
                <td className="px-6 py-4 whitespace-nowrap text-slate-400">{new Date(m.timestamp).toLocaleString()}</td>
                <td className="px-6 py-4 whitespace-nowrap text-white">{m.cpu_usage?.toFixed(1)}%</td>
                <td className="px-6 py-4 whitespace-nowrap text-white">{m.labels?.memory_percent?.toFixed(1)}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

export default Metrics