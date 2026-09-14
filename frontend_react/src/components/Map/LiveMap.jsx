import React, { useEffect } from 'react'
import { MapContainer, TileLayer, Marker, Popup, useMap } from 'react-leaflet'
import 'leaflet/dist/leaflet.css'
import L from 'leaflet'
import { useEmergencies } from '../../hooks/useEmergencies'

// Fix default icon issue with Leaflet in React
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon-2x.png',
  iconUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon.png',
  shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-shadow.png',
});

// Custom Red SOS Icon
const sosIcon = new L.Icon({
  iconUrl: 'https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-2x-red.png',
  shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-shadow.png',
  iconSize: [25, 41],
  iconAnchor: [12, 41],
  popupAnchor: [1, -34],
  shadowSize: [41, 41]
});

function MapUpdater({ center }) {
  const map = useMap()
  useEffect(() => {
    if (center) {
      map.setView(center, map.getZoom())
    }
  }, [center, map])
  return null
}

export default function LiveMap() {
  const { emergencies } = useEmergencies()
  
  // Default to a central location (e.g., Chennai)
  const defaultCenter = [13.0827, 80.2707]

  return (
    <MapContainer 
      center={defaultCenter} 
      zoom={13} 
      style={{ height: '100%', width: '100%' }}
      className="z-0"
    >
      {/* Dark mode Neo-Cyber styled tiles (using CartoDB Dark Matter) */}
      <TileLayer
        url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>'
      />
      
      {emergencies.map((em) => {
        // PostGIS point format from Supabase is typically { type: 'Point', coordinates: [lng, lat] }
        // We need to check the format. If it's WKB or GeoJSON, we parse it.
        // Assuming the backend sends GeoJSON format for the location column.
        let position = null
        if (em.location && em.location.coordinates) {
           // Leaflet expects [lat, lng], GeoJSON is [lng, lat]
           position = [em.location.coordinates[1], em.location.coordinates[0]]
        } else if (typeof em.location === 'string') {
           // Fallback if it's sent as a string somehow
           // You would parse WKT here, but let's assume [lat, lng] for dummy data
           position = defaultCenter
        }

        if (!position) return null

        return (
          <Marker key={em.id} position={position} icon={sosIcon}>
            <Popup>
              <div className="text-gray-900">
                <strong className="text-red-600 block mb-1">{em.emergency_type}</strong>
                <span className="text-sm">{em.profiles?.full_name} • {em.profiles?.phone_number}</span>
                <br/>
                <span className="text-xs text-gray-500">Status: {em.status}</span>
              </div>
            </Popup>
          </Marker>
        )
      })}
    </MapContainer>
  )
}
