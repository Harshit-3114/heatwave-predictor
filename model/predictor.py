"""Deterministic heat wave forecasting model.

Design principles
-----------------
1. **One forecast per (city, IST calendar day).** Every computation for a
   given city on a given calendar day yields the *same* result, so the
   single-day prediction, day 0 of `/weekly`, and `/hotspots` can never
   disagree with each other about the same date. Day-to-day scatter is
   drawn from a per-date PRNG seeded with SHA-256 over (city, date,
   salt) — stable across processes, restarts and machines.
2. **IMD-informed triggers.** A heat wave is declared on absolute
   temperature per zone (plains >= 40 C, coastal >= 37 C, hilly >= 30 C),
   the long-standing IMD practice for plains.
3. **IST local dates.** "Today" follows Asia/Kolkata (+05:30), computed
   arithmetically so no tz database dependency is required.
"""

from __future__ import annotations

import hashlib
import math
import random
from datetime import datetime, timedelta, timezone

from data.cities import INDIAN_CITIES, HEATWAVE_THRESHOLDS, CITY_ZONES

# --- tuning -----------------------------------------------------------------
IST_OFFSET = timedelta(hours=5, minutes=30)
NOISE_SIGMA = 1.2          # day-to-day scatter, degrees C
NOISE_MEAN = -0.15         # slight cool bias keeps 'no heat wave' the default
NOISE_CLAMP = (-3.0, 4.0)  # bounds on the deviation from the date's normal
SEASONAL_AMPLITUDE = 0.28  # annual swing as a fraction of the summer high
PEAK_DOY = 146             # day-of-year of the Indian summer peak (late May)
SEVERE_ABOVE_TRIGGER = 6.0  # degrees above the zone trigger = severe outright

# Anomaly (degrees above the normal for that city on that date) required for
# each severity, once a heat wave day is declared on the absolute trigger.
SEVERE_EXCESS_C = 3.0       # anomaly (C above the date's normal) marking 'severe'
MODERATE_EXCESS_C = 2.0     # anomaly marking 'moderate'; lower excess = 'mild'


class CityNotFound(ValueError):
    """Raised when a city is not in the registry."""


def _ist_datetime(now: datetime | None = None) -> datetime:
    """Return `now` expressed in IST (+05:30), defaulting to the real clock.

    Naive datetimes are treated as UTC so tests can construct anchors without
    importing tz tables.
    """
    if now is None:
        now = datetime.now(timezone.utc)
    elif now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    return now.astimezone(timezone(IST_OFFSET))


def _seed(city_name: str, date_str: str, salt: str) -> int:
    """Stable integer seed for a (city, date, salt) triple."""
    digest = hashlib.sha256(
        f"heatwave::{city_name}::{date_str}::{salt}".encode("utf-8")
    ).digest()
    return int.from_bytes(digest[:8], "big")


def get_seasonal_base_temp(city_name: str, day_of_year: int) -> float:
    """Climatological high for one day of year, before lat/urban terms.

    An annual cosine anchored so the offset is 0 C at `PEAK_DOY` (when
    `avg_summer_high` is reached) and most negative in January.
    """
    city = INDIAN_CITIES.get(city_name)
    if not city:
        return 30.0
    amplitude = city["avg_summer_high"] * SEASONAL_AMPLITUDE
    annual = math.cos(2 * math.pi * (day_of_year - PEAK_DOY) / 365.25)
    return city["avg_summer_high"] + amplitude * (annual - 1) / 2


