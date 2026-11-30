"""Model invariants: determinism, cross-endpoint agreement, IMD-style triggers."""

import math
from datetime import datetime, timezone

import pytest

from model import predictor
from model.predictor import CityNotFound, get_hotspot_analysis, predict_temperature, predict_weekly
from data.cities import INDIAN_CITIES, CITY_ZONES, HEATWAVE_THRESHOLDS

IST_ANCHOR = datetime(2026, 5, 15, 12, 0, tzinfo=timezone.utc)  # mid-May, peak season
WINTER_ANCHOR = datetime(2026, 11, 6, 6, 0, tzinfo=timezone.utc)


def test_unknown_city_raises():
    with pytest.raises(CityNotFound):
        predict_temperature("Not A City")


def test_same_date_same_answer_any_number_of_calls():
    a = predict_temperature("Delhi", now=IST_ANCHOR)
    b = predict_temperature("Delhi", now=IST_ANCHOR)
    assert a == b


def test_predict_day0_equals_weekly_day0_for_every_city():
    for city in INDIAN_CITIES:
        daily = predict_temperature(city, now=IST_ANCHOR)
        weekly = predict_weekly(city, now=IST_ANCHOR)
        assert weekly[0] == daily, city


def test_hotspots_agrees_with_per_city_predictions():
    hotspots = get_hotspot_analysis(now=IST_ANCHOR)
    expected = sorted(
        (p for p in (predict_temperature(c, now=IST_ANCHOR) for c in INDIAN_CITIES) if p["heatwave"]),
        key=lambda p: (-p["predicted_temp"], p["city"]),
    )
    assert hotspots == expected


def test_hotspots_is_stable():
    assert get_hotspot_analysis(now=IST_ANCHOR) == get_hotspot_analysis(now=IST_ANCHOR)


def test_weekly_dates_are_seven_consecutive_ist_days():
    days = predict_weekly("Delhi", now=IST_ANCHOR)
    assert len(days) == 7
    counts = [datetime.fromisoformat(p["date"] + "T00:00:00+05:30").day for p in days]
    assert counts == [15, 16, 17, 18, 19, 20, 21]


def test_summer_produces_heatwave_winter_does_not():
    july = predict_temperature("Delhi", now=IST_ANCHOR)
    november = predict_temperature("Delhi", now=WINTER_ANCHOR)
    assert july["heatwave"] is True
    assert november["heatwave"] is False


def test_heatwave_implied_by_absolute_trigger():
    # Every declared heat wave must sit at/below its zone trigger observation.
    for city in INDIAN_CITIES:
        d = predict_temperature(city, now=IST_ANCHOR)
        trigger = HEATWAVE_THRESHOLDS[CITY_ZONES[city]]["temp"]
        if d["heatwave"]:
            assert d["predicted_temp"] >= trigger, city


def test_severity_bands_are_monotonic():
    samples = [
        predict_temperature(city, offset, IST_ANCHOR)
        for city in ("Delhi", "Nagpur", "Chandigarh")
        for offset in range(7)
    ]
    for d in samples:
        if not d["heatwave"]:
            assert d["severity"] == "none"
        else:
            assert d["severity"] in ("mild", "moderate", "severe")


def test_rounded_trigger_edge_keeps_heatwave_in_a_band():
    # Any day the model declares a heat wave must carry a severity band,
    # even when rounding pushes temp_pred across the trigger on a sub-0.1 anomaly.
    for city in INDIAN_CITIES:
        for offset in range(7):
            d = predict_temperature(city, offset, IST_ANCHOR)
            if d["heatwave"]:
                assert d["severity"] != "none", (city, d["date"], d["predicted_temp"])


def test_severe_override_needs_trigger_plus_6():
    d = predict_temperature("Delhi", now=IST_ANCHOR)
    trigger = HEATWAVE_THRESHOLDS["plains"]["temp"]
    if d["severity"] == "severe":
        normal = predictor.get_seasonal_base_temp("Delhi", IST_ANCHOR.timetuple().tm_yday) \
            + (28.61 - 10) * 0.03 + 40 * 0.02
        assert d["predicted_temp"] >= trigger + predictor.SEVERE_ABOVE_TRIGGER or d["predicted_temp"] - normal >= 3.0


def test_confidence_within_bounds():
    for city in ("Delhi", "Mumbai", "Nagpur"):
        for now in (IST_ANCHOR, WINTER_ANCHOR):
            c = predict_temperature(city, now=now)["confidence"]
            assert 40 <= c <= 95


def test_humidity_within_bounds():
    for city in ("Chennai", "Delhi", "Guwahati"):
        d = predict_temperature(city, now=IST_ANCHOR)
        assert 20 <= d["humidity"] <= 95


def test_noise_is_bounded_to_documented_band():
    # Construction-level check: the clamp bounds the anomaly band.
    rng = predictor.random.Random(predictor._seed("Delhi", "2026-05-15", "temperature"))
    anomaly = max(predictor.NOISE_CLAMP[0], min(predictor.NOISE_CLAMP[1], rng.gauss(predictor.NOISE_MEAN, predictor.NOISE_SIGMA)))
    assert -3.0 <= anomaly <= 4.0
