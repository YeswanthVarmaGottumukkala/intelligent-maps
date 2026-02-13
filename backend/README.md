# Voice-Driven Intelligent Trip Planner

A production-grade AI-driven backend system for intelligent trip planning that accepts natural language driving instructions and returns optimized routes with intelligent waypoints.

## 🎯 Features

- **Natural Language Processing**: Accepts free-form text instructions like "Stop for coffee after 2 hours, then lunch 100km later"
- **AI Intent Extraction**: Uses OpenAI to parse instructions into structured stop intents
- **Route-Aware Calculations**: All distance/time calculations are based on actual route polylines, not straight-line distances
- **Dynamic Stop Resolution**: Supports multiple trigger types (time-based, distance-based, periodic)
- **Smart Place Ranking**: Ranks POIs based on detour distance, rating, popularity, and open status
- **Route Rebuilding**: Automatically rebuilds routes with optimized waypoints

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         API Layer                                │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐        │
│  │  /trip   │  │ /routes  │  │ /places  │  │   /ai    │        │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬─────┘        │
└───────┼─────────────┼─────────────┼─────────────┼───────────────┘
        │             │             │             │
┌───────┼─────────────┼─────────────┼─────────────┼───────────────┐
│       │         Core Layer        │             │               │
│  ┌────┴─────┐  ┌──────────┐  ┌───┴────┐  ┌────┴─────┐         │
│  │  Trip    │  │  Route   │  │Trigger │  │  Place   │         │
│  │ Manager  │  │  Engine  │  │ Engine │  │  Ranker  │         │
│  └────┬─────┘  └────┬─────┘  └───┬────┘  └────┬─────┘         │
│       │             │            │            │                │
│       └─────────────┴────────────┴────────────┘                │
│                         │                                       │
│              ┌──────────┴──────────┐                           │
│              │   Polyline Utils    │                           │
│              └─────────────────────┘                           │
└─────────────────────────────────────────────────────────────────┘
                          │
┌─────────────────────────┴───────────────────────────────────────┐
│                     External APIs                                │
│  ┌──────────────┐  ┌───────────────┐  ┌───────────────┐        │
│  │ Google Routes│  │ Google Places │  │    OpenAI     │        │
│  │     API      │  │      API      │  │     API       │        │
│  └──────────────┘  └───────────────┘  └───────────────┘        │
└─────────────────────────────────────────────────────────────────┘
```

## 📁 Project Structure

```
backend/
├── main.py                 # FastAPI application entry point
├── config.py               # Configuration management
├── requirements.txt        # Python dependencies
├── .env.example           # Environment template
│
├── api/                    # API endpoints
│   ├── ai.py              # OpenAI integration
│   ├── routes.py          # Route computation endpoints
│   ├── places.py          # Places search
│   └── trip.py            # Trip planning endpoints
│
├── core/                   # Business logic
│   ├── route_engine.py    # Google Routes API integration
│   ├── polyline_utils.py  # Polyline decoding & route context
│   ├── trigger_engine.py  # Stop trigger resolution
│   ├── place_ranker.py    # POI ranking algorithm
│   └── trip_manager.py    # Main orchestrator
│
├── models/                 # Data models
│   ├── ai_schema.py       # AI intent schemas
│   └── trip_models.py     # Trip & route models
│
├── utils/                  # Utilities
│   ├── units.py           # Unit conversions
│   └── cache.py           # Caching utilities
│
└── tests/                  # Unit tests
    ├── test_trigger_engine.py
    ├── test_polyline_utils.py
    ├── test_units.py
    └── test_trip_planning.py
```

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- Google Maps Platform API Key (with Routes, Places, Geocoding APIs enabled)
- OpenAI API Key

### Installation

1. **Clone and navigate to the project**
   ```bash
   cd backend
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment**
   ```bash
   cp .env.example .env
   # Edit .env with your API keys
   ```

5. **Run the server**
   ```bash
   uvicorn main:app --reload --port 8000
   ```

