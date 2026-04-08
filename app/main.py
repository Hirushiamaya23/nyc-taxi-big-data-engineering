from fastapi import FastAPI
import pandas as pd
import io
import os
import boto3
import pyarrow.parquet as pq
from dotenv import load_dotenv

load_dotenv()

BUCKET = "high-volume-taxi-data"
MINIO_ENDPOINT = "http://localhost:9000"
MINIO_ACCESS = os.getenv("MINIO_ACCESS")
MINIO_SECRET = os.getenv("MINIO_SECRET")

app = FastAPI(title="NYC Taxi Analytics API")

#NYC TLC Zone lookup
ZONE_URL = "https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv"
 
try:
    _zones = pd.read_csv(ZONE_URL, usecols=["LocationID", "Zone", "Borough"])
    ZONE_MAP    = _zones.set_index("LocationID")["Zone"].to_dict()
    BOROUGH_MAP = _zones.set_index("LocationID")["Borough"].to_dict()
except Exception:
    ZONE_MAP    = {}
    BOROUGH_MAP = {}
 
def zone_name(loc_id):
    return ZONE_MAP.get(int(loc_id), f"Zone {loc_id}")
 
def borough_name(loc_id):
    return BOROUGH_MAP.get(int(loc_id), "Unknown")

# S3
def s3_client():
    return boto3.client(
        "s3",
        endpoint_url = MINIO_ENDPOINT,
        aws_access_key_id = MINIO_ACCESS,
        aws_secret_access_key = MINIO_SECRET,
    )

def read_gold(folder):
    s3 = s3_client()
    prefix = f"gold/{folder}"

    objects = s3.list_objects_v2(Bucket = BUCKET, Prefix = prefix)
    files = [obj["Key"] for obj in objects.get("Contents", [])
             if obj["Key"].endswith(".parquet")]
    data=[]

    for file in files:
        obj = s3.get_object(Bucket = BUCKET, Key=file)
        buffer = io.BytesIO(obj["Body"].read())
        data.append(pq.read_table(buffer).to_pandas())
    return pd.concat(data, ignore_index=True)

# Load gold datasets
rides_per_day_df = read_gold("rides_per_day")
rides_per_hour_df = read_gold("rides_per_hour")
provider_summary_df = read_gold("provider_summary")
top_routes_df = read_gold("top_routes")

# Adding zone names to routes
top_routes_df["pickup_zone"]    = top_routes_df["PULocationID"].apply(zone_name)
top_routes_df["dropoff_zone"]   = top_routes_df["DOLocationID"].apply(zone_name)
top_routes_df["pickup_borough"] = top_routes_df["PULocationID"].apply(borough_name)
top_routes_df["route_label"]    = (
    top_routes_df["pickup_zone"] + " --> " + top_routes_df["dropoff_zone"]
)
 

# Provider names
PROVIDER_NAMES = {"HV0002": "Juno", "HV0003": "Uber", "HV0004": "Via", "HV0005": "Lyft"}
provider_summary_df["provider"] = (
    provider_summary_df["hvfhs_license_num"].map(PROVIDER_NAMES).fillna("Other")
)
 
print("Data loaded from MinIO")
 

@app.get("/")
def home():
    return {"message": "NYC Taxi Analytics API is running"}


@app.get("/rides-per-day")
def rides_per_day():
    return rides_per_day_df.to_dict(orient="records")


@app.get("/rides-per-hour")
def rides_per_hour():
    return rides_per_hour_df.to_dict(orient="records")


@app.get("/provider-summary")
def provider_summary():
    return provider_summary_df.to_dict(orient="records")


@app.get("/top-routes")
def top_routes():
    return top_routes_df.to_dict(orient="records")


@app.get("/analysis/busiest-hour")
def busiest_hour():
    """Q1: When is NYC ride demand highest throughout the day?"""
    df = rides_per_hour_df.sort_values("pickup_hour")
    peak     = df.loc[df["ride_count"].idxmax()]
    off_peak = df.loc[df["ride_count"].idxmin()]
    avg      = df["ride_count"].mean()

    return {
        "question": "What hour of the day has the highest ride demand?",
        "peak_hour": int(peak["pickup_hour"]),
        "peak_ride_count": int(peak["ride_count"]),
        "off_peak_ride_count":int(off_peak["ride_count"]),
        "off_peak_hour": int(off_peak["pickup_hour"]),
        "average_rides_per_hour": round(avg, 0),
    }

@app.get("/analysis/main-taxi-provider")
def main_taxi_provider():
    df = provider_summary_df.copy()
    total = df["ride_count"].sum()

    # Compute market share
    df["market_share_pct"] = (df["ride_count"] / total * 100).round(1)

    top = df.sort_values("ride_count", ascending=False).iloc[0]

    return {
        "question": "Which ride-share provider dominates NYC trips?",
        "top_provider": str(top["provider"]),
        "top_ride_count": int(top["ride_count"]),
        "market_share": float(top["market_share_pct"]),
        "all_providers": df[[
            "provider", "ride_count", "market_share_pct",
            "avg_trip_duration_min", "avg_trip_miles"
        ]].to_dict(orient="records"),
    }


@app.get("/analysis/popular-routes")
def popular_routes():
    df = top_routes_df.copy()

    top = df.sort_values("ride_count", ascending=False).head(10)

    return {
        "question": "What are the most popular routes?",
        "routes": top[["PULocationID", "DOLocationID", "pickup_zone", "dropoff_zone",
                        "pickup_borough", "route_label", "ride_count"
                    ]].to_dict(orient="records")
    }

        