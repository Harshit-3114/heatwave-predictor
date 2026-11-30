# HeatWave AI — India Heat Wave Predictor

A Flask web app that forecasts heat wave conditions for 20 major Indian cities — predicted temperature, severity classification, confidence score, humidity estimate and safety recommendations.

[![CI](https://github.com/Harshit-3114/heatwave-predictor/actions/workflows/ci.yml/badge.svg)](https://github.com/Harshit-3114/heatwave-predictor/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.1-000000?logo=flask&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-blue.svg)

---

## What This Is (and Isn't)

**This is a statistical seasonal model.** It combines each city's historical summer high with an annual sinusoidal wave, a latitude adjustment, and an urban heat island factor — then compares the result against IMD-style heat wave thresholds for that city's zone.

**Every prediction is deterministic per (city, IST calendar day).** Asking twice for Delhi today — via `/predict`, `/weekly` day 0, or `/hotspots` — returns the same number every time, on every screen, across server restarts. Day-to-day variation comes from a forecast series seeded with SHA-256 of `(city, date, salt)`, so a given day's forecast is fixed for the whole day and identical wherever it is computed.

**This is not a trained neural network and not a live IMD data feed.** There are no weights, no training set, and no weather-provider calls. That is a deliberate scope choice: it makes the app fully offline, instant, and dependency-light (Flask plus pytest for tests), and it makes every prediction traceable to an inspectable formula.

For operational heat wave warnings, use the **official India Meteorological Department** forecasts at [mausam.imd.gov.in](https://mausam.imd.gov.in).

---

## Features

- **20 major Indian cities** — Delhi, Mumbai, Bengaluru, Chennai, Kolkata, Hyderabad, Ahmedabad, Pune, Jaipur, Lucknow, Surat, Bhopal, Patna, Chandigarh, Nagpur, Visakhapatnam, Indore, Coimbatore, Guwahati, Thiruvananthapuram
- **One forecast per city per day** — `/predict`, the "Today" card of `/weekly`, and `/hotspots` never disagree
- **IMD local dates** — "today" follows Asia/Kolkata, not the server's own timezone
- **Zone-aware thresholds** — plains, coastal and hilly regions have different heat wave triggers
- **Severity classification** — `none` / `mild` / `moderate` / `severe`, based on the day's rise above its own climatological normal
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

- **Python 3.9+** — CI exercises 3.9, 3.11 and 3.12
- **Flask 3.1+**
- **pytest** — for the test suite, installed via `requirements-dev.txt`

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
predicted_temp = normal_for_date + anomaly
normal_for_date = seasonal_base + latitude_factor + urban_factor
```

| Component | What it does |
|---|---|
| `seasonal_base` | Single annual cosine anchored at each city's summer high on day 146 (late May); the trough lands in January |
| `latitude_factor` | `(latitude − 10) × 0.03` — hotter absolute latitudes run warmer |
| `urban_factor` | `avg_summer_high × 0.02` — urban heat island approximation |
| `anomaly` | Per-(city, date) seeded Gaussian, σ = 1.2 °C, clamped to [−3.0, +4.0] °C |

`anomaly` is seeded with SHA-256 over `(city, ISO-date, salt)`, so the same
date yields the same anomaly from any process, restart, or machine — which is
what makes `/predict`, `/weekly[0]` and `/hotspots` agree.

### Heat wave classification

Thresholds are set per zone, matching IMD practice:

| Zone | Trigger | Cities |
|---|---|---|
| `plains` | ≥ 40 °C | Delhi, Hyderabad, Jaipur, Lucknow, Nagpur, … |
| `coastal` | ≥ 37 °C | Mumbai, Chennai, Kolkata, Surat, Visakhapatnam, … |
| `hilly` | ≥ 30 °C | — |

Once a heat wave day is declared, severity comes from how far the day sits
above **its own climatological normal** (the `departure` field):

| Condition | Severity |
|---|---|
| above trigger + 6 °C outright | `severe` |
| departure ≥ 3 °C | `severe` |
| departure ≥ 2 °C | `moderate` |
| otherwise (departure < 2 °C) | `mild` |

A declared heat wave day always carries a severity band; `none` co-occurs
with `heatwave: false`.

### Confidence

```
confidence = clamp(95 − |predicted_temp − normal_for_date| × 6, 40, 95)
```

The further the prediction sits from what is normal for that date, the less
confident the model is. Range is bounded to 40–95%.

---

## Project Structure

```
heatwave-predictor/
├── app.py                  Flask routes — /, /predict, /weekly, /hotspots
├── model/
│   └── predictor.py        Deterministic temperature model, severity logic, recommendations
├── data/
│   └── cities.py           20 cities with coordinates, summer highs, zones, thresholds
├── templates/
│   └── index.html          Single-page UI
├── static/
│   ├── style.css           Styles
│   └── script.js           Frontend logic and API calls
├── tests/
│   ├── test_model.py       Model invariants: determinism, agreement, triggers
│   └── test_api.py         HTTP contract via Flask's test client
├── requirements.txt        Runtime dependency (Flask)
├── requirements-dev.txt    Test dependency (pytest)
├── pytest.ini              Test discovery and import path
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

## Testing

```bash
pip install -r requirements-dev.txt
pytest
```

`pytest.ini` puts the repository root on the import path and points pytest at
`tests/`, so the command above works whether or not the project root is the
current directory.

The model tests pin the two invariants that make the product honest:

- **cross-endpoint agreement** — `/predict` for one day is byte-identical to day 0 of `/weekly` and to what `/hotspots` reports for that city on that date
- **determinism** — the same (city, date) yields the same prediction across repeated calls

plus the trigger math (zone thresholds, severity bands, confidence/humidity bounds) and the HTTP contract (404 JSON for unknown cities, 7-day arrays, /predict & /weekly day-0 equality).

## Continuous integration

CI runs the test suite on every push and pull request, against Python 3.9,
3.11 and 3.12:

| Job | What it proves |
|---|---|
| Tests (Python 3.9) | The suite passes on the oldest Python the project claims to support |
| Tests (Python 3.11) | The suite passes on the version the app is developed against |
| Tests (Python 3.12) | The suite passes on the current stable release |

The 3.9 job runs on `ubuntu-24.04` because `actions/python-versions` does
not publish a 3.9 build for the current runner image.

The suite is the real gate — there is no separate lint step, because the
project's quality bar is behavioural: the invariants above have to hold on
every supported interpreter.

---

## License

MIT — see [LICENSE](LICENSE).
