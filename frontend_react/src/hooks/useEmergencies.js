import { useState, useEffect } from 'react'
import { supabase } from '../lib/supabase'
import { apiFetch } from '../lib/api'

export function useEmergencies() {
  const [emergencies, setEmergencies] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    // 1. Fetch initial emergencies
    const fetchEmergencies = async () => {
      const { data, error } = await supabase
        .from('emergencies')
        .select(`
          id,
          status,
          emergency_type,
          location,
          battery_level,
          trust_score,
          device_fingerprint,
          created_at,
          profiles(full_name, phone_number)
        `)
        .neq('status', 'RESOLVED')
        .order('created_at', { ascending: false })

      if (error) {
        console.error('Error fetching emergencies:', error)
      } else {
        setEmergencies(data || [])
      }
      setLoading(false)
    }

    fetchEmergencies()

    // 2. Setup Realtime Subscription
    // Use a unique channel name per mount to completely avoid React StrictMode conflicts
    const channelName = `emergencies_changes_${Date.now()}_${Math.floor(Math.random() * 1000)}`
    const channel = supabase
      .channel(channelName)
      .on(
        'postgres_changes',
        {
          event: '*', // Listen to INSERT, UPDATE, DELETE
          schema: 'public',
          table: 'emergencies',
        },
        (payload) => {
          console.log('Realtime Emergency Update:', payload)
          // Re-fetch everything on change for simplicity, 
          // or we could optimistically update the state here.
          fetchEmergencies()
        }
      )
      .subscribe()

    return () => {
      supabase.removeChannel(channel)
    }
  }, [])

  const updateEmergencyStatus = async (id, newStatus, operatorNotes = '') => {
    try {
      const response = await apiFetch(`/emergency/${id}/status`, {
        method: 'PATCH',
        body: JSON.stringify({
          status: newStatus,
          ...(operatorNotes ? { operator_notes: operatorNotes } : {}),
        }),
      })
      if (!response.ok) {
        console.error('Error updating status via API:', response.status)
        return false
      }
      return true
    } catch (error) {
      console.error('Network error updating status:', error)
      return false
    }
  }

  return { emergencies, loading, updateEmergencyStatus }
}
