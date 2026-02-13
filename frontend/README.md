# TripAI Frontend

A modern, beautiful React frontend for the Voice-Driven Intelligent Trip Planner.

## Features

- 🗺️ **Interactive Google Maps** with dark theme styling
- 📍 **Route Visualization** with polyline decoding
- 🎯 **Stop Markers** with info windows
- 🎨 **Modern UI** with glassmorphism and gradient effects
- 🌙 **Dark Theme** optimized for map viewing
- ⚡ **Smooth Animations** powered by Framer Motion

## Screenshots

The UI features:
- Left sidebar with trip planning form
- AI-powered stop instructions input
- Interactive map with route display
- Trip details panel with stop information

## Tech Stack

- **React 18** - UI framework
- **Vite** - Build tool
- **@react-google-maps/api** - Google Maps integration
- **Framer Motion** - Animations
- **Axios** - HTTP client
- **Lucide React** - Icons

## Getting Started

### Prerequisites

- Node.js 18+
- Google Maps API Key (with Maps JavaScript API enabled)
- Backend server running on port 8000

### Installation

1. Install dependencies:
   ```bash
   npm install
   ```

2. Configure environment:
   ```bash
   cp .env.example .env
   ```

3. Edit `.env` with your API keys:
   ```
   VITE_API_URL=http://35.244.2.181:8000/api
   VITE_GOOGLE_MAPS_API_KEY=your_key_here
   ```

4. Start development server:
   ```bash
   npm run dev
   ```

5. Open http://localhost:5173

## Project Structure

```
src/
├── api/
│   └── tripApi.js          # Backend API client
├── components/
│   ├── MapView.jsx         # Google Maps component
│   ├── MapView.css
│   ├── Sidebar.jsx         # Trip planning form
│   ├── Sidebar.css
│   ├── TripDetails.jsx     # Trip summary panel
│   ├── TripDetails.css
│   ├── LoadingOverlay.jsx  # Loading state
│   └── LoadingOverlay.css
├── App.jsx                  # Main app component
├── App.css
├── index.css               # Design system & globals
└── main.jsx                # Entry point
```

## Design System

The app uses a custom CSS design system with:

- **Colors**: Dark theme with purple/cyan accents
- **Typography**: Inter + Space Grotesk fonts
- **Spacing**: Consistent spacing scale
- **Effects**: Glassmorphism, gradients, shadows
- **Animations**: Smooth transitions and micro-interactions

## Usage

1. Enter your **origin** and **destination**
2. Click "AI Stop Planning" to add instructions
3. Type natural language like:
   - "Stop for coffee after 1 hour"
   - "Get gas every 200 km"
   - "Lunch 3 hours in, then coffee 2 hours later"
4. Click **Plan Trip**
5. View your route and stops on the map

## Building for Production

```bash
npm run build
```

Output will be in the `dist/` folder.

## Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `VITE_API_URL` | Backend API URL | Yes |
| `VITE_GOOGLE_MAPS_API_KEY` | Google Maps API Key | Yes |

## License

MIT
