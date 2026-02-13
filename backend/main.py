"""
Voice-Driven Intelligent Trip Planner API.
Main FastAPI application entry point.
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import time
import logging

from config import get_settings
from api.routes import router as routes_router
from api.trip import router as trip_router


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler()
    ]
)

# Set specific loggers
logging.getLogger('api.places').setLevel(logging.INFO)
logging.getLogger('core.trip_manager').setLevel(logging.INFO)
logging.getLogger('httpx').setLevel(logging.WARNING)  # Reduce HTTP client noise

logger = logging.getLogger(__name__)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    # Startup
    logger.info(f"Starting {settings.app_name} v{settings.app_version}")
    logger.info(f"Debug mode: {settings.debug}")
    
    # Log API key status (not the actual keys)
    google_key_status = "configured" if settings.google_maps_api_key else "MISSING"
    openai_key_status = "configured" if settings.openai_api_key else "MISSING"
    logger.info(f"Google Maps API Key: {google_key_status}")
    logger.info(f"OpenAI API Key: {openai_key_status}")
    logger.info(f"Places API URL: {settings.google_places_api_url}")
    
    # Log LLM provider configuration
    logger.info(f"Default LLM Provider: {settings.default_llm}")
    if settings.default_llm == "OLLAMA":
        logger.info(f"Ollama URL: {settings.ollama_base_url}")
        logger.info(f"Ollama Model: {settings.ollama_model}")
    else:
        logger.info(f"OpenAI Model: {settings.openai_model}")
    
    if not settings.google_maps_api_key:
        logger.warning("⚠️  GOOGLE_MAPS_API_KEY not set - Places API will not work!")
    if not settings.openai_api_key and settings.default_llm == "OPENAI":
        logger.warning("⚠️  OPENAI_API_KEY not set - Intent parsing will not work!")
    
    yield
    
    # Shutdown
    logger.info("Shutting down...")


# Create FastAPI application
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="""
    A voice-driven intelligent trip planner that:
    - Accepts natural language driving instructions
    - Uses AI to extract structured stop intents
    - Computes route-aware stop locations
    - Searches and ranks real-world POIs
    - Returns optimized routes with intelligent waypoints
    """,
    lifespan=lifespan
)


# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request timing middleware
@app.middleware("http")
async def add_timing_header(request: Request, call_next):
    """Add request timing header."""
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    return response


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Handle uncaught exceptions."""
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": "Internal server error",
            "detail": str(exc) if settings.debug else "An unexpected error occurred"
        }
    )


# Include routers
app.include_router(routes_router, prefix="/api")
app.include_router(trip_router, prefix="/api")


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "status": "running",
        "endpoints": {
            "trip_planning": "/api/trip/plan",
            "parse_intent": "/api/trip/parse-intent",
            "compute_route": "/api/routes/compute",
            "geocode": "/api/routes/geocode",
            "documentation": "/docs"
        }
    }


# Health check endpoint
@app.get("/health")
async def health_check():
    """System health check."""
    return {
        "status": "healthy",
        "version": settings.app_version,
        "services": {
            "routes": "operational",
            "places": "operational",
            "ai": "operational"
        }
    }


# API documentation endpoint
@app.get("/api")
async def api_info():
    """API information and available endpoints."""
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "documentation": "/docs",
        "openapi": "/openapi.json",
        "endpoints": [
            {
                "path": "/api/trip/plan",
                "method": "POST",
                "description": "Plan a complete trip with intelligent stops"
            },
            {
                "path": "/api/trip/parse-intent",
                "method": "POST",
                "description": "Parse natural language instructions without planning"
            },
            {
                "path": "/api/trip/session/{session_id}",
                "method": "GET",
                "description": "Get trip session details"
            },
            {
                "path": "/api/routes/compute",
                "method": "POST",
                "description": "Compute a route between two locations"
            },
            {
                "path": "/api/routes/geocode",
                "method": "POST",
                "description": "Geocode an address to coordinates"
            }
        ]
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug
    )
