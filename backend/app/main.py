"""
COPD Assessment System - FastAPI Backend
=========================================
Main application entry point.

API Endpoints:
- POST /api/auth/register       - Register new user
- POST /api/auth/login          - Login
- GET  /api/auth/profile        - Get user profile
- PUT  /api/auth/profile        - Update profile

- POST /api/predict/symptoms    - Predict COPD severity from symptoms (DBN model)
- POST /api/predict/sound       - Analyze breathing sound
- POST /api/predict/combined    - Combined symptoms + sound assessment

- GET  /api/assessments         - Assessment history
- GET  /api/assessments/{id}    - Get specific assessment
- DELETE /api/assessments/{id}  - Delete assessment

- GET  /api/doctors/nearby      - Find nearby pulmonologists (Google Maps)
- GET  /api/doctors/details/{id} - Doctor details

- POST /api/reports/generate/{assessment_id} - Generate PDF report
- GET  /api/reports/download/{report_id}     - Download PDF report
- GET  /api/reports/                         - List reports

- GET  /api/health              - Health check
"""
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import connect_to_mongodb, close_mongodb_connection
from app.services.dbn_predictor import dbn_predictor

# Import routers
from app.routes.auth import router as auth_router
from app.routes.symptoms import router as symptoms_router
from app.routes.sound import router as sound_router
from app.routes.doctors import router as doctors_router
from app.routes.reports import router as reports_router
from app.routes.assessments import router as assessments_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown events."""
    # Startup
    print("=" * 50)
    print("COPD Assessment System - Starting up...")
    print("=" * 50)

    # Connect to MongoDB
    await connect_to_mongodb()

    # Load DBN model
    try:
        dbn_predictor.load_model()
    except Exception as e:
        print(f"WARNING: Could not load DBN model: {e}")
        print("Symptoms prediction will not be available.")

    # Create required directories
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    os.makedirs(settings.REPORTS_DIR, exist_ok=True)

    print("=" * 50)
    print(f"Server running at http://{settings.HOST}:{settings.PORT}")
    print(f"API docs at http://{settings.HOST}:{settings.PORT}/docs")
    print("=" * 50)

    yield

    # Shutdown
    await close_mongodb_connection()
    print("Server shut down.")


# Create FastAPI app
app = FastAPI(
    title="COPD Assessment System API",
    description=(
        "Backend API for COPD Risk Assessment using Deep Belief Networks (DBN). "
        "Provides symptoms-based COPD severity prediction, breathing sound analysis, "
        "nearby doctor search, and PDF report generation."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# CORS - Allow Flutter app to connect
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict to your app's domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(auth_router)
app.include_router(symptoms_router)
app.include_router(sound_router)
app.include_router(doctors_router)
app.include_router(reports_router)
app.include_router(assessments_router)


# Health check
@app.get("/api/health", tags=["Health"])
async def health_check():
    """Check system health and component status."""
    return {
        "status": "healthy",
        "components": {
            "symptoms_model": "loaded" if dbn_predictor.is_loaded else "not loaded",
            "sound_analyzer": "ready",
            "google_maps": "configured" if settings.GOOGLE_MAPS_API_KEY
            and settings.GOOGLE_MAPS_API_KEY != "YOUR_GOOGLE_MAPS_API_KEY_HERE"
            else "not configured",
        },
        "version": "1.0.0",
    }


# Run with: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=True,
    )
