import pytest
from fastapi.testclient import TestClient
from main import app, client as portal_client
from scraper.parsers import parse_profile, parse_attendance

client = TestClient(app)

def test_health_check_endpoint():
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "Amrita Student Portal Scraper API"
    assert "caches_initialized" in data

def test_status_endpoint():
    response = client.get("/api/status")
    assert response.status_code == 200
    data = response.json()
    assert "authenticated" in data
    assert "mock_mode" in data

def test_parse_mock_profile():
    mock_html = portal_client._get_mock_html("https://students.amrita.edu/client/profile")
    profile = parse_profile(mock_html)
    assert profile is not None
    assert "name" in profile or "Roll No" in str(profile)
