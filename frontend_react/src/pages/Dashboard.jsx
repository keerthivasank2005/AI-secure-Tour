import React from 'react'
import LiveMap from '../components/Map/LiveMap'
import IncidentQueue from '../components/SOS/IncidentQueue'
import { useEmergencies } from '../hooks/useEmergencies'

export default function Dashboard() {
  const { emergencies } = useEmergencies()
  const activeCount = emergencies.filter(e => e.status !== 'RESOLVED').length

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 h-full">
      {/* Map Column (takes up 2/3 of the space on large screens) */}
      <div className="lg:col-span-2 bg-gray-800 rounded-lg border border-gray-700 shadow-xl overflow-hidden flex flex-col">
        <div className="p-4 border-b border-gray-700 flex justify-between items-center bg-gray-800/50">
          <h3 className="font-semibold text-gray-200">Live Geospatial Monitor</h3>
          <div className="flex gap-2 text-xs">
            <span className="px-2 py-1 rounded bg-green-500/20 text-green-400 border border-green-500/30">Safe</span>
            <span className="px-2 py-1 rounded bg-amber-500/20 text-amber-400 border border-amber-500/30">Warning</span>
            <span className="px-2 py-1 rounded bg-red-500/20 text-red-400 border border-red-500/30">Critical</span>
          </div>
        </div>
        <div className="flex-1 bg-gray-900 relative z-0">
          <LiveMap />
        </div>
      </div>

      {/* Triage Queue Column */}
      <div className="bg-gray-800 rounded-lg border border-gray-700 shadow-xl flex flex-col h-full overflow-hidden">
        <div className="p-4 border-b border-gray-700 bg-gray-800/50">
          <h3 className="font-semibold text-gray-200 flex items-center justify-between">
            <span>Incident Queue</span>
            <span className="bg-red-500 text-white text-xs px-2 py-0.5 rounded-full">{activeCount} Active</span>
          </h3>
        </div>
        <div className="flex-1 p-4 overflow-y-auto">
          <IncidentQueue />
        </div>
      </div>
    </div>
  )
}
