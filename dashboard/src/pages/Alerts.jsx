import { useState, useEffect } from 'react'
import { Bell, AlertTriangle, CheckCircle, Clock } from 'lucide-react'

function Alerts() {
  const [alerts, setAlerts] = useState([])
  const [status, setStatus] = useState('')

  useEffect(() => {
    fetchAlerts()
  }, [status])

  const fetchAlerts = async () => {
    try {
      let url = '/api/v1/alerts?limit=50'
      if (status) url += `&status=${status}`
      const res = await fetch(url)
      const data = await res.json()
      setAlerts(data)
    } catch (err) {
      console.error('Failed to fetch alerts:', err)
      setAlerts(generateMockAlerts())
    }
  }

  const generateMockAlerts = () => {
    const severities = ['critical', 'error', 'warning']
    return Array.from({ length: 15 }, (_, i) => ({
      id: i,
      rule_name: `alert-rule-${i % 3}`,
      severity: severities[i % 3],
      status: i < 5 ? 'firing' : 'resolved',
      message: `Alert message ${i}: threshold exceeded`,
      fired_at: new Date(Date.now() - i * 3600000).toISOString(),
      resolved_at: i >= 5 ? new Date(Date.now() - i * 3600000 + 1800000).toISOString() : null,
      mttr_minutes: i >= 5 ? 30 + Math.random() * 60 : null
    }))
  }

  const resolveAlert = async (alertId) => {
    try {
      await fetch(`/api/v1/alerts/${alertId}/resolve`, { method: 'POST' })
      fetchAlerts()
    } catch (err) {
      console.error('Failed to resolve alert:', err)
    }
  }

  const getStatusIcon = (alertStatus) => {
    if (alertStatus === 'firing') return <AlertTriangle className="text-red-500" />
    return <CheckCircle className="text-green-500" />
  }

  const getSeverityColor = (sev) => {
    switch (sev) {
      case 'critical': return 'bg-red-600'
      case 'error': return 'bg-red-500'
      case 'warning': return 'bg-yellow-500'
      default: return 'bg-blue-500'
    }
  }

  return (
    <div>
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-2xl font-bold">Alerts</h1>
        <select
          value={status}
          onChange={(e) => setStatus(e.target.value)}
          className="bg-slate-800 border border-slate-700 rounded-lg px-4 py-2 text-white"
        >
          <option value="">All Alerts</option>
          <option value="firing">Firing</option>
          <option value="resolved">Resolved</option>
        </select>
      </div>

      <div className="space-y-3">
        {alerts.map((alert) => (
          <div key={alert.id} className="bg-slate-800 rounded-lg p-4 border border-slate-700">
            <div className="flex items-start justify-between">
              <div className="flex items-start gap-3">
                {getStatusIcon(alert.status)}
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-semibold">{alert.rule_name}</span>
                    <span className={`px-2 py-0.5 rounded text-xs text-white ${getSeverityColor(alert.severity)}`}>
                      {alert.severity}
                    </span>
                  </div>
                  <p className="text-slate-400 text-sm mt-1">{alert.message}</p>
                  <div className="flex items-center gap-4 text-xs text-slate-500 mt-2">
                    <span className="flex items-center gap-1">
                      <Clock size={12} />
                      Fired: {new Date(alert.fired_at).toLocaleString()}
                    </span>
                    {alert.resolved_at && (
                      <span className="flex items-center gap-1">
                        <CheckCircle size={12} />
                        Resolved: {new Date(alert.resolved_at).toLocaleString()}
                      </span>
                    )}
                    {alert.mttr_minutes && (
                      <span>MTTR: {alert.mttr_minutes.toFixed(0)}min</span>
                    )}
                  </div>
                </div>
              </div>
              {alert.status === 'firing' && (
                <button
                  onClick={() => resolveAlert(alert.id)}
                  className="px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded-lg text-sm"
                >
                  Resolve
                </button>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

export default Alerts