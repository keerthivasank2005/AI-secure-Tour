import React, { useState, useEffect } from 'react'
import { ShieldAlert, Activity, Crosshair, AlertTriangle } from 'lucide-react'

export default function SOC() {
  const [riskScore, setRiskScore] = useState(12)
  const [logs, setLogs] = useState([])

  useEffect(() => {
    // Mocking real-time SOC logs
    setLogs([
      { id: 1, time: new Date().toLocaleTimeString(), type: 'HONEYTOKEN_TRIGGER', source: '192.168.1.45', severity: 'HIGH', details: 'Attempted access to /api/internal/debug-keys' },
      { id: 2, time: new Date(Date.now() - 50000).toLocaleTimeString(), type: 'GPS_SPOOF', source: 'Tourist_Device_88', severity: 'CRITICAL', details: 'Impossible travel: 50km in 2 seconds (Teleportation)' },
      { id: 3, time: new Date(Date.now() - 150000).toLocaleTimeString(), type: 'RATE_LIMIT', source: '104.28.19.12', severity: 'WARNING', details: 'Excessive requests to /auth/login' },
    ])
  }, [])

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <h2 className="text-2xl font-bold text-white flex items-center">
          <ShieldAlert className="mr-2 text-red-500" />
          SOC Cyber Defense Dashboard
        </h2>
        <div className="bg-gray-800 border border-gray-700 px-4 py-2 rounded flex items-center space-x-3">
          <span className="text-gray-400 text-sm">System Security Posture:</span>
          <span className={`font-bold ${riskScore < 20 ? 'text-green-500' : 'text-red-500'}`}>
            {riskScore < 20 ? 'NOMINAL' : 'ELEVATED RISK'}
          </span>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* Risk Meter */}
        <div className="bg-gray-800 rounded-lg p-6 border border-gray-700 shadow-xl flex flex-col items-center justify-center">
          <Activity size={48} className={riskScore > 50 ? 'text-red-500' : 'text-green-500'} />
          <div className="text-4xl font-black text-white mt-4">{riskScore}/100</div>
          <div className="text-gray-400 text-sm mt-1">Live Threat Score</div>
        </div>

        {/* Honeytoken Stats */}
        <div className="bg-gray-800 rounded-lg p-6 border border-gray-700 shadow-xl flex flex-col items-center justify-center">
          <Crosshair size={48} className="text-amber-500" />
          <div className="text-4xl font-black text-white mt-4">1</div>
          <div className="text-gray-400 text-sm mt-1">Active Honeytoken Traps Sprung</div>
        </div>

        {/* GPS Integrity */}
        <div className="bg-gray-800 rounded-lg p-6 border border-gray-700 shadow-xl flex flex-col items-center justify-center">
          <AlertTriangle size={48} className="text-red-500" />
          <div className="text-4xl font-black text-white mt-4">1</div>
          <div className="text-gray-400 text-sm mt-1">GPS Spoofing Events (24h)</div>
        </div>
      </div>

      {/* Security Audit Log */}
      <div className="bg-gray-800 rounded-lg border border-gray-700 shadow-xl overflow-hidden">
        <div className="p-4 border-b border-gray-700 bg-gray-800/50">
          <h3 className="font-semibold text-gray-200">Real-time Threat Audit Log</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm text-gray-400">
            <thead className="bg-gray-900 text-gray-300">
              <tr>
                <th className="px-4 py-3 font-medium">Timestamp</th>
                <th className="px-4 py-3 font-medium">Threat Type</th>
                <th className="px-4 py-3 font-medium">Source / Actor</th>
                <th className="px-4 py-3 font-medium">Severity</th>
                <th className="px-4 py-3 font-medium">Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-700">
              {logs.map((log) => (
                <tr key={log.id} className="hover:bg-gray-700/50 transition-colors">
                  <td className="px-4 py-3 whitespace-nowrap">{log.time}</td>
                  <td className="px-4 py-3 font-mono text-xs">{log.type}</td>
                  <td className="px-4 py-3">{log.source}</td>
                  <td className="px-4 py-3">
                    <span className={`px-2 py-1 rounded text-xs border font-semibold ${
                      log.severity === 'CRITICAL' ? 'bg-red-500/20 text-red-400 border-red-500/30' :
                      log.severity === 'HIGH' ? 'bg-orange-500/20 text-orange-400 border-orange-500/30' :
                      'bg-amber-500/20 text-amber-400 border-amber-500/30'
                    }`}>
                      {log.severity}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-gray-300">{log.details}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
