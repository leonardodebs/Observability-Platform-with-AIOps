import { useState, useEffect } from 'react'
import { Search, Filter, AlertCircle, AlertTriangle, Info, Bug } from 'lucide-react'

function Logs() {
  const [logs, setLogs] = useState([])
  const [search, setSearch] = useState('')
  const [severity, setSeverity] = useState('')
  const [service, setService] = useState('')

  useEffect(() => {
    fetchLogs()
  }, [search, severity, service])

  const fetchLogs = async () => {
    try {
      let url = '/api/v1/logs?limit=100'
      if (severity) url += `&severity=${severity}`
      if (service) url += `&service=${service}`
      if (search) url += `&search=${search}`
      
      const res = await fetch(url)
      const data = await res.json()
      setLogs(data)
    } catch (err) {
      console.error('Failed to fetch logs:', err)
      setLogs(generateMockLogs())
    }
  }

  const generateMockLogs = () => {
    const severities = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
    const services = ['api', 'database', 'cache', 'worker']
    return Array.from({ length: 20 }, (_, i) => ({
      id: i,
      timestamp: new Date(Date.now() - i * 60000).toISOString(),
      service: services[Math.floor(Math.random() * services.length)],
      severity: severities[Math.floor(Math.random() * severities.length)],
      message: `Sample log message ${i} - ${Math.random() > 0.5 ? 'error occurred' : 'request processed'}`,
      environment: 'production'
    }))
  }

  const getSeverityColor = (sev) => {
    switch (sev) {
      case 'CRITICAL': return 'text-red-500 bg-red-500/10'
      case 'ERROR': return 'text-red-400 bg-red-400/10'
      case 'WARNING': return 'text-yellow-500 bg-yellow-500/10'
      case 'INFO': return 'text-blue-500 bg-blue-500/10'
      default: return 'text-slate-500 bg-slate-500/10'
    }
  }

  const getSeverityIcon = (sev) => {
    switch (sev) {
      case 'CRITICAL': return <AlertCircle size={14} />
      case 'ERROR': return <AlertCircle size={14} />
      case 'WARNING': return <AlertTriangle size={14} />
      case 'INFO': return <Info size={14} />
      default: return <Bug size={14} />
    }
  }

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">Logs</h1>

      <div className="flex gap-4 mb-6">
        <div className="flex-1 relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" size={20} />
          <input
            type="text"
            placeholder="Search logs..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full bg-slate-800 border border-slate-700 rounded-lg pl-10 pr-4 py-2 text-white"
          />
        </div>
        <select
          value={severity}
          onChange={(e) => setSeverity(e.target.value)}
          className="bg-slate-800 border border-slate-700 rounded-lg px-4 py-2 text-white"
        >
          <option value="">All Severities</option>
          <option value="CRITICAL">Critical</option>
          <option value="ERROR">Error</option>
          <option value="WARNING">Warning</option>
          <option value="INFO">Info</option>
        </select>
        <select
          value={service}
          onChange={(e) => setService(e.target.value)}
          className="bg-slate-800 border border-slate-700 rounded-lg px-4 py-2 text-white"
        >
          <option value="">All Services</option>
          <option value="api">API</option>
          <option value="database">Database</option>
          <option value="cache">Cache</option>
        </select>
      </div>

      <div className="space-y-2">
        {logs.map((log) => (
          <div key={log.id} className="bg-slate-800 rounded-lg p-4 border border-slate-700">
            <div className="flex items-start gap-4">
              <span className={`px-2 py-1 rounded-full text-xs font-medium flex items-center gap-1 ${getSeverityColor(log.severity)}`}>
                {getSeverityIcon(log.severity)}
                {log.severity}
              </span>
              <div className="flex-1">
                <div className="flex items-center gap-2 text-sm text-slate-400 mb-1">
                  <span>{log.service}</span>
                  <span>•</span>
                  <span>{new Date(log.timestamp).toLocaleString()}</span>
                </div>
                <p className="text-white font-mono text-sm">{log.message}</p>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

export default Logs