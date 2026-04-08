import requests
import pandas as pd
import plotly.express as px
import streamlit as st

API_BASE = "http://localhost:8000"

st.set_page_config(page_title="NYC Taxi Analytics", layout="wide")

@st.cache_data(ttl=60)
def fetch(endpoint):
    r = requests.get(f"{API_BASE}{endpoint}")
    return r.json()

# SIDEBAR
st.sidebar.title("NYC Taxi Dashboard")
page = st.sidebar.radio("Pages", ["Overview", "Q1. Busiest Hour", "Q2. Main Taxi Provider", "Q3. Popular Routes"])


# OVERVIEW
if page == "Overview":
    st.title("NYC Taxi Analytics")
    st.write("Exploring high-volume for-hire vehicle trips in NYC (2025 data).")

    daily = pd.DataFrame(fetch("/rides-per-day"))
    daily["trip_date"] = pd.to_datetime(daily["trip_date"])

    total_rides = int(daily["ride_count"].sum())
    st.metric("Total Rides in Dataset", f"{total_rides:,}")

    fig = px.bar(
        daily,
        x="trip_date",
        y="ride_count",
        labels={"trip_date": "Date", "ride_count": "Rides"},
        title="Rides per Day",
    )
    st.plotly_chart(fig, use_container_width=True)


# Q1
elif page == "Q1. Busiest Hour":
    st.title("Q1 — What hour of the day is the busiest?")

    data = fetch("/analysis/busiest-hour")

    col1, col2 = st.columns(2)
    col1.metric("Busiest Hour", f"{data['peak_hour']}:00", f"{data['peak_ride_count']:,} rides")
    col2.metric("Quietest Hour", f"{data['off_peak_hour']}:00", f"{data['off_peak_ride_count']:,} rides")

    df = pd.DataFrame(fetch("/rides-per-hour")).sort_values("pickup_hour")

    fig = px.bar(
        df,
        x="pickup_hour",
        y="ride_count",
        color_discrete_map={"Peak": "red", "Normal": "steelblue"},
        labels={"pickup_hour": "Hour of Day", "ride_count": "Rides", "highlight": ""},
        title="Ride Count by Hour of Day",
    )
    fig.update_layout(xaxis=dict(tickmode="linear", dtick=1))
    st.plotly_chart(fig, use_container_width=True)


# Q2
elif page == "Q2. Main Taxi Provider":
    st.title("Q2 — Which taxi provider is most popular?")
    data = fetch("/analysis/main-taxi-provider")
    df   = pd.DataFrame(data["all_providers"])

    st.metric("Top Provider", data["top_provider"], f"{data['market_share']}% of all rides")

    col1, col2 = st.columns(2)

    fig_pie = px.pie(
        df,
        names="provider",
        values="ride_count",
        title="Market Share by Provider",
    )
    col1.plotly_chart(fig_pie, use_container_width=True)

    fig_bar = px.bar(
        df.sort_values("avg_trip_miles", ascending=False),
        x="provider",
        y="avg_trip_miles",
        labels={"provider": "Provider", "avg_trip_miles": "Avg Trip Miles"},
        title="Average Trip Length by Provider",
    )
    col2.plotly_chart(fig_bar, use_container_width=True)


# Q3
elif page == "Q3. Popular Routes":
    st.title("Q3 — What are the most popular routes?")

    data = fetch("/analysis/popular-routes")
    df   = pd.DataFrame(data["routes"])

    fig = px.bar(
        df.sort_values("ride_count"),
        x="ride_count",
        y="route_label",
        orientation="h",
        color="pickup_borough",
        labels={"ride_count": "Rides", "route_label": "Route", "pickup_borough": "Borough"},
        title="Top 10 Routes by Ride Count",
    )
    fig.update_layout(height=450)
    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(
        df[["route_label", "pickup_borough", "ride_count"]].rename(columns={
            "route_label": "Route",
            "pickup_borough": "Borough",
            "ride_count": "Rides",
        }),
        use_container_width=True,
        hide_index=True,
    )

    top = df.iloc[0]