"""Application configuration, paths, and semantic color palette."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_RAW_DIR = BASE_DIR / "data" / "raw"
DATA_PROCESSED_DIR = BASE_DIR / "data" / "processed"
FRONTEND_DIR = BASE_DIR / "frontend"

# Ensure data directories exist
DATA_RAW_DIR.mkdir(parents=True, exist_ok=True)
DATA_PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls"}
MAX_UPLOAD_SIZE_MB = 100

# Editorial / research color system (no neon, no purple/blue gradients)
PALETTE = {
    "bg_primary": "#FAF8F5",
    "bg_surface": "#FFFFFF",
    "bg_subtle": "#F2EFE9",
    "text_primary": "#1F2421",
    "text_secondary": "#525B56",
    "border": "#DEDAD2",
    "accent_copper": "#B85D3B",
    "slate": "#4A5859",
    "amber": "#C98A2C",
    "teal": "#2F6F6D",
    "burgundy": "#8C2D38",
    "olive": "#6B7B4C",
    "sand": "#A88B68",
}

# Canonical column aliases for automatic schema detection
COLUMN_ALIASES = {
    "date": [
        "date", "accident_date", "crash_date", "incident_date", "collision_date",
        "start_time", "timestamp", "datetime", "date_time", "occurred_on", "crash_time",
    ],
    "time": [
        "time", "accident_time", "crash_time", "incident_time", "hour_time",
    ],
    "year": ["year", "accident_year", "crash_year"],
    "month": ["month", "accident_month", "crash_month"],
    "day_of_week": ["day_of_week", "weekday", "day_name", "day"],
    "hour": ["hour", "accident_hour", "crash_hour"],
    "severity": [
        "severity", "accident_severity", "crash_severity", "injury_severity",
        "casualty_severity", "severity_level", "level",
    ],
    "location": [
        "location", "city", "town", "district", "county", "state", "area",
        "street", "road_name", "intersection", "borough", "suburb", "region",
        "junction", "place", "address",
    ],
    "latitude": ["latitude", "lat", "start_lat", "y_coord", "lat_dd"],
    "longitude": ["longitude", "lon", "lng", "long", "start_lng", "x_coord", "lon_dd"],
    "weather": [
        "weather", "weather_condition", "weather_conditions", "weather_type",
        "climate", "atmospheric_condition",
    ],
    "road_condition": [
        "road_condition", "road_conditions", "surface_condition", "road_surface",
        "road_surface_conditions", "pavement_condition", "surface",
    ],
    "vehicle_type": [
        "vehicle_type", "vehicle", "vehicle_category", "unit_type",
        "primary_vehicle", "mode_of_transport",
    ],
    "vehicles_involved": [
        "vehicles_involved", "number_of_vehicles", "num_vehicles",
        "vehicle_count", "vehicles", "total_vehicles",
    ],
    "driver_age": [
        "driver_age", "age", "casualty_age", "age_of_driver", "person_age",
    ],
    "driver_gender": [
        "driver_gender", "gender", "sex", "driver_sex", "sex_of_driver",
    ],
    "driver_experience": [
        "driver_experience", "experience", "years_experience", "driving_experience",
    ],
    "speed": [
        "speed", "speed_limit", "vehicle_speed", "posted_speed", "estimated_speed",
    ],
    "visibility": [
        "visibility", "visibility_km", "visibility_mi", "light_condition",
        "lighting", "light_conditions",
    ],
    "traffic_volume": [
        "traffic_volume", "traffic_density", "aadt", "volume",
    ],
    "casualties": [
        "casualties", "number_of_casualties", "injuries", "fatalities",
        "num_casualties", "injured", "killed",
    ],
}
