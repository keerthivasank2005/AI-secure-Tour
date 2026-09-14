import React from 'react'
import { Outlet, Link } from 'react-router-dom'
import { ShieldAlert, Map, Activity, Users, Settings, LogOut } from 'lucide-react'

export default function DashboardLayout() {
  return (
    <div className="flex h-screen bg-gray-900 text-gray-100 overflow-hidden font-sans">
      {/* Sidebar */}
      <aside className="w-64 bg-gray-800 border-r border-gray-700 flex flex-col">
        <div className="p-4 border-b border-gray-700 flex items-center space-x-2">
          <ShieldAlert className="text-red-500" size={24} />
          <span className="text-xl font-bold tracking-wider text-white">SECURE<span className="text-red-500">TOUR</span></span>
        </div>
        
        <nav className="flex-1 p-4 space-y-2">
          <Link to="/dashboard" className="flex items-center space-x-3 px-3 py-2 text-gray-400 hover:bg-gray-700 hover:text-white rounded-md transition-colors">
            <Activity size={20} />
            <span>Command Center</span>
          </Link>
          <Link to="/soc" className="flex items-center space-x-3 px-3 py-2 text-gray-400 hover:bg-gray-700 hover:text-white rounded-md transition-colors">
            <ShieldAlert size={20} />
            <span>SOC Cyber Defense</span>
          </Link>
          <Link to="/simulator" className="flex items-center space-x-3 px-3 py-2 text-gray-400 hover:bg-gray-700 hover:text-white rounded-md transition-colors">
            <Activity size={20} />
            <span>AI Telemetry Simulator</span>
          </Link>
        </nav>

        <div className="p-4 border-t border-gray-700 space-y-2">
          <Link to="#" className="flex items-center space-x-3 px-3 py-2 text-gray-400 hover:bg-gray-700 hover:text-white rounded-md transition-colors">
            <Settings size={20} />
            <span>Settings</span>
          </Link>
          <button className="w-full flex items-center space-x-3 px-3 py-2 text-gray-400 hover:bg-red-500 hover:text-white rounded-md transition-colors">
            <LogOut size={20} />
            <span>Sign Out</span>
          </button>
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="flex-1 flex flex-col overflow-hidden">
        {/* Header bar */}
        <header className="h-14 bg-gray-800 border-b border-gray-700 flex items-center justify-between px-6">
          <h2 className="text-lg font-semibold text-gray-200">Operator Dashboard</h2>
          <div className="flex items-center space-x-4">
            <div className="flex items-center space-x-2">
              <span className="relative flex h-3 w-3">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-green-400 opacity-75"></span>
                <span className="relative inline-flex rounded-full h-3 w-3 bg-green-500"></span>
              </span>
              <span className="text-sm text-gray-400 font-medium">SYSTEM ONLINE</span>
            </div>
            <div className="w-8 h-8 bg-blue-600 rounded-full flex items-center justify-center font-bold">OP</div>
          </div>
        </header>

        {/* Page Content */}
        <div className="flex-1 overflow-y-auto bg-[#0f172a] p-6">
          <Outlet />
        </div>
      </main>
    </div>
  )
}
