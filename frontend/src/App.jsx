import { useState, useCallback } from 'react';
import { LoadScript } from '@react-google-maps/api';
import MapView from './components/MapView';
import Sidebar from './components/Sidebar';
import TripDetails from './components/TripDetails';
import LoadingOverlay from './components/LoadingOverlay';
import { planTrip } from './api/tripApi';
import './App.css';

const GOOGLE_MAPS_API_KEY = import.meta.env.VITE_GOOGLE_MAPS_API_KEY || '';
const libraries = ['places', 'geometry'];

function App() {
  const [tripData, setTripData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [showDetails, setShowDetails] = useState(false);

  const handlePlanTrip = useCallback(async (formData) => {
    setLoading(true);
    setError(null);

    try {
      const result = await planTrip(formData);
      setTripData(result);
      setShowDetails(true);
    } catch (err) {
      setError(err.message || 'Failed to plan trip');
      console.error('Trip planning error:', err);
    } finally {
      setLoading(false);
    }
  }, []);

  const handleClearTrip = useCallback(() => {
    setTripData(null);
    setShowDetails(false);
    setError(null);
  }, []);

  return (
    <div className="app">
      {GOOGLE_MAPS_API_KEY ? (
        <LoadScript googleMapsApiKey={GOOGLE_MAPS_API_KEY} libraries={libraries}>
          <div className="app-layout">
            {/* Left Sidebar - Trip Planning */}
            <Sidebar
              onPlanTrip={handlePlanTrip}
              onClear={handleClearTrip}
              loading={loading}
              error={error}
              hasTrip={!!tripData}
            />

            {/* Main Map View */}
            <main className="main-content">
              <MapView tripData={tripData} />

              {/* Trip Details Panel */}
              {tripData && showDetails && (
                <TripDetails
                  tripData={tripData}
                  onClose={() => setShowDetails(false)}
                />
              )}
            </main>
          </div>
        </LoadScript>
      ) : (
        <div className="app-layout">
          <Sidebar
            onPlanTrip={handlePlanTrip}
            onClear={handleClearTrip}
            loading={loading}
            error={error}
            hasTrip={!!tripData}
          />
          <main className="main-content">
            <MapView tripData={tripData} noApiKey />
            {tripData && showDetails && (
              <TripDetails
                tripData={tripData}
                onClose={() => setShowDetails(false)}
              />
            )}
          </main>
        </div>
      )}

      {/* Loading Overlay */}
      {loading && <LoadingOverlay />}
    </div>
  );
}

export default App;
