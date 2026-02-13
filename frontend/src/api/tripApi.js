import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || '/api';

const api = axios.create({
    baseURL: API_BASE_URL,
    headers: {
        'Content-Type': 'application/json',
    },
    timeout: 120000, // 2 minutes for complex trip planning with many stops
});

/**
 * Plan a trip with optional natural language instructions
 */
export async function planTrip({ origin, destination, instructions }) {
    try {
        const response = await api.post('/trip/plan', {
            origin,
            destination,
            instructions: instructions || null,
            travel_mode: 'DRIVE',
        });

        return response.data;
    } catch (error) {
        if (error.response) {
            throw new Error(error.response.data.detail || 'Failed to plan trip');
        }
        throw new Error('Network error. Please check your connection.');
    }
}

/**
 * Parse intent from natural language
 */
export async function parseIntent(text) {
    try {
        const response = await api.post('/trip/parse-intent', { text });
        return response.data;
    } catch (error) {
        if (error.response) {
            throw new Error(error.response.data.detail || 'Failed to parse instructions');
        }
        throw new Error('Network error. Please check your connection.');
    }
}

/**
 * Compute route between two points
 */
export async function computeRoute({ origin, destination, waypoints }) {
    try {
        const response = await api.post('/routes/compute', {
            origin,
            destination,
            waypoints,
        });
        return response.data;
    } catch (error) {
        if (error.response) {
            throw new Error(error.response.data.detail || 'Failed to compute route');
        }
        throw new Error('Network error. Please check your connection.');
    }
}

/**
 * Geocode an address
 */
export async function geocodeAddress(address) {
    try {
        const response = await api.post('/routes/geocode', { address });
        return response.data;
    } catch (error) {
        if (error.response) {
            throw new Error(error.response.data.detail || 'Failed to geocode address');
        }
        throw new Error('Network error. Please check your connection.');
    }
}

export default api;
