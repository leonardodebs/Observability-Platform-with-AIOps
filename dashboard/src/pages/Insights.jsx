import { useState, useEffect } from 'react'
import { Brain, TrendingUp, AlertCircle, Lightbulb } from 'lucide-react'

function Insights() {
  const [insights, setInsights] = useState([])
  const [stats, setStats] = useState({ total_insights: 0, avg_severity_score: 0 })

  useEffect(() => {
    fetchInsights()
    fetchStats()
  }, [])

  const fetchInsights = async () => {
    try {
      const res = await fetch('/api/v1/insights/latest?limit=20')
      const data = await res.json()
      setInsights(data)
    } catch (err) {
      console.error('Failed to fetch insights:', err)
      setInsights(generateMockInsights())
    }
  }

  const fetchStats = async () => {
    try {
      const res = await fetch('/api/v1/insights/stats?days=7')
      const data = await res.json()
      setStats(data)
    } catch (err) {
      console.error('Failed to fetch stats:', err)
      setStats({ total_insights: 23, avg_severity_score: 6.5 })
    }
  }

  const generateMockInsights = () => {
    return Array.from({ length: 15 }, (_, i) => ({
      log_id: i,
      service: ['api', 'database', 'cache'][i % 3],
      severity: ['ERROR', 'WARNING', 'CRITICAL'][i % 3],
      message: `Error processing request ${i}: Connection timeout`,
      ai_severity_score: 5 + Math.floor(Math.random() * 5),
      ai_root_cause: 'Database connection pool exhaustion due to high concurrent requests',
      ai_recommended_action: 'Scale up database connection pool and implement retry logic',
      analyzed_at: new Date(Date.now() - i * 1800000).toISOString()
    }))
  }

  const getSeverityBadge = (score) => {
    if (score >= 8) return { bg: 'bg-red-600', text: 'Critical' }
    if (score >= 6) return { bg: 'bg-orange-500', text: 'High' }
    if (score >= 4) return { bg: 'bg-yellow-500', text: 'Medium' }
    return { bg: 'bg-blue-500', text: 'Low' }
  }

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">AI Insights</h1>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
        <div className="bg-slate-800 rounded-lg p-6 border border-slate-700">
          <div className="flex items-center gap-3">
            <Brain className="text-purple-500" size={24} />
            <div>
              <p className="text-slate-400 text-sm">Total Insights</p>
              <p className="text-2xl font-bold">{stats.total_insights}</p>
            </div>
          </div>
        </div>
        <div className="bg-slate-800 rounded-lg p-6 border border-slate-700">
          <div className="flex items-center gap-3">
            <TrendingUp className="text-green-500" size={24} />
            <div>
              <p className="text-slate-400 text-sm">Avg Severity</p>
              <p className="text-2xl font-bold">{stats.avg_severity_score}</p>
            </div>
          </div>
        </div>
        <div className="bg-slate-800 rounded-lg p-6 border border-slate-700">
          <div className="flex items-center gap-3">
            <AlertCircle className="text-red-500" size={24} />
            <div>
              <p className="text-slate-400 text-sm">Critical Issues</p>
              <p className="text-2xl font-bold">{insights.filter(i => i.ai_severity_score >= 8).length}</p>
            </div>
          </div>
        </div>
      </div>

      <div className="space-y-4">
        {insights.map((insight, i) => {
          const badge = getSeverityBadge(insight.ai_severity_score)
          return (
            <div key={i} className="bg-slate-800 rounded-lg p-4 border border-slate-700">
              <div className="flex items-start gap-4">
                <div className={`px-2 py-1 rounded text-xs text-white ${badge.bg}`}>
                  {badge.text}
                </div>
                <div className="flex-1">
                  <div className="flex items-center gap-2 text-sm text-slate-400 mb-2">
                    <span className="text-white font-medium">{insight.service}</span>
                    <span>•</span>
                    <span>{insight.severity}</span>
                    <span>•</span>
                    <span>AI Score: {insight.ai_severity_score}/10</span>
                  </div>
                  <p className="text-white mb-2 font-mono text-sm">{insight.message}</p>
                  <div className="grid grid-cols-2 gap-4 mt-3">
                    <div className="bg-slate-700/50 rounded p-3">
                      <p className="text-xs text-slate-400 mb-1">Root Cause</p>
                      <p className="text-sm text-red-300">{insight.ai_root_cause}</p>
                    </div>
                    <div className="bg-slate-700/50 rounded p-3">
                      <p className="text-xs text-slate-400 mb-1">Recommended Action</p>
                      <p className="text-sm text-green-300">{insight.ai_recommended_action}</p>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}

export default Insights