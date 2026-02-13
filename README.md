# 🗺️ Intelligent Maps: Voice-Driven Trip Planner

[![Live Demo](https://img.shields.io/badge/Live-Demo-brightgreen)](https://intelligent-maps.netlify.app/)

**Intelligent Maps** is a production-grade AI-driven trip planning system. It allows users to plan optimized routes by simply providing natural language instructions (e.g., "Stop for coffee after 1 hour, then lunch 100km later").

The system intelligently parses user intent, identifies optimal stop locations using real-time route polylines, and rebuilds the trip with calculated waypoints.

## 🚀 Live Link
Test the application live here: [https://intelligent-maps.netlify.app/](https://intelligent-maps.netlify.app/)

---

## ✨ Features

- 🧠 **AI Intent Extraction**: Uses OpenAI (GPT-4o) to turn natural language into structured stop triggers.
- 🛣️ **Route-Aware Calculations**: Calculates stops based on actual driving distance and time from Google Routes API.
- 📍 **Smart POI Ranking**: Ranks points of interest based on detour distance, ratings, and open status.
- 🗺️ **Interactive Interface**: Modern React frontend with glassmorphism design and interactive Google Maps.
- 🌓 **Dark Mode**: Beautiful dark-themed map interface optimized for readability.

---

## 🛠️ Tech Stack

### Backend
- **FastAPI**: High-performance Python web framework.
- **OpenAI API**: For natural language intent parsing.
- **Google Maps Platform**: Routes, Places, and Geocoding APIs.
- **Pytest**: Comprehensive test suite for core logic.

### Frontend
- **React 18**: UI framework.
- **Vite**: Ultra-fast build tool.
- **Framer Motion**: For smooth UI animations.
- **Google Maps JS API**: For interactive map visualization.

---

## 📂 Project Structure

```
intelligent-maps/
├── backend/           # FastAPI backend system
│   ├── api/          # Endpoint definitions
│   ├── core/         # Business logic (Route/Trigger engines)
│   └── models/       # Data schemas
├── frontend/          # React + Vite frontend
│   ├── src/          # Source code & components
│   └── public/       # Static assets
└── README.md          # Project overview
```

---

## ⚙️ Quick Setup

### 1. Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env      # Add your API Keys
uvicorn main:app --reload
```

### 2. Frontend
```bash
cd frontend
npm install
cp .env.example .env      # Set VITE_API_URL and GOOGLE_MAPS_KEY
npm run dev
```

---

## 📡 API Documentation
Once the backend is running, access the interactive Swagger docs at:
`http://localhost:8000/docs`

## 📄 License
MIT License
