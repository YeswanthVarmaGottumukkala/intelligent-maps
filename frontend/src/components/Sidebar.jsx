import { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
    Navigation,
    MapPin,
    Mic,
    MicOff,
    Send,
    RotateCcw,
    Sparkles,
    ChevronDown,
    ChevronUp,
    Route,
    Clock,
    Ruler
} from 'lucide-react';
import './Sidebar.css';

function Sidebar({ onPlanTrip, onClear, loading, error, hasTrip }) {
    const [origin, setOrigin] = useState('');
    const [destination, setDestination] = useState('');
    const [instructions, setInstructions] = useState('');
    const [showAdvanced, setShowAdvanced] = useState(false);

    const handleSubmit = (e) => {
        e.preventDefault();
        if (!origin || !destination) return;

        onPlanTrip({
            origin,
            destination,
            instructions: instructions.trim() || null,
        });
    };

    const handleClear = () => {
        setOrigin('');
        setDestination('');
        setInstructions('');
        onClear();
    };

    const exampleInstructions = [
        "Stop for coffee after 1 hour",
        "Get gas every 200 km",
        "Lunch stop after 3 hours, then coffee 2 hours later",
        "Take a break every 2 hours",
    ];

    const handleExampleClick = (example) => {
        setInstructions(example);
    };

    return (
        <aside className="sidebar glass">
            {/* Header */}
            <div className="sidebar-header">
                <div className="logo">
                    <div className="logo-icon">
                        <Route size={24} />
                    </div>
                    <div className="logo-text">
                        <h1>TripAI</h1>
                        <span>Intelligent Route Planner</span>
                    </div>
                </div>
            </div>

            {/* Form */}
            <form onSubmit={handleSubmit} className="trip-form">
                {/* Origin Input */}
                <div className="input-group">
                    <label htmlFor="origin">
                        <span className="input-dot origin"></span>
                        Starting Point
                    </label>
                    <div className="input-wrapper">
                        <input
                            id="origin"
                            type="text"
                            placeholder="Enter origin address..."
                            value={origin}
                            onChange={(e) => setOrigin(e.target.value)}
                            required
                        />
                        <MapPin className="input-icon" size={18} />
                    </div>
                </div>

                {/* Destination Input */}
                <div className="input-group">
                    <label htmlFor="destination">
                        <span className="input-dot destination"></span>
                        Destination
                    </label>
                    <div className="input-wrapper">
                        <input
                            id="destination"
                            type="text"
                            placeholder="Enter destination address..."
                            value={destination}
                            onChange={(e) => setDestination(e.target.value)}
                            required
                        />
                        <Navigation className="input-icon" size={18} />
                    </div>
                </div>

                {/* Route Line Visual */}
                <div className="route-line">
                    <div className="route-line-segment"></div>
                </div>

                {/* Instructions Toggle */}
                <button
                    type="button"
                    className="advanced-toggle"
                    onClick={() => setShowAdvanced(!showAdvanced)}
                >
                    <Sparkles size={18} />
                    <span>AI Stop Planning</span>
                    {showAdvanced ? <ChevronUp size={18} /> : <ChevronDown size={18} />}
                </button>

                {/* Instructions Section */}
                <AnimatePresence>
                    {showAdvanced && (
                        <motion.div
                            className="instructions-section"
                            initial={{ height: 0, opacity: 0 }}
                            animate={{ height: 'auto', opacity: 1 }}
                            exit={{ height: 0, opacity: 0 }}
                            transition={{ duration: 0.3 }}
                        >
                            <div className="input-group">
                                <label htmlFor="instructions">
                                    <Mic size={16} />
                                    Describe your stops
                                </label>
                                <textarea
                                    id="instructions"
                                    placeholder="e.g., Stop for coffee after 1 hour, then lunch 2 hours later..."
                                    value={instructions}
                                    onChange={(e) => setInstructions(e.target.value)}
                                    rows={3}
                                />
                            </div>

                            {/* Example Chips */}
                            <div className="example-chips">
                                <span className="chips-label">Try:</span>
                                <div className="chips-container">
                                    {exampleInstructions.map((example, index) => (
                                        <button
                                            key={index}
                                            type="button"
                                            className="chip"
                                            onClick={() => handleExampleClick(example)}
                                        >
                                            {example}
                                        </button>
                                    ))}
                                </div>
                            </div>
                        </motion.div>
                    )}
                </AnimatePresence>

                {/* Error Message */}
                <AnimatePresence>
                    {error && (
                        <motion.div
                            className="error-message"
                            initial={{ opacity: 0, y: -10 }}
                            animate={{ opacity: 1, y: 0 }}
                            exit={{ opacity: 0, y: -10 }}
                        >
                            {error}
                        </motion.div>
                    )}
                </AnimatePresence>

                {/* Actions */}
                <div className="form-actions">
                    <button
                        type="submit"
                        className="btn btn-primary"
                        disabled={loading || !origin || !destination}
                    >
                        {loading ? (
                            <>
                                <span className="spinner"></span>
                                Planning...
                            </>
                        ) : (
                            <>
                                <Send size={18} />
                                Plan Trip
                            </>
                        )}
                    </button>

                    {(hasTrip || origin || destination || instructions) && (
                        <button
                            type="button"
                            className="btn btn-secondary"
                            onClick={handleClear}
                        >
                            <RotateCcw size={18} />
                            Clear
                        </button>
                    )}
                </div>
            </form>

            {/* Quick Stats */}
            <div className="sidebar-footer">
                <div className="quick-info">
                    <div className="info-item">
                        <Clock size={16} />
                        <span>Real-time traffic</span>
                    </div>
                    <div className="info-item">
                        <Ruler size={16} />
                        <span>Route-aware stops</span>
                    </div>
                </div>
                <p className="powered-by">
                    Powered by Google Maps & OpenAI
                </p>
            </div>
        </aside>
    );
}

export default Sidebar;
