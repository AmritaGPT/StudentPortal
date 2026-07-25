import os
import json
import logging
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Dict, Any, List

from scraper.client import PortalClient, PortalSessionExpired
from scraper.parsers import parse_profile, parse_attendance, parse_complaints, parse_gatepass, parse_incidents

# Setup Logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("studentportal")

app = FastAPI(
    title="Amrita Student Portal Scraper API",
    description="Backend API service to authenticate, scrape, parse, and synchronize data from the student portal."
)

# Initialize Portal Scraper client (default to mock mode for demo, can be switched via API)
client = PortalClient(mock_mode=True)

# Data paths for cached JSON records
CACHE_DIR = "data/cache"
os.makedirs(CACHE_DIR, exist_ok=True)

PROFILE_CACHE_PATH = os.path.join(CACHE_DIR, "profile.json")
ATTENDANCE_CACHE_PATH = os.path.join(CACHE_DIR, "attendance.json")
COMPLAINTS_CACHE_PATH = os.path.join(CACHE_DIR, "complaints.json")
GATEPASS_CACHE_PATH = os.path.join(CACHE_DIR, "gatepass.json")
INCIDENTS_CACHE_PATH = os.path.join(CACHE_DIR, "incidents.json")

# Mock data initialization if caches do not exist
def init_caches():
    if not os.path.exists(PROFILE_CACHE_PATH):
        with open(PROFILE_CACHE_PATH, "w") as f:
            json.dump({"status": "no_data", "message": "Trigger a synchronization to fetch data."}, f)
    if not os.path.exists(ATTENDANCE_CACHE_PATH):
        with open(ATTENDANCE_CACHE_PATH, "w") as f:
            json.dump([], f)
    if not os.path.exists(COMPLAINTS_CACHE_PATH):
        with open(COMPLAINTS_CACHE_PATH, "w") as f:
            json.dump([], f)
    if not os.path.exists(GATEPASS_CACHE_PATH):
        with open(GATEPASS_CACHE_PATH, "w") as f:
            json.dump([], f)
    if not os.path.exists(INCIDENTS_CACHE_PATH):
        with open(INCIDENTS_CACHE_PATH, "w") as f:
            json.dump([], f)

init_caches()


class ModeSettings(BaseModel):
    mock_mode: bool


class SyncResult(BaseModel):
    status: str
    message: str


async def sync_data_background():
    """Background task to fetch page contents and refresh local cache stores."""
    logger.info("Starting background synchronization job...")
    try:
        # 1. Profile Page Sync (Uses the client profile details page)
        profile_html = await client.fetch_page_html("https://students.amrita.edu/client/profile")
        profile_data = parse_profile(profile_html)
        with open(PROFILE_CACHE_PATH, "w") as f:
            json.dump(profile_data, f)
        logger.info("Profile synchronization successful.")

        # 2. Attendance Page Sync
        attendance_html = await client.fetch_page_html("https://students.amrita.edu/client/class-attendance")
        attendance_data = parse_attendance(attendance_html)
        with open(ATTENDANCE_CACHE_PATH, "w") as f:
            json.dump(attendance_data, f)
        logger.info("Attendance synchronization successful.")

        # 3. Complaints Page Sync
        complaints_html = await client.fetch_page_html("https://students.amrita.edu/client/complaints")
        complaints_data = parse_complaints(complaints_html)
        with open(COMPLAINTS_CACHE_PATH, "w") as f:
            json.dump(complaints_data, f)
        logger.info("Complaints synchronization successful.")

        # 4. Gatepass Page Sync
        gatepass_html = await client.fetch_page_html("https://students.amrita.edu/hostel/index")
        gatepass_data = parse_gatepass(gatepass_html)
        with open(GATEPASS_CACHE_PATH, "w") as f:
            json.dump(gatepass_data, f)
        logger.info("Gatepass synchronization successful.")

        # 5. Incidents Page Sync
        incidents_html = await client.fetch_page_html("https://students.amrita.edu/client/incidents")
        incidents_data = parse_incidents(incidents_html)
        with open(INCIDENTS_CACHE_PATH, "w") as f:
            json.dump(incidents_data, f)
        logger.info("Incidents synchronization successful.")

    except PortalSessionExpired as e:
        logger.error(f"Sync failed because session is expired: {e}")
        # Write error state to cache or leave old cache
    except Exception as e:
        logger.error(f"Sync failed due to unexpected error: {e}")


