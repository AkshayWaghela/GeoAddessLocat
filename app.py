import streamlit as st
import pandas as pd
from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter
from streamlit_folium import st_folium
import folium

# ----------------------
# Setup
# ----------------------
st.set_page_config(page_title="Lat Long Finder", layout="wide")

geolocator = Nominatim(user_agent="latlon_full_input_app")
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

col1, col2 = st.columns(2)

with col1:
    st.subheader("✍️ Manual Entry")
    lat_input = st.number_input("Latitude", value=28.6139, format="%.6f")
    lon_input = st.number_input("Longitude", value=77.2090, format="%.6f")

with col2:
    st.subheader("🎚️ Slider Control")
    lat_slider = st.slider("Latitude Slider", 8.0, 37.0, lat_input, step=0.0001)
    lon_slider = st.slider("Longitude Slider", 68.0, 97.0, lon_input, step=0.0001)

# Use slider values as final (sync logic)
lat = lat_slider
lon = lon_slider

if st.button("🔍 Get Address"):
    with st.spinner("Fetching address..."):
        result = get_address(lat, lon)
        if result:
            st.json(result)

            df = pd.DataFrame([result])
            st.download_button(
                "⬇️ Download CSV",
                df.to_csv(index=False),
                "location.csv",
                "text/csv"
            )
        else:
            st.error("No address found")

# ----------------------
# Optional Map Click
# ----------------------
st.divider()
st.subheader("🗺️ Map Click (Optional)")

m = folium.Map(location=[lat, lon], zoom_start=10)
m.add_child(folium.LatLngPopup())
map_data = st_folium(m, height=400)

if map_data and map_data.get("last_clicked"):
    lat = map_data["last_clicked"]["lat"]
    lon = map_data["last_clicked"]["lng"]

    st.info(f"Selected from map: {lat}, {lon}")

    if st.button("📍 Get Address from Map"):
        with st.spinner("Fetching address..."):
            result = get_address(lat, lon)
            if result:
                st.json(result)
