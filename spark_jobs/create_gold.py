from pyspark.sql import SparkSession
from pyspark.sql.functions import col, count, avg, round as spark_round, when
import os
from dotenv import load_dotenv

load_dotenv()

BUCKET = "high-volume-taxi-data"
MINIO_ACCESS = os.getenv("MINIO_ACCESS")
MINIO_SECRET = os.getenv("MINIO_SECRET")   


spark = SparkSession.builder \
    .appName("Taxi Gold Layer") \
    .master("local[2]") \
    .config("spark.driver.memory", "4g") \
    .config("spark.executor.memory", "4g") \
    .config("spark.sql.shuffle.partitions", "8") \
    .config("spark.default.parallelism", "8") \
    .config("spark.sql.parquet.enableVectorizedReader", "false") \
    .config("spark.hadoop.fs.s3a.endpoint", "http://localhost:9000") \
    .config("spark.hadoop.fs.s3a.access.key", MINIO_ACCESS) \
    .config("spark.hadoop.fs.s3a.secret.key", MINIO_SECRET) \
    .config("spark.hadoop.fs.s3a.path.style.access", "true") \
    .config("spark.hadoop.fs.s3a.impl", "org.apache.hadoop.fs.s3a.S3AFileSystem") \
    .config("spark.hadoop.fs.s3a.aws.credentials.provider", 
            "org.apache.hadoop.fs.s3a.SimpleAWSCredentialsProvider") \
    .config("spark.jars.packages",
            "org.apache.hadoop:hadoop-aws:3.3.4,com.amazonaws:aws-java-sdk-bundle:1.12.262") \
    .getOrCreate()

spark.sparkContext.setLogLevel("WARN")

# Read silver data
df = spark.read.parquet(f"s3a://{BUCKET}/silver/trips_cleaned")

df = df.withColumn(
    "provider",
    when(col("hvfhs_license_num") == "HV0002", "Juno")
    .when(col("hvfhs_license_num") == "HV0003", "Uber")
    .when(col("hvfhs_license_num") == "HV0004", "Via")
    .when(col("hvfhs_license_num") == "HV0005", "Lyft")
    .otherwise("Other")
)

# 1. Rides per day
rides_per_day = df.groupBy("trip_date").agg(
    count("*").alias("ride_count")
)

# 2. Rides per hour
rides_per_hour = df.groupBy("pickup_hour").agg(
    count("*").alias("ride_count")
).orderBy("pickup_hour")

# 3. Provider summary
provider_summary = df.groupBy("hvfhs_license_num").agg(
    count("*").alias("ride_count"),
    spark_round(avg("trip_duration_min"), 2).alias("avg_trip_duration_min"),
    spark_round(avg("trip_miles"), 2).alias("avg_trip_miles")
)

# 4. Top routes
top_routes = df.groupBy("PULocationID", "DOLocationID").agg(
    count("*").alias("ride_count")
).orderBy(col("ride_count").desc())

top_routes = top_routes.limit(100)

# Write gold datasets

base = f"s3a://{BUCKET}/gold"

rides_per_day.write.mode("overwrite").parquet(f"{base}/rides_per_day")
rides_per_hour.write.mode("overwrite").parquet(f"{base}/rides_per_hour")
provider_summary.write.mode("overwrite").parquet(f"{base}/provider_summary")
top_routes.write.mode("overwrite").parquet(f"{base}/top_routes")

print("Gold layer created successfully!")

spark.stop()