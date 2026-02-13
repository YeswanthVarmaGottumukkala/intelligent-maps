import { useState, useCallback, useMemo, useEffect } from 'react';
import { GoogleMap, Marker, Polyline, InfoWindow, OverlayView } from '@react-google-maps/api';
import { MapPin, Navigation, Coffee, Fuel, UtensilsCrossed, AlertCircle, Map, Satellite, Mountain } from 'lucide-react';
import './MapView.css';

// Decode Google polyline
function decodePolyline(encoded) {
    if (!encoded) return [];

    const points = [];
    let index = 0;
    let lat = 0;
    let lng = 0;

    while (index < encoded.length) {
        let shift = 0;
        let result = 0;
        let byte;

        do {
            byte = encoded.charCodeAt(index++) - 63;
            result |= (byte & 0x1f) << shift;
            shift += 5;
        } while (byte >= 0x20);

        const dlat = result & 1 ? ~(result >> 1) : result >> 1;
        lat += dlat;

        shift = 0;
        result = 0;

        do {
            byte = encoded.charCodeAt(index++) - 63;
            result |= (byte & 0x1f) << shift;
            shift += 5;
        } while (byte >= 0x20);

        const dlng = result & 1 ? ~(result >> 1) : result >> 1;
        lng += dlng;

        points.push({ lat: lat / 1e5, lng: lng / 1e5 });
    }

    return points;
}

// Map styling for dark theme
const mapStyles = [
    { elementType: 'geometry', stylers: [{ color: '#1a1b26' }] },
    { elementType: 'labels.text.stroke', stylers: [{ color: '#1a1b26' }] },
    { elementType: 'labels.text.fill', stylers: [{ color: '#746855' }] },
    {
        featureType: 'administrative.locality',
        elementType: 'labels.text.fill',
        stylers: [{ color: '#d59563' }],
    },
    {
        featureType: 'poi',
        elementType: 'labels.text.fill',
        stylers: [{ color: '#d59563' }],
    },
    {
        featureType: 'poi.park',
        elementType: 'geometry',
        stylers: [{ color: '#263c3f' }],
    },
    {
        featureType: 'poi.park',
        elementType: 'labels.text.fill',
        stylers: [{ color: '#6b9a76' }],
    },
    {
        featureType: 'road',
        elementType: 'geometry',
        stylers: [{ color: '#38414e' }],
    },
    {
        featureType: 'road',
        elementType: 'geometry.stroke',
        stylers: [{ color: '#212a37' }],
    },
    {
        featureType: 'road',
        elementType: 'labels.text.fill',
        stylers: [{ color: '#9ca5b3' }],
    },
    {
        featureType: 'road.highway',
        elementType: 'geometry',
        stylers: [{ color: '#746855' }],
    },
    {
        featureType: 'road.highway',
        elementType: 'geometry.stroke',
        stylers: [{ color: '#1f2835' }],
    },
    {
        featureType: 'road.highway',
        elementType: 'labels.text.fill',
        stylers: [{ color: '#f3d19c' }],
    },
    {
        featureType: 'transit',
        elementType: 'geometry',
        stylers: [{ color: '#2f3948' }],
    },
    {
        featureType: 'transit.station',
        elementType: 'labels.text.fill',
        stylers: [{ color: '#d59563' }],
    },
    {
        featureType: 'water',
        elementType: 'geometry',
        stylers: [{ color: '#17263c' }],
    },
    {
        featureType: 'water',
        elementType: 'labels.text.fill',
        stylers: [{ color: '#515c6d' }],
    },
    {
        featureType: 'water',
        elementType: 'labels.text.stroke',
        stylers: [{ color: '#17263c' }],
    },
];

const mapContainerStyle = {
    width: '100%',
    height: '100%',
};

const defaultCenter = {
    lat: 20.5937,  // Center of India
    lng: 78.9629,
};

// Get icon for stop category
function getCategoryIcon(category) {
    const cat = category?.toLowerCase() || '';
    if (cat.includes('coffee') || cat.includes('cafe')) return Coffee;
    if (cat.includes('gas') || cat.includes('fuel')) return Fuel;
    if (cat.includes('restaurant') || cat.includes('food') || cat.includes('lunch')) return UtensilsCrossed;
    return MapPin;
}