6. **Access the API**
   - API Documentation: http://localhost:8000/docs
   - Health Check: http://localhost:8000/health

## 📡 API Endpoints

### Trip Planning

#### `POST /api/trip/plan`
Plan a complete trip with intelligent stops.

**Request:**
```json
{
  "origin": "San Francisco, CA",
  "destination": "Los Angeles, CA",
  "instructions": "Stop for coffee after 1 hour, then get lunch 2 hours later, and take a break every 100 miles",
  "travel_mode": "DRIVE"
}
```

**Response:**
```json
{
  "success": true,
  "session_id": "uuid",
  "status": "completed",
  "origin": { "name": "...", "coordinates": {...} },
  "destination": { "name": "...", "coordinates": {...} },
  "base_route": {
    "encoded_polyline": "...",
    "total_distance_meters": 615000,
    "total_duration_seconds": 21600
  },
  "final_route": { ... },
  "planned_stops": [
    {
      "category": "coffee_shop",
      "trigger_distance_meters": 100000,
      "place": {
        "name": "Starbucks",
        "rating": 4.5,
        "is_open_now": true
      }
    }
  ],
  "total_stops": 5,
  "warnings": []
}
```

#### `POST /api/trip/parse-intent`
Parse natural language instructions without planning.

**Request:**
```json
{
  "text": "Stop for coffee after 30 minutes and get gas every 200 km"
}
```

### Route Operations

#### `POST /api/routes/compute`
Compute a route between two locations.

#### `POST /api/routes/geocode`
Geocode an address to coordinates.

## 🧠 Trigger Types

The system supports six types of stop triggers:

| Trigger Type | Description | Example |
|-------------|-------------|---------|
| `time_after_start` | Time elapsed from trip start | "after 2 hours" |
| `time_after_last_stop` | Time elapsed from previous stop | "then 30 minutes later" |
| `distance_after_start` | Distance from trip start | "at 100 km" |
| `distance_after_last_stop` | Distance from previous stop | "then 50 miles later" |
| `periodic_time` | Recurring time interval | "every 2 hours" |
| `periodic_distance` | Recurring distance interval | "every 100 km" |

## 🔧 Configuration

Environment variables (in `.env`):

| Variable | Description | Default |
|----------|-------------|---------|
| `GOOGLE_MAPS_API_KEY` | Google Maps Platform API key | Required |
| `OPENAI_API_KEY` | OpenAI API key | Required |
| `OPENAI_MODEL` | OpenAI model to use | `gpt-4o` |
| `DEBUG` | Enable debug mode | `false` |
| `DEFAULT_SEARCH_RADIUS_METERS` | Default POI search radius | `5000` |

## 🧪 Testing

Run the test suite:

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=. --cov-report=html

# Run specific test file
pytest tests/test_trigger_engine.py -v
```

## 🎯 Design Principles

1. **AI is ONLY for Intent Extraction**
   - The LLM converts free text to structured JSON
   - Never calls APIs, never decides locations, never ranks places

2. **Route-Aware Calculations**
   - All distance/time calculations use decoded polylines
   - Cumulative arrays enable precise trigger resolution

3. **No Hardcoded Stops**
   - System supports any category, any trigger type, any unit
   - Fully dynamic based on user instructions

4. **Explicit Failure Handling**
   - No silent fallbacks
   - All errors are explicitly returned

## 📊 Data Flow

```
User Text
    ↓
AI Intent Parser (OpenAI)
    ↓
Structured Intent (JSON)
    ↓
Base Route (Google Routes API)
    ↓
Polyline Context (Cumulative Distance/Time)
    ↓
Trigger Resolution (Exact Coordinates)
    ↓
Places Search (Google Places API)
    ↓
Place Ranking (Detour, Rating, Open Status)
    ↓
Route Rebuilding (With Waypoints)
    ↓
Final Trip Plan
```

## 🔒 Security Notes

- API keys should never be committed to version control
- Use environment variables for all sensitive configuration
- CORS is configured to allow all origins by default - restrict in production
- Consider rate limiting for production deployments

## 📄 License

MIT License
