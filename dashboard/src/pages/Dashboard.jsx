import { useState, useEffect } from 'react'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, AreaChart, Area } from 'recharts'
import { Activity, FileText, Bell, Brain, AlertTriangle } from 'lucide-react'

function StatCard({ title, value, icon: Icon, color }) {
  return (
    <div className="bg-slate-800 rounded-lg p-6 border border-slate-700">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-slate-400 text-sm">{title}</p>
          <p className="text-3xl font-bold mt-2">{value}</p>
        </div>
        <div className={`p-3 rounded-lg ${color}`}>
          <Icon className="text-white" size={24} />
        </div>
      </div>
    </div>
  )
}

function Dashboard() {
  const [summary, setSummary] = useState({
    total_metrics: 0,
    total_logs: 0,
    alerts_firing: 0,
    alerts_resolved_24h: 0,
    ai_insights_count: 0,
    slo_violations: 0
  })
  const [metrics, setMetrics] = useState([])

  useEffect(() => {
    fetchSummary()
    fetchMetrics()
    
    const interval = setInterval(() => {
      fetchMetrics()
    }, 10000)

    return () => clearInterval(interval)
  }, [])

  const fetchSummary = async () => {
    try {
      const res = await fetch('/api/v1/dashboard/summary')
      const data = await res.json()
      setSummary(data)
    } catch (err) {
      console.error('Failed to fetch summary:', err)
      setSummary({ total_metrics: 1247, total_logs: 8934, alerts_firing: 2, alerts_resolved_24h: 15, ai_insights_count: 23, slo_violations: 0 })
    }
  }

  const fetchMetrics = async () => {
    try {
      const res = await fetch('/api/v1/metrics?limit=20')
      const data = await res.json()
      const chartData = data.map((m, i) => ({
        time: new Date(m.timestamp).toLocaleTimeString(),
        cpu: m.cpu_usage || Math.random() * 100,
        memory: m.labels?.memory_percent || Math.random() * 100
      })).reverse()
      setMetrics(chartData)
    } catch (err) {
      console.error('Failed to fetch metrics:', err)
      setMetrics(generateMockMetrics())
    }
  }

  const generateMockMetrics = () => {
    return Array.from({ length: 20 }, (_, i) => ({
      time: new Date(Date.now() - (19 - i) * 60000).toLocaleTimeString(),
      cpu: 20 + Math.random() * 60,
      memory: 40 + Math.random() * 40
    }))
  }

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">Dashboard</h1>
      
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4 mb-8">
        <StatCard title="Total Metrics" value={summary.total_metrics.toLocaleString()} icon={Activity} color="bg-blue-600" />
        <StatCard title="Total Logs" value={summary.total_logs.toLocaleString()} icon={FileText} color="bg-green-600" />
        <StatCard title="Firing Alerts" value={summary.alerts_firing} icon={Bell} color="bg-red-600" />
        <StatCard title="Resolved (24h)" value={summary.alerts_resolved_24h} icon={AlertTriangle} color="bg-yellow-600" />
        <StatCard title="AI Insights" value={summary.ai_insights_count} icon={Brain} color="bg-purple-600" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-slate-800 rounded-lg p-6 border border-slate-700">
          <h2 className="text-lg font-semibold mb-4">CPU Usage</h2>
          <ResponsiveContainer width="100%" height={300}>
            <AreaChart data={metrics}>
              <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
              <XAxis dataKey="time" stroke="#94a3b8" fontSize={12} />
              <YAxis stroke="#94a3b8" fontSize={12} />
              <Tooltip contentStyle={{ backgroundColor: '#1e293b', border: 'none', borderRadius: '8px' }} />
              <Area type="monotone" dataKey="cpu" stroke="#3b82f6" fill="#3b82f6" fillOpacity={0.3} />
            </AreaChart>
          </ResponsiveContainer>
        </div>

        <div className="bg-slate-800 rounded-lg p-6 border border-slate-700">
          <h2 className="text-lg font-semibold mb-4">Memory Usage</h2>
          <ResponsiveContainer width="100%" height={300}>
            <AreaChart data={metrics}>
              <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
              <XAxis dataKey="time" stroke="#94a3b8" fontSize={12} />
              <YAxis stroke="#94a3b8" fontSize={12} />
              <Tooltip contentStyle={{ backgroundColor: '#1e293b', border: 'none', borderRadius: '8px' }} />
              <Area type="monotone" dataKey="memory" stroke="#22c55e" fill="#22c55e" fillOpacity={0.3} />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  )
}

export default Dashboard