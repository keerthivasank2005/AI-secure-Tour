import { useState, useEffect } from 'react'
import { supabase } from '../lib/supabase'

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
    const channel = supabase
      .channel('public:emergencies')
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

  const updateEmergencyStatus = async (id, newStatus) => {
    const { error } = await supabase
      .from('emergencies')
      .update({ status: newStatus })
      .eq('id', id)
      
    if (error) {
      console.error('Error updating status:', error)
      return false
    }
    return true
  }

  return { emergencies, loading, updateEmergencyStatus }
}