@app.get("/api/status")
def get_status():
    """Checks the authentication session status and execution modes."""
    has_session = client.has_saved_session()
    return {
        "authenticated": has_session,
        "mock_mode": client.is_mock_mode(),
        "session_file_exists": os.path.exists("data/storage_state.json")
    }


@app.get("/api/health")
def health_check():
    """Health check for monitoring system status and cached JSON data files."""
    caches = {
        "profile": os.path.exists(PROFILE_CACHE_PATH),
        "attendance": os.path.exists(ATTENDANCE_CACHE_PATH),
        "complaints": os.path.exists(COMPLAINTS_CACHE_PATH),
        "gatepass": os.path.exists(GATEPASS_CACHE_PATH),
        "incidents": os.path.exists(INCIDENTS_CACHE_PATH),
    }
    return {
        "status": "healthy",
        "service": "Amrita Student Portal Scraper API",
        "version": "1.1.0",
        "mock_mode": client.is_mock_mode(),
        "caches_initialized": caches
    }



@app.post("/api/settings")
def update_settings(settings: ModeSettings):
    """Sets whether client operates in simulated (mock) or live (playwright browser) mode."""
    client.set_mock_mode(settings.mock_mode)
    return {"status": "success", "mock_mode": client.is_mock_mode()}


@app.post("/api/login/start")
async def start_login():
    """Triggers the interactive Microsoft SSO browser/simulation authentication flow."""
    try:
        result = await client.start_interactive_login()
        # Trigger an initial synchronization upon successful login
        await sync_data_background()
        return result
    except Exception as e:
        logger.exception("Login flow failed")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/sync")
async def trigger_sync(background_tasks: BackgroundTasks):
    """Triggers a background data fetch and parse routine."""
    if not client.has_saved_session():
        raise HTTPException(status_code=401, detail="Authentication session invalid or missing. Please login first.")
    
    background_tasks.add_task(sync_data_background)
    return {"status": "started", "message": "Synchronization started in the background."}


@app.get("/api/profile")
def get_profile():
    """Returns cached, parsed Profile details."""
    try:
        with open(PROFILE_CACHE_PATH, "r") as f:
            return json.load(f)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load cached profile: {e}")


@app.get("/api/attendance")
def get_attendance():
    """Returns cached, parsed Course Attendance records."""
    try:
        with open(ATTENDANCE_CACHE_PATH, "r") as f:
            return json.load(f)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load cached attendance: {e}")


@app.get("/api/complaints")
def get_complaints():
    """Returns cached, parsed Grievance tickets."""
    try:
        with open(COMPLAINTS_CACHE_PATH, "r") as f:
            return json.load(f)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load cached complaints: {e}")


@app.get("/api/gatepass")
def get_gatepass():
    """Returns cached, parsed Gatepass tickets."""
    try:
        with open(GATEPASS_CACHE_PATH, "r") as f:
            return json.load(f)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load cached gatepasses: {e}")


@app.get("/api/incidents")
def get_incidents():
    """Returns cached, parsed Incident records."""
    try:
        with open(INCIDENTS_CACHE_PATH, "r") as f:
            return json.load(f)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load cached incidents: {e}")


# Serve front-end static files
app.mount("/", StaticFiles(directory="static", html=True), name="static")

# Catch-all to serve index.html for frontend router compatibility
@app.exception_handler(404)
async def custom_404_handler(request, __):
    return FileResponse("static/index.html")
