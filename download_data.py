import os
import boto3
import requests
from dotenv import load_dotenv

load_dotenv() 

BUCKET = "high-volume-taxi-data"
MINIO_ENDPOINT = "http://localhost:9000"
ACCESS_KEY = os.getenv("MINIO_ACCESS")
SECRET_KEY = os.getenv("MINIO_SECRET")

FILES =  ["https://d37ci6vzurychx.cloudfront.net/trip-data/fhvhv_tripdata_2025-11.parquet",
          "https://d37ci6vzurychx.cloudfront.net/trip-data/fhvhv_tripdata_2025-12.parquet"]


# Minio connection
s3 = boto3.client("s3",endpoint_url=MINIO_ENDPOINT,
                  aws_access_key_id=ACCESS_KEY,
                  aws_secret_access_key=SECRET_KEY)

try:
    s3.create_bucket(Bucket= BUCKET)
except:
    pass

os.makedirs("data/raw", exist_ok=True)

for url in FILES:
    filename= url.split("/")[-1]
    local_path = f"data/raw/{filename}"

    print(f"Downloading {filename}...")
    r = requests.get(url)
    with open(local_path, "wb") as f:
        f.write(r.content)

    print(f"Uploading {filename} to Minio...")
    s3.upload_file(local_path, BUCKET, f"raw/{filename}")

print("Done")

