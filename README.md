# Final Project - Big Data Engineering
## NYC Taxi Data Analysis


## Architecture

```
NYC TLC Website (parquet files)
      ↓ download_data.py
MinIO  →  raw/
      ↓ read_data.py (Spark)
MinIO  →  silver/
      ↓ create_gold.py (Spark)
MinIO  →  gold/
      ↓ main.py (FastAPI)
Streamlit Dashboard
```
## Project files

| File | What it does |
|---|---|
| `download_data.py` | Downloads NYC TLC data and uploads to MinIO |
| `read_data.py` | Spark: cleans raw data → silver layer |
| `create_gold.py` | Spark: aggregates silver → gold layer |
| `main.py` | FastAPI with 8 endpoints |
| `st_dashboard.py` | Streamlit dashboard |
| `docker-compose.yml` | Starts MinIO |

## How to Run

```
# 1. Start MinIo
docker-compose up -d

# 2. Install dependencies
pip install -r requirements.txt

# 3. Download data
python download_data.py

# 4. Run Spark pipeline
python read_data.py
python create_gold.py

# 6. Start API
python3 uvicorn main:app --reload

# 7. Start dashboard 
streamlit run st_dashboard.py
```
API docs: http://localhost:8000/docs  
Dashboard: http://localhost:8501  
MinIO Console: http://localhost:9001

## API Endpoints

- `GET /rides-per-day` – daily ride counts
- `GET /rides-per-hour` – rides by hour of day
- `GET /provider-summary` – stats per taxi provider
- `GET /top-routes` – top pickup/dropoff pairs
- `GET /analysis/busiest-hour` – Q1: peak demand hour
- `GET /analysis/main-taxi-provider` – Q2:  taxi provider market share
- `GET /analysis/popular-routes` – Q3: top routes

## Data Lake Structure

```
high-volume-taxi-data/
├── raw/          ← original Parquet files
├── silver/       ← cleaned and feature-engineered
└── gold/         ← aggregated tables for the API
```
