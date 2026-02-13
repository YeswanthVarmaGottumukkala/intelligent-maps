import { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
    X,
    Clock,
    Ruler,
    MapPin,
    Star,
    Navigation,
    Coffee,
    Fuel,
    UtensilsCrossed,
    Building2,
    CheckCircle,
    XCircle,
    Phone,
    Globe,
    ChevronDown,
    ChevronUp,
    DollarSign,
    Route,
    ExternalLink,
    Image
} from 'lucide-react';
import './TripDetails.css';

function formatDuration(seconds) {
    if (!seconds) return '0m';
    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);

    if (hours > 0) {
        return minutes > 0 ? `${hours}h ${minutes}m` : `${hours}h`;
    }
    return `${minutes}m`;
}

function formatDistance(meters) {
    if (!meters) return '0 km';
    const km = meters / 1000;
    return `${km.toFixed(1)} km`;
}

function getCategoryIcon(category) {
    const cat = category?.toLowerCase() || '';
    if (cat.includes('coffee') || cat.includes('cafe')) return Coffee;
    if (cat.includes('gas') || cat.includes('fuel')) return Fuel;
    if (cat.includes('restaurant') || cat.includes('food') || cat.includes('lunch')) return UtensilsCrossed;
    return Building2;
}

function formatPriceLevel(level) {
    if (!level) return null;
    return '$'.repeat(level);
}

function StopCard({ stop, index }) {
    const [expanded, setExpanded] = useState(false);
    const IconComponent = getCategoryIcon(stop.category);
    const placeName = stop.place?.name || 'No place found';
    const hasPlace = !!stop.place;
    const categoryLabel = stop.category?.replace(/_/g, ' ').toLowerCase();

    return (
        <motion.div
            className={`stop-card ${expanded ? 'expanded' : ''} ${!hasPlace ? 'no-place' : ''}`}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: index * 0.1 }}
        >
            {/* Main Header - Always Visible */}
            <div className="stop-header" onClick={() => hasPlace && setExpanded(!expanded)}>
                <div className="stop-number">{index + 1}</div>
                <div className="stop-icon">
                    <IconComponent size={18} />
                </div>
                <div className="stop-title">
                    <span className="stop-name">{placeName}</span>
                    <span className="stop-category-badge">{categoryLabel}</span>
                </div>
                {hasPlace && (
                    <div className="stop-expand-btn">
                        {expanded ? <ChevronUp size={18} /> : <ChevronDown size={18} />}
                    </div>
                )}
            </div>

            {/* Quick Stats Row */}
            {hasPlace && (
                <div className="stop-quick-stats">
                    {stop.place.rating && (
                        <div className="quick-stat">
                            <Star size={14} className="star-icon" />
                            <span>{stop.place.rating.toFixed(1)}</span>
                            {stop.place.user_ratings_total && (
                                <span className="ratings-count">({stop.place.user_ratings_total})</span>
                            )}
                        </div>
                    )}
                    {stop.place.price_level && (
                        <div className="quick-stat price">
                            <DollarSign size={14} />
                            <span>{formatPriceLevel(stop.place.price_level)}</span>
                        </div>
                    )}
                    <div className="quick-stat distance">
                        <Route size={14} />
                        <span>At {formatDistance(stop.trigger_distance_meters)}</span>
                    </div>
                    <div className={`quick-stat status ${stop.place.is_open_now ? 'open' : stop.place.is_open_now === false ? 'closed' : ''}`}>
                        {stop.place.is_open_now === true && <><CheckCircle size={14} /> Open</>}
                        {stop.place.is_open_now === false && <><XCircle size={14} /> Closed</>}
                    </div>
                </div>
            )}

            {/* Expanded Details */}
            <AnimatePresence>
                {expanded && hasPlace && (
                    <motion.div
                        className="stop-expanded-details"
                        initial={{ height: 0, opacity: 0 }}
                        animate={{ height: 'auto', opacity: 1 }}
                        exit={{ height: 0, opacity: 0 }}
                        transition={{ duration: 0.2 }}
                    >
                        {/* Address */}
                        {stop.place.address && (
                            <div className="detail-row">
                                <MapPin size={16} />
                                <span>{stop.place.address}</span>
                            </div>
                        )}

                        {/* Phone */}
                        {stop.place.phone_number && (
                            <div className="detail-row">
                                <Phone size={16} />
                                <a href={`tel:${stop.place.phone_number}`}>{stop.place.phone_number}</a>
                            </div>
                        )}

                        {/* Website */}
                        {stop.place.website && (
                            <div className="detail-row">
                                <Globe size={16} />
                                <a href={stop.place.website} target="_blank" rel="noopener noreferrer">
                                    Visit Website <ExternalLink size={12} />
                                </a>
                            </div>
                        )}

                        {/* Detour Info */}
                        {stop.place.detour_distance_meters && (
                            <div className="detail-row detour">
                                <Navigation size={16} />
                                <span>Detour: {formatDistance(stop.place.detour_distance_meters)}</span>
                            </div>
                        )}

                        {/* Place Types */}
                        {stop.place.types && stop.place.types.length > 0 && (
                            <div className="detail-types">
                                {stop.place.types.slice(0, 5).map((type, i) => (
                                    <span key={i} className="type-tag">{type.replace(/_/g, ' ')}</span>
                                ))}
                            </div>
                        )}

                        {/* Trigger Time */}
                        <div className="detail-row trigger-info">
                            <Clock size={16} />
                            <span>Reach at ~{formatDuration(stop.trigger_time_seconds)} into trip</span>
                        </div>

                        {/* Alternatives */}
                        {stop.alternatives && stop.alternatives.length > 0 && (
                            <div className="alternatives-section">
                                <h5>Alternatives Nearby</h5>
                                <div className="alternatives-list">
                                    {stop.alternatives.map((alt, i) => (
                                        <div key={i} className="alternative-item">
                                            <span className="alt-name">{alt.name}</span>
                                            <div className="alt-info">
                                                {alt.rating && (
                                                    <span className="alt-rating">
                                                        <Star size={12} /> {alt.rating.toFixed(1)}
                                                    </span>
                                                )}
                                                {alt.is_open_now !== null && (
                                                    <span className={`alt-status ${alt.is_open_now ? 'open' : 'closed'}`}>
                                                        {alt.is_open_now ? 'Open' : 'Closed'}
                                                    </span>
                                                )}
                                            </div>
                                        </div>
                                    ))}
                                </div>
                            </div>
                        )}
                    </motion.div>
                )}
            </AnimatePresence>

            {/* No Place Found Warning */}
            {!hasPlace && (
                <div className="no-place-warning">
                    <span>No matching place found at this location</span>
                    <span className="trigger-info">Trigger: {formatDistance(stop.trigger_distance_meters)} from start</span>
                </div>
            )}
        </motion.div>
    );
}

