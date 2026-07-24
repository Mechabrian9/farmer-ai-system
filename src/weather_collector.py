"""
weather_collector.py
====================
Daily weather data collector + AI prediction
Kojong'a, Narok County, Kenya

Features:
- Historical weather (Open-Meteo)
- Forecast (up to 16 days)
- ML-based future prediction (beyond API)
- Farming risk indicators
"""

import requests
import pandas as pd
import argparse
from datetime import datetime, timedelta
from pathlib import Path

# ─── LOCATION CONFIG ────────────────────────────────────────────────────────
LOCATION = {
    "name": "Kojong'a, Narok County",
    "latitude": -1.08,
    "longitude": 35.02,
    "timezone": "Africa/Nairobi",
}

# ─── API ENDPOINTS ──────────────────────────────────────────────────────────
HISTORICAL_URL = "https://archive-api.open-meteo.com/v1/archive"
FORECAST_URL   = "https://api.open-meteo.com/v1/forecast"

# ─── VARIABLES ──────────────────────────────────────────────────────────────
DAILY_VARIABLES = [
    "temperature_2m_max",
    "temperature_2m_min",
    "temperature_2m_mean",
    "precipitation_sum",
    "rain_sum",
    "precipitation_hours",
    "wind_speed_10m_max",
    "relative_humidity_2m_max",
    "relative_humidity_2m_min",
    "weather_code",
]

WMO_CODES = {
    0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Fog", 48: "Icy fog",
    51: "Light drizzle", 53: "Moderate drizzle", 55: "Dense drizzle",
    61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
    80: "Showers", 95: "Thunderstorm",
}

# ─── FETCH FUNCTIONS ────────────────────────────────────────────────────────
def fetch_historical(start_date: str, end_date: str) -> dict:
    params = {
        "latitude": LOCATION["latitude"],
        "longitude": LOCATION["longitude"],
        "start_date": start_date,
        "end_date": end_date,
        "daily": ",".join(DAILY_VARIABLES),
        "timezone": LOCATION["timezone"],
    }
    response = requests.get(HISTORICAL_URL, params=params, timeout=30)
    response.raise_for_status()
    return response.json()

def fetch_forecast(days: int = 7) -> dict:
    params = {
        "latitude": LOCATION["latitude"],
        "longitude": LOCATION["longitude"],
        "daily": ",".join(DAILY_VARIABLES),
        "forecast_days": min(days, 16),
        "timezone": LOCATION["timezone"],
    }
    response = requests.get(FORECAST_URL, params=params, timeout=30)
    response.raise_for_status()
    return response.json()

# ─── PROCESSING ─────────────────────────────────────────────────────────────
def parse_to_dataframe(raw: dict) -> pd.DataFrame:
    df = pd.DataFrame(raw.get("daily", {}))
    df.rename(columns={"time": "date"}, inplace=True)
    df["date"] = pd.to_datetime(df["date"])

    # Weather description
    df["weather_description"] = df["weather_code"].map(
        lambda c: WMO_CODES.get(int(c), "Unknown") if pd.notna(c) else None
    )

    # Derived metrics
    df["temp_range"] = df["temperature_2m_max"] - df["temperature_2m_min"]

    # Farming risks
    df["blight_risk"] = (
        (df["relative_humidity_2m_max"] >= 85) &
        (df["temperature_2m_mean"].between(10, 24))
    ).astype(int)

    df["dry_day"] = (df["rain_sum"] < 1.0).astype(int)
    df["drought_risk"] = (
        df["dry_day"].rolling(3).sum() == 3
    ).astype(int)

    df["heavy_rain"] = (df["precipitation_sum"] >= 20).astype(int)

    df["faw_risk"] = (
        (df["temperature_2m_max"] >= 28) &
        (df["relative_humidity_2m_max"] < 70)
    ).astype(int)

    return df

# ─── ML PREDICTION ──────────────────────────────────────────────────────────
def predict_future(df: pd.DataFrame, days_ahead: int = 7) -> pd.DataFrame:
    from sklearn.linear_model import LinearRegression
    import numpy as np

    df = df.copy().dropna(subset=["temperature_2m_mean", "precipitation_sum"])

    if len(df) < 15:
        print("⚠️ Not enough data for prediction")
        return df

    df["day_index"] = range(len(df))
    X = df[["day_index"]]

    temp_model = LinearRegression().fit(X, df["temperature_2m_mean"])
    rain_model = LinearRegression().fit(X, df["precipitation_sum"])

    future_idx =  pd.DataFrame({
    "day_index": range(len(df), len(df) + days_ahead)
})

    temp_pred = temp_model.predict(future_idx)
    rain_pred = rain_model.predict(future_idx)

    last_date = df["date"].max()
    future_dates = pd.date_range(start=last_date + pd.Timedelta(days=1), periods=days_ahead)

    df_future = pd.DataFrame({
        "date": future_dates,
        "temperature_2m_mean": temp_pred,
        "precipitation_sum": rain_pred,
    })

    df_future["temperature_2m_max"] = df_future["temperature_2m_mean"] + 3
    df_future["temperature_2m_min"] = df_future["temperature_2m_mean"] - 3
    df_future["data_source"] = "ML_prediction"

    return pd.concat([df, df_future], ignore_index=True)

# ─── SAVE ───────────────────────────────────────────────────────────────────
def save_outputs(df: pd.DataFrame, output_dir: Path):
    output_dir.mkdir(parents=True, exist_ok=True)

    csv_path = output_dir / "narok_weather_daily.csv"
    json_path = output_dir / "narok_weather_daily.json"

    df.to_csv(csv_path, index=False)
    df.to_json(json_path, orient="records", date_format="iso", indent=2)

    print("Saved:", csv_path)
    print("Saved:", json_path)

# ─── MAIN ───────────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=int, default=90)
    parser.add_argument("--forecast", action="store_true")
    parser.add_argument("--output", type=str, default="weather_data")
    args = parser.parse_args()

    today = datetime.now().date()
    end = today - timedelta(days=5)
    start = end - timedelta(days=args.days)

    # Historical
    raw_hist = fetch_historical(str(start), str(end))
    df = parse_to_dataframe(raw_hist)

    # Forecast
    if args.forecast:
        raw_fc = fetch_forecast()
        df_fc = parse_to_dataframe(raw_fc)
        df = pd.concat([df, df_fc[df_fc["date"] > df["date"].max()]])

    # ML Prediction
    df = predict_future(df, days_ahead=10)

    # Extra prediction risks
    df["predicted_drought"] = (
        df["precipitation_sum"].rolling(5).mean() < 2
    ).astype(int)

    df["predicted_heatwave"] = (
        df["temperature_2m_mean"] > 30
    ).astype(int)

    df.sort_values("date", inplace=True)
    df.reset_index(drop=True, inplace=True)

    save_outputs(df, Path(args.output))

if __name__ == "__main__":
    main()
