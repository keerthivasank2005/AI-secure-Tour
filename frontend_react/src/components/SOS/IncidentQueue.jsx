import React from 'react'
import { useEmergencies } from '../../hooks/useEmergencies'
import IncidentCard from './IncidentCard'

export default function IncidentQueue() {
  const { emergencies, loading, updateEmergencyStatus } = useEmergencies()

  if (loading) {
    return (
      <div className="flex-1 flex items-center justify-center text-gray-500">
        <div className="animate-pulse">Loading active emergencies...</div>
      </div>
    )
  }

  if (emergencies.length === 0) {
    return (
      <div className="text-center text-gray-500 py-8">
        <p>No active emergencies</p>
        <p className="text-sm mt-1">All clear across all sectors.</p>
      </div>
    )
  }

  return (
    <div className="space-y-4">
      {emergencies.map((emergency) => (
        <IncidentCard 
          key={emergency.id} 
          emergency={emergency} 
          onUpdateStatus={updateEmergencyStatus} 
        />
      ))}
    </div>
  )
}