function TripDetails({ tripData, onClose }) {
    if (!tripData) return null;

    const route = tripData.final_route || tripData.base_route;
    const hasWaypoints = tripData.planned_stops?.some(s => s.place);

    return (
        <motion.div
            className="trip-details glass"
            initial={{ x: '100%', opacity: 0 }}
            animate={{ x: 0, opacity: 1 }}
            exit={{ x: '100%', opacity: 0 }}
            transition={{ type: 'spring', damping: 25, stiffness: 200 }}
        >
            {/* Header */}
            <div className="details-header">
                <h3>Trip Summary</h3>
                <button className="close-btn" onClick={onClose}>
                    <X size={20} />
                </button>
            </div>

            {/* Route Overview */}
            <div className="route-overview">
                <div className="route-endpoints">
                    <div className="endpoint">
                        <span className="endpoint-dot origin"></span>
                        <div className="endpoint-info">
                            <span className="endpoint-label">From</span>
                            <span className="endpoint-name">{tripData.origin?.name || tripData.origin?.address}</span>
                        </div>
                    </div>
                    <div className="route-connector">
                        <div className="connector-line"></div>
                        {tripData.planned_stops?.length > 0 && (
                            <span className="connector-stops">
                                {tripData.planned_stops.length} stop{tripData.planned_stops.length > 1 ? 's' : ''}
                            </span>
                        )}
                    </div>
                    <div className="endpoint">
                        <span className="endpoint-dot destination"></span>
                        <div className="endpoint-info">
                            <span className="endpoint-label">To</span>
                            <span className="endpoint-name">{tripData.destination?.name || tripData.destination?.address}</span>
                        </div>
                    </div>
                </div>

                {/* Route Type Indicator */}
                {hasWaypoints && (
                    <div className="route-type-badge">
                        <Route size={14} />
                        <span>Route includes all stops</span>
                    </div>
                )}

                {/* Stats */}
                <div className="route-stats">
                    <div className="stat">
                        <Clock className="stat-icon" size={20} />
                        <div className="stat-content">
                            <span className="stat-value">{formatDuration(tripData.total_duration_seconds)}</span>
                            <span className="stat-label">Duration</span>
                        </div>
                    </div>
                    <div className="stat">
                        <Ruler className="stat-icon" size={20} />
                        <div className="stat-content">
                            <span className="stat-value">{formatDistance(tripData.total_distance_meters)}</span>
                            <span className="stat-label">Distance</span>
                        </div>
                    </div>
                    <div className="stat">
                        <MapPin className="stat-icon" size={20} />
                        <div className="stat-content">
                            <span className="stat-value">{tripData.total_stops || 0}</span>
                            <span className="stat-label">Stops</span>
                        </div>
                    </div>
                </div>
            </div>

            {/* Planned Stops */}
            {tripData.planned_stops?.length > 0 && (
                <div className="stops-section">
                    <h4>Planned Stops</h4>
                    <p className="stops-hint">Click on a stop to see full details</p>
                    <div className="stops-list">
                        {tripData.planned_stops.map((stop, index) => (
                            <StopCard key={stop.id || index} stop={stop} index={index} />
                        ))}
                    </div>
                </div>
            )}

            {/* No Stops Message */}
            {(!tripData.planned_stops || tripData.planned_stops.length === 0) && (
                <div className="no-stops">
                    <Navigation size={40} />
                    <p>Direct route with no planned stops</p>
                    <span>Add stop instructions to plan breaks along your route</span>
                </div>
            )}
        </motion.div>
    );
}

export default TripDetails;
