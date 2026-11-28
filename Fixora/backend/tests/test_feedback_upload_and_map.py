from unittest.mock import AsyncMock, patch

from app.core.config import get_settings


# Minimal valid 1x1 PNG bytes
VALID_PNG = (
    b"\x89PNG\r\n\x1a\n"
    b"\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde"
    b"\x00\x00\x00\x0cIDATx\x9cc```\x00\x00\x00\x04\x00\x01\xf6\x178U"
    b"\x00\x00\x00\x00IEND\xaeB`\x82"
)


def test_multipart_feedback_with_and_without_image(client, citizen_headers, tmp_path, monkeypatch):
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path))
    get_settings.cache_clear()

    try:
        # 1. Multipart without image + India coordinates
        resp_no_img = client.post(
            "/api/v1/feedback",
            headers=citizen_headers,
            data={
                "title": "Waterlogging near Hazratganj crossing",
                "body": "Rainwater collects at the crossing every afternoon and blocks traffic.",
                "feedback_type": "problem",
                "is_public": "true",
                "location": "Hazratganj, Lucknow",
                "address": "Hazratganj, Lucknow, Uttar Pradesh, India",
                "latitude": "26.8500",
                "longitude": "80.9500",
            },
        )
        assert resp_no_img.status_code == 201
        fb1 = resp_no_img.json()
        assert fb1["image_url"] is None
        assert fb1["latitude"] == 26.85
        assert fb1["longitude"] == 80.95

        # 2. Multipart with valid PNG image
        resp_with_img = client.post(
            "/api/v1/feedback",
            headers=citizen_headers,
            data={
                "title": "Broken streetlight near India Gate",
                "body": "Streetlight pole #14 is dark at night near the pedestrian walkway.",
                "feedback_type": "complaint",
                "is_public": "true",
                "location": "India Gate, New Delhi",
                "latitude": "28.6129",
                "longitude": "77.2295",
            },
            files={"image": ("streetlight.png", VALID_PNG, "image/png")},
        )
        assert resp_with_img.status_code == 201
        fb2 = resp_with_img.json()
        assert fb2["image_url"] is not None
        assert fb2["image_url"].startswith("/uploads/feedback/")

        # Map endpoint returns real image_url
        map_resp = client.get("/api/v1/map/feedback", headers=citizen_headers)
        assert map_resp.status_code == 200
        items = {item["id"]: item for item in map_resp.json()}
        assert items[fb2["id"]]["image_url"] == fb2["image_url"]

        # Search query filters by title/location
        search_resp = client.get("/api/v1/feedback?search=Hazratganj")
        assert search_resp.status_code == 200
        assert search_resp.json()["meta"]["total"] == 1
        assert search_resp.json()["data"][0]["id"] == fb1["id"]
    finally:
        get_settings.cache_clear()


def test_reject_invalid_and_oversized_images(client, citizen_headers, tmp_path, monkeypatch):
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path))
    get_settings.cache_clear()

    try:
        # Disguised text file with .jpg extension
        bad_magic = client.post(
            "/api/v1/feedback",
            headers=citizen_headers,
            data={
                "title": "Disguised file test",
                "body": "Testing that non-image bytes with a .jpg extension are rejected.",
                "feedback_type": "problem",
                "is_public": "true",
            },
            files={"image": ("fake.jpg", b"not-really-a-jpeg-file", "image/jpeg")},
        )
        assert bad_magic.status_code == 422

        # Oversized (> 5 MB)
        oversized = client.post(
            "/api/v1/feedback",
            headers=citizen_headers,
            data={
                "title": "Oversized image test",
                "body": "Testing that files larger than 5 MB are rejected cleanly.",
                "feedback_type": "problem",
                "is_public": "true",
            },
            files={"image": ("huge.png", VALID_PNG + b"\x00" * (5 * 1024 * 1024 + 64), "image/png")},
        )
        assert oversized.status_code == 413
    finally:
        get_settings.cache_clear()


def test_coordinate_validation_and_geocoding_endpoints(client, citizen_headers):
    # Out-of-range latitude
    bad_lat = client.post(
        "/api/v1/feedback",
        headers=citizen_headers,
        json={
            "title": "Invalid latitude test",
            "body": "Latitude 95 is outside valid WGS84 bounds and must fail.",
            "feedback_type": "problem",
            "is_public": True,
            "latitude": 95.0,
            "longitude": 78.0,
        },
    )
    assert bad_lat.status_code == 422

    # Unpaired coordinate
    unpaired = client.post(
        "/api/v1/feedback",
        headers=citizen_headers,
        json={
            "title": "Unpaired coordinate test",
            "body": "Providing latitude without longitude must fail validation.",
            "feedback_type": "problem",
            "is_public": True,
            "latitude": 26.85,
        },
    )
    assert unpaired.status_code == 422

    # Geocoding endpoints (mocked external service)
    fake_search = [
        {
            "display_name": "Hazratganj, Lucknow, Uttar Pradesh, India",
            "latitude": 26.85,
            "longitude": 80.95,
            "city": "Lucknow",
            "state": "Uttar Pradesh",
            "district": "Lucknow",
            "postcode": "226001",
            "type": "suburb",
        }
    ]
    with patch("app.api.v1.map.search_india_locations", new=AsyncMock(return_value=fake_search)):
        geo = client.get("/api/v1/map/geocode?q=Hazratganj", headers=citizen_headers)
        assert geo.status_code == 200
        assert geo.json()["results"][0]["city"] == "Lucknow"

    fake_rev = {
        "display_name": "Hazratganj, Lucknow, Uttar Pradesh, India",
        "latitude": 26.85,
        "longitude": 80.95,
        "city": "Lucknow",
        "state": "Uttar Pradesh",
        "district": "Lucknow",
        "country_code": "in",
        "in_india": True,
    }
    with patch("app.api.v1.map.reverse_geocode_india", new=AsyncMock(return_value=fake_rev)):
        rev = client.get("/api/v1/map/reverse-geocode?lat=26.85&lon=80.95", headers=citizen_headers)
        assert rev.status_code == 200
        assert rev.json()["in_india"] is True