def predict_temperature(
    city_name: str, days_ahead: int = 0, now: datetime | None = None
) -> dict:
    """Forecast one city one day. Deterministic per (city, IST date).

    Raises CityNotFound for an unknown city; HTTP routes validate the name
    before calling so this surfaces only on direct API misuse.
    """
    city = INDIAN_CITIES.get(city_name)
    if not city:
        raise CityNotFound(city_name)

    target_date = _ist_datetime(now) + timedelta(days=days_ahead)
    day_of_year = target_date.timetuple().tm_yday
    date_str = target_date.strftime("%Y-%m-%d")

    base = get_seasonal_base_temp(city_name, day_of_year)
    lat_factor = (city["lat"] - 10) * 0.03          # farther north runs warmer
    urban_factor = city["avg_summer_high"] * 0.02   # urban heat island proxy
    normal = base + lat_factor + urban_factor       # expected high for the date

    rng = random.Random(_seed(city_name, date_str, "temperature"))
    anomaly = max(NOISE_CLAMP[0], min(NOISE_CLAMP[1], rng.gauss(NOISE_MEAN, NOISE_SIGMA)))
    temp_pred = round(normal + anomaly, 1)

    zone = CITY_ZONES.get(city_name, "plains")
    triggers = HEATWAVE_THRESHOLDS[zone]
    plain_high = triggers["temp"]

    is_heatwave = temp_pred >= plain_high
    severity = "none"
    if is_heatwave:
        # Distance above the date's own normal, or an outright extreme that
        # clears the zone trigger by SEVERE_ABOVE_TRIGGER, decides the band.
        # A heat wave day always lands in a band — the `else` is mild.
        if temp_pred >= plain_high + SEVERE_ABOVE_TRIGGER:
            severity = "severe"
        else:
            excess = temp_pred - normal
            severity = (
                "severe" if excess >= SEVERE_EXCESS_C
                else "moderate" if excess >= MODERATE_EXCESS_C
                else "mild"
            )

    humidity_rng = random.Random(_seed(city_name, date_str, "humidity"))
    confidence = round(min(95, max(40, 95 - abs(temp_pred - normal) * 6)))

    return {
        "city": city_name,
        "state": city["state"],
        "date": date_str,
        "predicted_temp": temp_pred,
        "avg_temp": city["avg_summer_high"],
        "departure": round(temp_pred - normal, 1),
        "heatwave": is_heatwave,
        "severity": severity,
        "confidence": confidence,
        "zone": zone,
        "humidity": _estimate_humidity(humidity_rng, zone, target_date.month),
        "recommendation": _get_recommendation(severity),
    }


def predict_weekly(city_name: str, now: datetime | None = None) -> list:
    """Seven consecutive daily predictions starting today (IST). Day 0 is the
    exact same computation as a single-day prediction for the same date."""
    return [predict_temperature(city_name, d, now) for d in range(7)]


def _estimate_humidity(rng: random.Random, zone: str, month: int) -> int:
    if zone == "coastal":
        base = 70
    elif zone == "hilly":
        base = 60
    else:
        base = 40
    if 6 <= month <= 9:
        base += 25
    elif 3 <= month <= 5:
        base -= 10
    return min(95, max(20, base + rng.randint(-5, 5)))


def _get_recommendation(severity: str) -> str:
    if severity == "severe":
        return (
            "Extreme heat! Avoid outdoor activity between 11 AM - 4 PM. "
            "Stay hydrated, wear loose light-coloured clothing, and check on elders. "
            "Watch for heat stroke symptoms: dizziness, nausea, confusion."
        )
    if severity == "moderate":
        return (
            "High heat alert. Limit strenuous outdoor work. "
            "Drink plenty of water, use ORS if needed. Keep windows shaded during peak sun."
        )
    if severity == "mild":
        return (
            "Above-normal temperatures expected. Carry water if stepping out. "
            "Use sunscreen and wear a hat or umbrella."
        )
    return (
        "Normal temperatures. Stay comfortable and maintain regular hydration."
    )


def get_hotspot_analysis(now: datetime | None = None) -> list:
    """Every city currently in heat wave conditions, hottest first.

    Backed by the same per-date computations as /predict, so the list is
    stable for the whole calendar day.
    """
    hotspots = [
        pred
        for city_name in INDIAN_CITIES
        if (pred := predict_temperature(city_name, 0, now))["heatwave"]
    ]
    hotspots.sort(key=lambda x: x["predicted_temp"], reverse=True)
    return hotspots
