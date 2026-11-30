"""HTTP contract via Flask's test client (no running server needed)."""

import pytest

from app import app
from data.cities import INDIAN_CITIES

JSON_HEADERS = {"Content-Type": "application/json"}


@pytest.fixture()
def client():
    with app.test_client() as c:
        yield c


def test_index_renders_city_options(client):
    html = client.get("/").get_data(as_text=True)
    assert "Heat Wave Forecast" in html
    assert html.count("<option") == len(INDIAN_CITIES) + 1  # placeholder + every city
    assert 'data-testid="predict-btn"' in html


@pytest.mark.parametrize("endpoint", ["/predict", "/weekly"])
def test_unknown_city_is_404_json(client, endpoint):
    res = client.post(endpoint, headers=JSON_HEADERS, json={"city": "Not A City"})
    assert res.status_code == 404
    assert res.get_json() == {"error": "City not found"}
    assert res.content_type == "application/json"


@pytest.mark.parametrize("endpoint", ["/predict", "/weekly"])
def test_empty_city_is_404(client, endpoint):
    res = client.post(endpoint, headers=JSON_HEADERS, json={"city": "   "})
    assert res.status_code == 404


def test_predict_shape(client):
    body = client.post("/predict", headers=JSON_HEADERS, json={"city": "Delhi"}).get_json()
    assert set(body) == {
        "city", "state", "date", "predicted_temp", "avg_temp", "departure",
        "heatwave", "severity", "confidence", "zone", "humidity", "recommendation",
    }
    assert body["city"] == "Delhi"
    assert body["state"] == "Delhi"
    assert isinstance(body["heatwave"], bool)


def test_weekly_seven_days(client):
    body = client.post("/weekly", headers=JSON_HEADERS, json={"city": "Delhi"}).get_json()
    assert isinstance(body, list) and len(body) == 7
    dates = [p["date"] for p in body]
    assert len(set(dates)) == 7 and sorted(dates) == dates


def test_predict_and_weekly_day0_agree(client):
    daily = client.post("/predict", headers=JSON_HEADERS, json={"city": "Delhi"}).get_json()
    weekly = client.post("/weekly", headers=JSON_HEADERS, json={"city": "Delhi"}).get_json()
    # Dates could roll over at midnight; compare every field except the date stamp.
    daily.pop("date")
    weekly[0].pop("date")
    assert weekly[0] == daily


def test_hotspots_valid_and_count_consistent(client):
    body = client.get("/hotspots").get_json()
    assert isinstance(body, list)
    for h in body:
        assert h["heatwave"] is True
        assert h["city"] in INDIAN_CITIES  # known city names
    if body:
        temps = [h["predicted_temp"] for h in body]
        assert temps == sorted(temps, reverse=True)


def test_bodyless_post_is_handled(client):
    res = client.post("/predict", headers=JSON_HEADERS, data="not json")
    assert res.status_code == 404  # parsed to {} -> empty city -> City not found
    assert res.get_json() == {"error": "City not found"}
