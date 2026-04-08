from pyspark.sql import SparkSession
from pyspark.sql.functions import col, hour, to_date
import os
from dotenv import load_dotenv

load_dotenv()

BUCKET = "high-volume-taxi-data"
MINIO_ACCESS = os.getenv("MINIO_ACCESS")
MINIO_SECRET = os.getenv("MINIO_SECRET")

spark = SparkSession.builder \
    .appName("Taxi Silver Layer") \
    .master("local[2]") \
    .config("spark.driver.memory", "4g") \
    .config("spark.executor.memory", "4g") \
    .config("spark.sql.shuffle.partitions", "8") \
    .config("spark.default.parallelism", "8") \
    .config("spark.sql.parquet.enableVectorizedReader", "false") \
    \
    .config("spark.hadoop.fs.s3a.endpoint","http://localhost:9000") \
    .config("spark.hadoop.fs.s3a.access.key", MINIO_ACCESS) \
    .config("spark.hadoop.fs.s3a.secret.key",MINIO_SECRET) \
    .config("spark.hadoop.fs.s3a.path.style.access", "true") \
    .config("spark.hadoop.fs.s3a.impl","org.apache.hadoop.fs.s3a.S3AFileSystem") \
    .config("spark.hadoop.fs.s3a.aws.credentials.provider","org.apache.hadoop.fs.s3a.SimpleAWSCredentialsProvider") \
     \
    .config("spark.jars.packages",
            "org.apache.hadoop:hadoop-aws:3.3.4,com.amazonaws:aws-java-sdk-bundle:1.12.262") \
    .getOrCreate()

spark.sparkContext.setLogLevel("WARN")
                               
# Read parquet from Minio
df = spark.read.parquet(f"s3a://{BUCKET}/raw/")
print(f" Total rows (raw): {df.count():,}")

# Cleaning
df_clean = df.dropna(subset=["pickup_datetime", "dropoff_datetime"])
df_clean = df_clean.filter(col("trip_miles") > 0)
df_clean = df_clean.filter(col("trip_time") > 0)

# Feature engineering
df_clean = df_clean.withColumn("trip_date", to_date(col("pickup_datetime")))
df_clean = df_clean.withColumn("pickup_hour", hour(col("pickup_datetime")))
df_clean = df_clean.withColumn("trip_duration_min", col("trip_time") / 60)

# Reduce output pressure
df_clean = df_clean.repartition(8)

# Write silver layer
df_clean.write.mode("overwrite").parquet(f"s3a://{BUCKET}/silver/trips_cleaned")

print("Silver layer created successfully!")
print(f"s3a://{BUCKET}/silver/trips_cleaned")
spark.stop()