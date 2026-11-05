# HeatWave AI — India Heat Wave Predictor

A Flask web app that forecasts heat wave conditions for 22 major Indian cities — predicted temperature, severity classification, confidence score, humidity estimate and safety recommendations.

![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.1-000000?logo=flask&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-blue.svg)

---

## What This Is (and Isn't)

**This is a statistical seasonal model.** It combines each city's historical summer high with a monthly seasonal curve, a day-of-year sinusoidal trend, a latitude adjustment, and an urban heat island factor — then compares the result against IMD-style heat wave thresholds for that city's zone.

**This is not a trained neural network and not a live IMD data feed.** There are no weights, no training set, and no network calls. That is a deliberate scope choice: it makes the app fully offline, instant, and dependency-free (one package — Flask), and it makes every prediction traceable to an inspectable formula.

For operational heat wave warnings, use the **official India Meteorological Department** forecasts at [mausam.imd.gov.in](https://mausam.imd.gov.in).

---

## Features

- **22 major Indian cities** — Delhi, Mumbai, Bengaluru, Chennai, Kolkata, Hyderabad, Ahmedabad, Pune, Jaipur, Lucknow, Surat, Bhopal, Patna, Chandigarh, Nagpur, Visakhapatnam, Indore, Coimbatore, Guwahati, Thiruvananthapuram, and more
- **Zone-aware thresholds** — plains, coastal and hilly regions have different heat wave triggers
- **Severity classification** — `none` / `mild` / `moderate` / `severe`, based on departure from the city's summer high
- **7-day forecasts** via the same model
- **National hotspot view** — every city currently in heat wave conditions, ranked by temperature
- **Humidity estimate** derived from zone and season
- **Safety recommendations** that change with severity
- **Single-page frontend** — no build step, no framework

---

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run
python app.py
```

Open **http://localhost:127.0.0.1:5000**.

### Requirements

- **Python 3.9+**
- **Flask 3.1+** — that's the only dependency

---

## API

| Method | Route | Description |
|---|---|---|
| `GET` | `/` | Web UI |
| `POST` | `/predict` | Single-day prediction for one city |
| `POST` | `/weekly` | 7-day forecast for one city |
| `GET` | `/hotspots` | All cities currently in a heat wave, ranked |

### `POST /predict`

```bash
curl -X POST http://localhost:5000/predict \
  -H "Content-Type: application/json" \
  -d '{"city": "Delhi"}'
```

```json
{
  "city": "Delhi",
  "state": "Delhi",
  "date": "2026-05-14",
  "predicted_temp": 42.3,
  "avg_temp": 40,
  "departure": 2.3,
  "heatwave": true,
  "severity": "mild",
  "confidence": 76,
  "zone": "plains",
  "humidity": 44,
  "recommendation": "Above-normal temperatures expected. Carry water if stepping out. Use sunscreen and wear a hat or umbrella."
}
```

Unknown cities return `404` with `{"error": "City not found"}`.

### `POST /weekly`

```bash
curl -X POST http://localhost:5000/weekly \
  -H "Content-Type: application/json" \
  -d '{"city": "Chennai"}'
```

Returns an array of 7 prediction objects, one per day.

### `GET /hotspots`

```bash
curl http://localhost:5000/hotspots
```

Returns an array of prediction objects for every city currently above its heat wave threshold, sorted by predicted temperature descending.

---

## The Model

### Temperature

```
predicted_temp = seasonal_base + seasonal_trend + latitude_factor + urban_factor + noise
```

| Component | What it does |
|---|---|
| `seasonal_base` | City summer high adjusted by a 12-month offset curve (peak in May, trough in December) |
| `seasonal_trend` | Sinusoidal day-of-year term with a secondary cosine, capturing the annual temperature wave |
| `latitude_factor` | `(latitude − 10) × 0.03` — hotter absolute latitudes run warmer |
| `urban_factor` | `avg_summer_high × 0.02` — urban heat island approximation, scaled by city size |
| `noise` | Gaussian jitter (σ = 1.5 °C) representing day-to-day variation |

### Heat wave classification

Thresholds are set per zone, matching IMD practice:

| Zone | Trigger | Cities |
|---|---|---|
| `plains` | ≥ 40 °C | Delhi, Bengaluru, Hyderabad, Jaipur, Lucknow, Nagpur, … |
| `coastal` | ≥ 37 °C | Mumbai, Chennai, Kolkata, Surat, Visakhapatnam, … |
| `hilly` | ≥ 30 °C | — |

Severity is then set by **departure** from the city's own summer high:

| Departure | Severity |
|---|---|
| < threshold | `none` |
| ≥ 0 °C | `mild` |
| ≥ 4 °C | `moderate` |
| ≥ 6 °C | `severe` |

### Confidence

```
confidence = clamp(100 − |predicted_temp − avg_summer_high| × 2, 40, 95)
```

The further the prediction sits from the city's typical summer high, the less confident the model is about it. Range is bounded to 40–95%.

---

## Project Structure

```
heatwave-predictor/
├── app.py                  Flask routes — /, /predict, /weekly, /hotspots
├── model/
│   └── predictor.py        Temperature model, severity logic, recommendations
├── data/
│   └── cities.py           22 cities with coordinates, summer highs, zones, thresholds
├── templates/
│   └── index.html          Single-page UI
├── static/
│   ├── style.css           Styles
│   └── script.js           Frontend logic and API calls
├── requirements.txt
├── LICENSE
└── README.md
```

---

## Adding a City

Edit `data/cities.py`:

```python
INDIAN_CITIES = {
    "Kochi": {"lat": 9.93, "lon": 76.27, "state": "Kerala", "avg_summer_high": 33},
    # ...
}

CITY_ZONES = {
    "Kochi": "coastal",
    # ...
}
```

That's it — the city appears in the dropdown and in the hotspots list automatically.

---

## License

MIT — see [LICENSE](LICENSE).
