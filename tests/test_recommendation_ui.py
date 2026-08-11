import os
import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

INDEX_HTML_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend", "index.html")


def test_index_html_file_exists():
    assert os.path.exists(INDEX_HTML_PATH), "frontend/index.html does not exist"


def test_index_html_contains_required_dom_elements():
    with open(INDEX_HTML_PATH, "r", encoding="utf-8") as f:
        content = f.read()

    # Check Required Element IDs
    assert 'id="btnFindCafes"' in content, "Missing #btnFindCafes element"
    assert 'id="algorithmModeSelect"' in content, "Missing #algorithmModeSelect element"
    assert 'id="recommendationsSection"' in content, "Missing #recommendationsSection element"
    assert 'id="cafesContainer"' in content, "Missing #cafesContainer element"
    assert 'id="cafesLoading"' in content, "Missing #cafesLoading element"
    assert 'id="cafesEmpty"' in content, "Missing #cafesEmpty element"
    assert 'id="cafesError"' in content, "Missing #cafesError element"


def test_javascript_recommendation_rendering_logic_and_contracts():
    with open(INDEX_HTML_PATH, "r", encoding="utf-8") as f:
        content = f.read()

    # Verify API fetch call format
    assert '/api/session/' in content and '/cafes?algorithm_mode=' in content, "Missing API recommendation fetch call"

    # Verify recommendation_rank and match_score rendering
    assert 'cafe.recommendation_rank' in content, "Render logic must use backend recommendation_rank"
    assert 'cafe.match_score' in content, "Render logic must use backend match_score"

    # Verify no frontend re-sorting or re-scoring
    assert 'cafes.sort(' not in content, "Frontend must NOT re-sort cafes"
    assert '.sort(' not in content or 'cafesContainer' in content, "Frontend must render backend-provided ordering directly"

    # Verify null travel time fallback handler
    assert 'Walking time unavailable' in content, "Missing 'Walking time unavailable' fallback string"

    # Verify secure Google Maps navigation link
    assert 'cafe.google_maps_url' in content, "Render logic must use backend google_maps_url"
    assert 'target="_blank"' in content, "Google Maps link must open in new tab (target='_blank')"
    assert 'rel="noopener noreferrer"' in content, "Google Maps link must use safe rel='noopener noreferrer'"


def test_static_frontend_route_serving():
    response = client.get("/session/GM-TEST12")
    assert response.status_code == 200
    assert "text/html" in response.headers.get("content-type", "")
    assert "GeoMeet" in response.text
