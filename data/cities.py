INDIAN_CITIES = {
    "Delhi": {"lat": 28.61, "lon": 77.23, "state": "Delhi", "avg_summer_high": 40},
    "Mumbai": {"lat": 19.08, "lon": 72.88, "state": "Maharashtra", "avg_summer_high": 33},
    "Bengaluru": {"lat": 12.97, "lon": 77.56, "state": "Karnataka", "avg_summer_high": 32},
    "Chennai": {"lat": 13.08, "lon": 80.27, "state": "Tamil Nadu", "avg_summer_high": 37},
    "Kolkata": {"lat": 22.57, "lon": 88.36, "state": "West Bengal", "avg_summer_high": 36},
    "Hyderabad": {"lat": 17.38, "lon": 78.48, "state": "Telangana", "avg_summer_high": 36},
    "Ahmedabad": {"lat": 23.03, "lon": 72.58, "state": "Gujarat", "avg_summer_high": 41},
    "Pune": {"lat": 18.52, "lon": 73.86, "state": "Maharashtra", "avg_summer_high": 35},
    "Jaipur": {"lat": 26.91, "lon": 75.79, "state": "Rajasthan", "avg_summer_high": 40},
    "Lucknow": {"lat": 26.85, "lon": 80.95, "state": "Uttar Pradesh", "avg_summer_high": 39},
    "Surat": {"lat": 21.17, "lon": 72.83, "state": "Gujarat", "avg_summer_high": 38},
    "Bhopal": {"lat": 23.26, "lon": 77.41, "state": "Madhya Pradesh", "avg_summer_high": 39},
    "Patna": {"lat": 25.59, "lon": 85.14, "state": "Bihar", "avg_summer_high": 38},
    "Chandigarh": {"lat": 30.73, "lon": 76.78, "state": "Punjab", "avg_summer_high": 38},
    "Nagpur": {"lat": 21.15, "lon": 79.09, "state": "Maharashtra", "avg_summer_high": 42},
    "Visakhapatnam": {"lat": 17.69, "lon": 83.22, "state": "Andhra Pradesh", "avg_summer_high": 35},
    "Indore": {"lat": 22.72, "lon": 75.86, "state": "Madhya Pradesh", "avg_summer_high": 39},
    "Coimbatore": {"lat": 11.02, "lon": 76.96, "state": "Tamil Nadu", "avg_summer_high": 33},
    "Guwahati": {"lat": 26.14, "lon": 91.74, "state": "Assam", "avg_summer_high": 34},
    "Thiruvananthapuram": {"lat": 8.52, "lon": 76.94, "state": "Kerala", "avg_summer_high": 32},
}

HEATWAVE_THRESHOLDS = {
    "plains": {"temp": 40, "departure": 4.5},
    "coastal": {"temp": 37, "departure": 4.5},
    "hilly": {"temp": 30, "departure": 4.5},
}

CITY_ZONES = {
    "Delhi": "plains", "Mumbai": "coastal", "Bengaluru": "plains",
    "Chennai": "coastal", "Kolkata": "coastal", "Hyderabad": "plains",
    "Ahmedabad": "plains", "Pune": "plains", "Jaipur": "plains",
    "Lucknow": "plains", "Surat": "coastal", "Bhopal": "plains",
    "Patna": "plains", "Chandigarh": "plains", "Nagpur": "plains",
    "Visakhapatnam": "coastal", "Indore": "plains", "Coimbatore": "plains",
    "Guwahati": "plains", "Thiruvananthapuram": "coastal",
}
