// Leaflet Interactive Map & Geospatial Layer Controller
class MapManager {
    constructor(containerId = 'map') {
        this.containerId = containerId;
        this.map = null;
        this.userMarker = null;
        this.zoneLayers = [];
        this.heatmapLayer = null;
        this.currentCoords = [13.0600, 80.2500]; // Default Chennai
    }

    init() {
        if (this.map) return;

        // Dark Theme OpenStreetMap / CartoDB Dark Matter
        this.map = L.map(this.containerId, {
            center: this.currentCoords,
            zoom: 14,
            zoomControl: false
        });

        L.control.zoom({ position: 'bottomright' }).addTo(this.map);

        L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
            attribution: '&copy; <a href="https://carto.com/">CARTO</a> &copy; OpenStreetMap',
            subdomains: 'abcd',
            maxZoom: 19
        }).addTo(this.map);

        this.initUserMarker();
        this.loadRiskZones();
    }

    initUserMarker() {
        const pulseIcon = L.divIcon({
            className: 'user-pulse-marker',
            html: `
                <div style="position:relative; width:24px; height:24px;">
                    <div style="position:absolute; inset:0; background:#06B6D4; border-radius:50%; box-shadow:0 0 12px #06B6D4;"></div>
                    <div style="position:absolute; inset:-8px; border:2px solid #22D3EE; border-radius:50%; animation:radarRipple 1.8s infinite;"></div>
                </div>
            `,
            iconSize: [24, 24],
            iconAnchor: [12, 12]
        });

        this.userMarker = L.marker(this.currentCoords, { icon: pulseIcon }).addTo(this.map);
        this.userMarker.bindPopup(`<b>Keerthi (Tourist)</b><br>Live Telemetry Active<br>GPS Integrity: High`);
    }

    setUserLocation(lat, lon, zoom = false) {
        this.currentCoords = [lat, lon];
        if (this.userMarker) {
            this.userMarker.setLatLng([lat, lon]);
        }
        if (zoom && this.map) {
            this.map.panTo([lat, lon], { animate: true });
        }
    }

    async loadRiskZones() {
        try {
            const zones = await ApiService.getRiskZones();
            this.clearZones();

            zones.forEach(zone => {
                const coords = zone.coordinates || [];
                if (coords.length > 0) {
                    let color = '#06B6D4';
                    let fillColor = '#06B6D4';
                    let fillOpacity = 0.22;

                    if (zone.zone_type === 'SAFE_HAVEN') {
                        color = '#10B981';
                        fillColor = '#10B981';
                        fillOpacity = 0.25;
                    } else if (zone.zone_type === 'WARNING') {
                        color = '#F59E0B';
                        fillColor = '#F59E0B';
                        fillOpacity = 0.28;
                    } else if (zone.zone_type === 'HIGH_RISK' || zone.zone_type === 'CRITICAL_DANGER') {
                        color = '#EF4444';
                        fillColor = '#EF4444';
                        fillOpacity = 0.35;
                    }

                    const polygon = L.polygon(coords, {
                        color: color,
                        fillColor: fillColor,
                        fillOpacity: fillOpacity,
                        weight: 2
                    }).addTo(this.map);

                    polygon.bindPopup(`
                        <div style="color:#0F172A; font-family:sans-serif;">
                            <b style="font-size:14px;">${zone.name}</b><br>
                            <span style="display:inline-block; margin-top:4px; font-weight:bold; color:${color}; font-size:11px;">
                                ${zone.zone_type} (Base Risk: ${zone.base_risk}/100)
                            </span><br>
                            <p style="font-size:12px; margin-top:4px;">${zone.description || ''}</p>
                            <small style="color:#64748B;">Night Multiplier: ${zone.night_risk_multiplier}x</small>
                        </div>
                    `);

                    this.zoneLayers.push(polygon);
                }
            });
        } catch (err) {
            console.error('Failed to load risk zones:', err);
        }
    }

    clearZones() {
        this.zoneLayers.forEach(layer => this.map.removeLayer(layer));
        this.zoneLayers = [];
    }

    addEmergencyMarker(lat, lon, touristName, emgId) {
        const sosIcon = L.divIcon({
            className: 'sos-map-marker',
            html: `
                <div style="position:relative; width:30px; height:30px;">
                    <div style="position:absolute; inset:0; background:#EF4444; border-radius:50%; box-shadow:0 0 20px #EF4444; display:flex; align-items:center; justify-content:center; color:white; font-size:14px; font-weight:bold;">!</div>
                    <div style="position:absolute; inset:-12px; border:2px solid #EF4444; border-radius:50%; animation:sosPulseRing 1.4s infinite;"></div>
                </div>
            `,
            iconSize: [30, 30],
            iconAnchor: [15, 15]
        });

        const emgMarker = L.marker([lat, lon], { icon: sosIcon }).addTo(this.map);
        emgMarker.bindPopup(`<b>🚨 ACTIVE SOS #${emgId}</b><br>Tourist: ${touristName}`).openPopup();
        return emgMarker;
    }
}

window.mapManager = new MapManager();
