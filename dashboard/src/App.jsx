import { useState, useEffect } from 'react'
import { BrowserRouter, Routes, Route, Link, useLocation } from 'react-router-dom'
import { Activity, FileText, Bell, Brain, LayoutDashboard, Settings } from 'lucide-react'
import Dashboard from './pages/Dashboard'
import Metrics from './pages/Metrics'
import Logs from './pages/Logs'
import Alerts from './pages/Alerts'
import Insights from './pages/Insights'

function Sidebar() {
  const location = useLocation()
  
  const navItems = [
    { path: '/', icon: LayoutDashboard, label: 'Dashboard' },
    { path: '/metrics', icon: Activity, label: 'Metrics' },
    { path: '/logs', icon: FileText, label: 'Logs' },
    { path: '/alerts', icon: Bell, label: 'Alerts' },
    { path: '/insights', icon: Brain, label: 'AI Insights' },
  ]

  return (
    <aside className="w-64 bg-slate-900 border-r border-slate-800 min-h-screen">
      <div className="p-6">
        <h1 className="text-2xl font-bold text-white flex items-center gap-2">
          <Activity className="text-blue-500" />
          ObserveIQ
        </h1>
      </div>
      <nav className="mt-4">
        {navItems.map(item => (
          <Link
            key={item.path}
            to={item.path}
            className={`flex items-center gap-3 px-6 py-3 text-sm ${
              location.pathname === item.path
                ? 'bg-blue-600 text-white border-r-2 border-blue-500'
                : 'text-slate-400 hover:text-white hover:bg-slate-800'
            }`}
          >
            <item.icon size={20} />
            {item.label}
          </Link>
        ))}
      </nav>
    </aside>
  )
}

function App() {
  return (
    <BrowserRouter>
      <div className="flex">
        <Sidebar />
        <main className="flex-1 p-6">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/metrics" element={<Metrics />} />
            <Route path="/logs" element={<Logs />} />
            <Route path="/alerts" element={<Alerts />} />
            <Route path="/insights" element={<Insights />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  )
}

export default App