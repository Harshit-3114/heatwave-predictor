import random
import math
from datetime import datetime, timedelta
from data.cities import INDIAN_CITIES, HEATWAVE_THRESHOLDS, CITY_ZONES

def get_seasonal_base_temp(city_name: str, month: int) -> float:
    city = INDIAN_CITIES.get(city_name)
    if not city:
        return 30
    avg = city["avg_summer_high"]
    seasonal = {
        1: avg - 12, 2: avg - 8, 3: avg - 2, 4: avg + 2,
        5: avg + 3, 6: avg + 1, 7: avg - 3, 8: avg - 4,
        9: avg - 2, 10: avg + 1, 11: avg - 4, 12: avg - 10,
    }
    return seasonal.get(month, avg)


def predict_temperature(city_name: str, days_ahead: int = 0) -> dict:
    city = INDIAN_CITIES.get(city_name)
    if not city:
        return {"error": "City not found"}

    target_date = datetime.now() + timedelta(days=days_ahead)
    month = target_date.month
    day_of_year = target_date.timetuple().tm_yday

    base = get_seasonal_base_temp(city_name, month)

    trend = 0.4 * math.sin(2 * math.pi * (day_of_year - 80) / 365)
    trend += -0.2 * math.cos(2 * math.pi * day_of_year / 365)

    lat_factor = (city["lat"] - 10) * 0.03
    urban_factor = city["avg_summer_high"] * 0.02

    noise = random.gauss(0, 1.5)

    temp_pred = base + trend + lat_factor + urban_factor + noise
    temp_pred = round(temp_pred, 1)

    zone = CITY_ZONES.get(city_name, "plains")
    thresholds = HEATWAVE_THRESHOLDS[zone]

    is_heatwave = temp_pred >= thresholds["temp"]
    severity = "none"
    if is_heatwave:
        departure = temp_pred - city["avg_summer_high"]
        if departure >= 6:
            severity = "severe"
        elif departure >= 4:
            severity = "moderate"
        else:
            severity = "mild"

    confidence = min(95, max(40, 100 - abs(temp_pred - city["avg_summer_high"]) * 2))
    confidence = round(confidence)

    recommendation = _get_recommendation(temp_pred, severity, zone)

    return {
        "city": city_name,
        "state": city["state"],
        "date": target_date.strftime("%Y-%m-%d"),
        "predicted_temp": temp_pred,
        "avg_temp": city["avg_summer_high"],
        "departure": round(temp_pred - city["avg_summer_high"], 1),
        "heatwave": is_heatwave,
        "severity": severity,
        "confidence": confidence,
        "zone": zone,
        "humidity": _estimate_humidity(temp_pred, zone, month),
        "recommendation": recommendation,
    }


def predict_weekly(city_name: str) -> list:
    return [predict_temperature(city_name, d) for d in range(7)]


def _estimate_humidity(temp: float, zone: str, month: int) -> int:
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
    return min(95, max(20, base + random.randint(-5, 5)))


def _get_recommendation(temp: float, severity: str, zone: str) -> str:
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


def get_hotspot_analysis() -> list:
    hotspots = []
    for city_name in INDIAN_CITIES:
        pred = predict_temperature(city_name)
        if pred["heatwave"]:
            hotspots.append(pred)
    hotspots.sort(key=lambda x: x["predicted_temp"], reverse=True)
    return hotspots
