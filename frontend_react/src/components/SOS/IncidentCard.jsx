import React from 'react'
import { AlertCircle, Shield, Battery, CheckCircle, Clock } from 'lucide-react'

export default function IncidentCard({ emergency, onUpdateStatus }) {
  const getStatusColor = (status) => {
    switch (status) {
      case 'NEW': return 'bg-red-500/20 text-red-400 border-red-500/30'
      case 'ACKNOWLEDGED': return 'bg-amber-500/20 text-amber-400 border-amber-500/30'
      case 'RESPONDING': return 'bg-blue-500/20 text-blue-400 border-blue-500/30'
      case 'RESOLVED': return 'bg-green-500/20 text-green-400 border-green-500/30'
      default: return 'bg-gray-500/20 text-gray-400 border-gray-500/30'
    }
  }

  const profile = emergency.profiles || {}
  const name = profile.full_name || 'Unknown Tourist'
  const phone = profile.phone_number || 'No Phone'

  return (
    <div className="bg-gray-800 rounded-lg p-4 border border-gray-700 shadow-sm relative overflow-hidden group">
      {/* High-confidence indicator */}
      {emergency.trust_score > 0.8 && (
        <div className="absolute top-0 right-0 p-1 bg-red-600 rounded-bl-lg flex items-center shadow-lg">
          <Shield size={12} className="text-white mr-1" />
          <span className="text-[10px] font-bold text-white uppercase tracking-wider">Verified</span>
        </div>
      )}

      <div className="flex justify-between items-start mb-3">
        <div>
          <h4 className="font-bold text-gray-100 flex items-center">
            {emergency.emergency_type}
          </h4>
          <p className="text-sm text-gray-400 mt-1">{name} • {phone}</p>
        </div>
        <span className={`px-2 py-1 rounded text-xs border font-semibold ${getStatusColor(emergency.status)}`}>
          {emergency.status}
        </span>
      </div>

      <div className="flex items-center space-x-4 text-sm text-gray-400 mb-4">
        <div className="flex items-center">
          <Clock size={14} className="mr-1 text-gray-500" />
          {new Date(emergency.created_at).toLocaleTimeString()}
        </div>
        <div className="flex items-center">
          <Battery size={14} className="mr-1 text-green-500" />
          {emergency.battery_level}%
        </div>
      </div>

      <div className="flex gap-2">
        {emergency.status === 'NEW' && (
          <button 
            onClick={() => onUpdateStatus(emergency.id, 'ACKNOWLEDGED')}
            className="flex-1 bg-amber-600 hover:bg-amber-700 text-white py-1.5 rounded text-sm transition-colors"
          >
            Acknowledge
          </button>
        )}
        {(emergency.status === 'ACKNOWLEDGED' || emergency.status === 'NEW') && (
          <button 
            onClick={() => onUpdateStatus(emergency.id, 'RESPONDING')}
            className="flex-1 bg-blue-600 hover:bg-blue-700 text-white py-1.5 rounded text-sm transition-colors"
          >
            Dispatch Help
          </button>
        )}
        {emergency.status === 'RESPONDING' && (
          <button 
            onClick={() => onUpdateStatus(emergency.id, 'RESOLVED')}
            className="flex-1 bg-green-600 hover:bg-green-700 text-white py-1.5 rounded flex items-center justify-center text-sm transition-colors"
          >
            <CheckCircle size={16} className="mr-1" /> Resolve
          </button>
        )}
      </div>
    </div>
  )
}