function MapView({ tripData, noApiKey }) {
    const [selectedStop, setSelectedStop] = useState(null);
    const [map, setMap] = useState(null);
    const [mapType, setMapType] = useState('roadmap'); // roadmap, satellite, hybrid, terrain

    const onLoad = useCallback((map) => {
        setMap(map);
    }, []);

    const onUnmount = useCallback(() => {
        setMap(null);
    }, []);

    // Clear selected stop and reset map when tripData is cleared
    useEffect(() => {
        if (!tripData) {
            setSelectedStop(null);
            if (map) {
                map.setCenter(defaultCenter);
                map.setZoom(5);
            }
        }
    }, [tripData, map]);

    // Decode polyline from trip data
    const routePath = useMemo(() => {
        if (!tripData?.final_route?.encoded_polyline && !tripData?.base_route?.encoded_polyline) {
            return [];
        }
        const polyline = tripData.final_route?.encoded_polyline || tripData.base_route?.encoded_polyline;
        return decodePolyline(polyline);
    }, [tripData]);

    // Get bounds from route
    const bounds = useMemo(() => {
        if (!routePath.length || !window.google) return null;

        const bounds = new window.google.maps.LatLngBounds();
        routePath.forEach(point => bounds.extend(point));

        // Also include stops
        tripData?.planned_stops?.forEach(stop => {
            if (stop.place?.coordinates) {
                bounds.extend({
                    lat: stop.place.coordinates.latitude,
                    lng: stop.place.coordinates.longitude,
                });
            }
        });

        return bounds;
    }, [routePath, tripData]);

    // Fit map to bounds when route changes
    useMemo(() => {
        if (map && bounds) {
            map.fitBounds(bounds, { padding: 80 });
        }
    }, [map, bounds]);

    // Get center from trip data
    const center = useMemo(() => {
        if (tripData?.origin?.coordinates) {
            return {
                lat: tripData.origin.coordinates.latitude,
                lng: tripData.origin.coordinates.longitude,
            };
        }
        return defaultCenter;
    }, [tripData]);

    if (noApiKey) {
        return (
            <div className="no-api-key">
                <AlertCircle className="no-api-key-icon" />
                <h3>Google Maps API Key Required</h3>
                <p>
                    To display the map, please add your Google Maps API key to the environment variable{' '}
                    <code>VITE_GOOGLE_MAPS_API_KEY</code>
                </p>
                {tripData && (
                    <div className="no-api-key-data">
                        <p style={{ marginTop: '1rem', color: 'var(--color-success)' }}>
                            ✓ Trip planned successfully! View details in the sidebar.
                        </p>
                    </div>
                )}
            </div>
        );
    }

    return (
        <div className="map-container">
            <GoogleMap
                mapContainerStyle={mapContainerStyle}
                center={center}
                zoom={12}
                onLoad={onLoad}
                onUnmount={onUnmount}
                mapTypeId={mapType}
                options={{
                    styles: mapType === 'roadmap' ? mapStyles : [],
                    disableDefaultUI: false,
                    zoomControl: true,
                    mapTypeControl: false,
                    streetViewControl: false,
                    fullscreenControl: true,
                }}
            >
                {/* Route Polyline */}
                {routePath.length > 0 && (
                    <Polyline
                        path={routePath}
                        options={{
                            strokeColor: '#6366f1',
                            strokeOpacity: 1,
                            strokeWeight: 5,
                            geodesic: true,
                        }}
                    />
                )}

                {/* Origin Marker */}
                {tripData?.origin?.coordinates && (
                    <Marker
                        position={{
                            lat: tripData.origin.coordinates.latitude,
                            lng: tripData.origin.coordinates.longitude,
                        }}
                        icon={{
                            path: window.google?.maps?.SymbolPath?.CIRCLE || 0,
                            scale: 10,
                            fillColor: '#10b981',
                            fillOpacity: 1,
                            strokeColor: '#ffffff',
                            strokeWeight: 3,
                        }}
                        title="Origin"
                    />
                )}

                {/* Destination Marker */}
                {tripData?.destination?.coordinates && (
                    <Marker
                        position={{
                            lat: tripData.destination.coordinates.latitude,
                            lng: tripData.destination.coordinates.longitude,
                        }}
                        icon={{
                            path: window.google?.maps?.SymbolPath?.CIRCLE || 0,
                            scale: 10,
                            fillColor: '#ef4444',
                            fillOpacity: 1,
                            strokeColor: '#ffffff',
                            strokeWeight: 3,
                        }}
                        title="Destination"
                    />
                )}

                {/* Stop Markers with Labels */}
                {tripData?.planned_stops?.map((stop, index) => {
                    if (!stop.place?.coordinates) return null;

                    const position = {
                        lat: stop.place.coordinates.latitude,
                        lng: stop.place.coordinates.longitude,
                    };

                    return (
                        <div key={stop.id || index}>
                            {/* Numbered Marker */}
                            <Marker
                                position={position}
                                label={{
                                    text: String(index + 1),
                                    color: '#ffffff',
                                    fontSize: '12px',
                                    fontWeight: 'bold',
                                }}
                                icon={{
                                    path: window.google?.maps?.SymbolPath?.CIRCLE || 0,
                                    scale: 14,
                                    fillColor: '#f59e0b',
                                    fillOpacity: 1,
                                    strokeColor: '#ffffff',
                                    strokeWeight: 2,
                                    labelOrigin: new window.google.maps.Point(0, 0),
                                }}
                                onClick={() => setSelectedStop(stop)}
                                title={stop.place.name}
                            />

                            {/* Place Name Label */}
                            <OverlayView
                                position={position}
                                mapPaneName={OverlayView.OVERLAY_MOUSE_TARGET}
                            >
                                <div
                                    className="stop-label"
                                    onClick={() => setSelectedStop(stop)}
                                >
                                    <span className="stop-label-name">{stop.place.name}</span>
                                    {stop.place.rating && (
                                        <span className="stop-label-rating">★ {stop.place.rating.toFixed(1)}</span>
                                    )}
                                </div>
                            </OverlayView>
                        </div>
                    );
                })}

                {/* Info Window for selected stop */}
                {selectedStop && selectedStop.place?.coordinates && (
                    <InfoWindow
                        position={{
                            lat: selectedStop.place.coordinates.latitude,
                            lng: selectedStop.place.coordinates.longitude,
                        }}
                        onCloseClick={() => setSelectedStop(null)}
                        options={{ pixelOffset: new window.google.maps.Size(0, -20) }}
                    >
                        <div className="info-window">
                            <h4>{selectedStop.place.name}</h4>
                            <p className="info-category">{selectedStop.category?.replace(/_/g, ' ')}</p>
                            {selectedStop.place.rating && (
                                <p className="info-rating">★ {selectedStop.place.rating.toFixed(1)} ({selectedStop.place.user_ratings_total || 0} reviews)</p>
                            )}
                            {selectedStop.place.address && (
                                <p className="info-address">{selectedStop.place.address}</p>
                            )}
                            {selectedStop.place.is_open_now !== null && (
                                <p className={`info-status ${selectedStop.place.is_open_now ? 'open' : 'closed'}`}>
                                    {selectedStop.place.is_open_now ? '✓ Open Now' : '✗ Closed'}
                                </p>
                            )}
                        </div>
                    </InfoWindow>
                )}
            </GoogleMap>

            {/* Map Type Toggle */}
            <div className="map-type-toggle glass">
                <button
                    className={`map-type-btn ${mapType === 'roadmap' ? 'active' : ''}`}
                    onClick={() => setMapType('roadmap')}
                    title="Map View"
                >
                    <Map size={18} />
                    <span>Map</span>
                </button>
                <button
                    className={`map-type-btn ${mapType === 'satellite' ? 'active' : ''}`}
                    onClick={() => setMapType('satellite')}
                    title="Satellite View"
                >
                    <Satellite size={18} />
                    <span>Satellite</span>
                </button>
                <button
                    className={`map-type-btn ${mapType === 'hybrid' ? 'active' : ''}`}
                    onClick={() => setMapType('hybrid')}
                    title="Hybrid View"
                >
                    <Satellite size={18} />
                    <span>Hybrid</span>
                </button>
                <button
                    className={`map-type-btn ${mapType === 'terrain' ? 'active' : ''}`}
                    onClick={() => setMapType('terrain')}
                    title="Terrain View"
                >
                    <Mountain size={18} />
                    <span>Terrain</span>
                </button>
            </div>

            {/* Map Legend */}
            {tripData && (
                <div className="map-legend glass">
                    <div className="legend-item">
                        <span className="legend-dot origin"></span>
                        <span>Origin</span>
                    </div>
                    <div className="legend-item">
                        <span className="legend-dot destination"></span>
                        <span>Destination</span>
                    </div>
                    {tripData.planned_stops?.length > 0 && (
                        <div className="legend-item">
                            <span className="legend-dot stop"></span>
                            <span>Stops ({tripData.planned_stops.length})</span>
                        </div>
                    )}
                </div>
            )}
        </div>
    );
}

export default MapView;
