import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from backend.api.session_router import router as session_router
from backend.api.config_router import router as config_router

app = FastAPI(
    title="GeoMeet",
    description="An Algorithm-Driven Optimal Meeting Point Finder for Groups",
    version="0.4.0"
)

# Enable CORS for frontend-backend cross-origin access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API Routers
app.include_router(session_router)
app.include_router(config_router)


@app.get("/")
@app.get("/session/{code}")
def serve_frontend(code: str = None):
    frontend_index = os.path.join(os.path.dirname(__file__), "..", "frontend", "index.html")
    return FileResponse(frontend_index)


@app.get("/api/health")
def health_check():
    return {
        "project": "GeoMeet",
        "status": "running"
    }
