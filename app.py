import streamlit as st
import pandas as pd
from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter
from streamlit_folium import st_folium
import folium

# ----------------------
# Setup
# ----------------------
st.set_page_config(page_title="Lat Long to Address", layout="wide")

geolocator = Nominatim(user_agent="latlon_simple_app")
reverse = RateLimiter(geolocator.reverse, min_delay_seconds=1)

# ----------------------
# Core function
# ----------------------
@st.cache_data(show_spinner=False)
def get_address(lat, lon):
    location = reverse((lat, lon), zoom=18, addressdetails=True)
    if not location:
        return None

    addr = location.raw.get("address", {})
    return {
        "latitude": lat,
        "longitude": lon,
        "pincode": addr.get("postcode"),
        "state": addr.get("state"),
        "district": addr.get("state_district") or addr.get("county"),
        "block": addr.get("subdistrict"),
        "city": addr.get("city") or addr.get("town"),
        "village": addr.get("village") or addr.get("hamlet") or addr.get("suburb"),
        "road": addr.get("road"),
        "full_address": location.address
    }

# ----------------------
# UI
# ----------------------
st.title("📍 Latitude / Longitude → Address Finder")
st.write("Enter coordinates manually OR upload a file. Nothing runs automatically.")

# ======================
# MANUAL INPUT SECTION
# ======================
st.subheader("✍️ Manual Entry")

col1, col2 = st.columns(2)

with col1:
    lat = st.number_input("Latitude", value=28.6139, format="%.6f")
    lon = st.number_input("Longitude", value=77.2090, format="%.6f")

with col2:
    lat = st.slider("Latitude Slider", 8.0, 37.0, lat, step=0.0001)
    lon = st.slider("Longitude Slider", 68.0, 97.0, lon, step=0.0001)

if st.button("🔍 Get Address (Manual)"):
    with st.spinner("Fetching address..."):
        result = get_address(lat, lon)
        if result:
            st.json(result)

            df_single = pd.DataFrame([result])
            st.download_button(
                "⬇️ Download Result CSV",
                df_single.to_csv(index=False),
                "single_location.csv",
                "text/csv"
            )
        else:
            st.error("No address found")

# ======================
# FILE UPLOAD SECTION
# ======================
st.divider()
st.subheader("📂 Upload File (Bulk Processing)")

st.write("CSV file must contain columns: **latitude, longitude**")

uploaded_file = st.file_uploader("Upload CSV file", type=["csv"])

if uploaded_file:
    df = pd.read_csv(uploaded_file)

    if not {"latitude", "longitude"}.issubset(df.columns):
        st.error("CSV must contain columns named 'latitude' and 'longitude'")
    else:
        st.success(f"{len(df)} rows loaded")

        if st.button("⚙️ Process Uploaded File"):
            results = []

            with st.spinner("Processing locations (1 sec per row)..."):
                for _, row in df.iterrows():
                    res = get_address(row["latitude"], row["longitude"])
                    if res:
                        results.append(res)

            out_df = pd.DataFrame(results)
            st.dataframe(out_df)

            st.download_button(
                "⬇️ Download Results CSV",
                out_df.to_csv(index=False),
                "bulk_results.csv",
                "text/csv"
            )

# ======================
# OPTIONAL MAP (MANUAL)
# ======================
st.divider()
st.subheader("🗺️ Map Click (Optional)")

m = folium.Map(location=[lat, lon], zoom_start=8)
m.add_child(folium.LatLngPopup())
map_data = st_folium(m, height=400)

if map_data and map_data.get("last_clicked"):
    lat_map = map_data["last_clicked"]["lat"]
    lon_map = map_data["last_clicked"]["lng"]

    st.info(f"Selected from map: {lat_map}, {lon_map}")

    if st.button("📍 Get Address from Map"):
        with st.spinner("Fetching address..."):
            result = get_address(lat_map, lon_map)
            if result:
                st.json(result)
