import streamlit as st
import pandas as pd
from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter
from streamlit_folium import st_folium
import folium

# --------------------
# Setup
# --------------------
st.set_page_config(page_title="Lat Long Address Finder", layout="wide")

geolocator = Nominatim(user_agent="latlon_pro_app")
reverse = RateLimiter(geolocator.reverse, min_delay_seconds=1)

# --------------------
# Core function
# --------------------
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
        "full_address": location.address
    }

# --------------------
# UI Tabs
# --------------------
tab1, tab2 = st.tabs(["🗺️ Map Click", "📦 Bulk Upload"])

# ====================
# TAB 1 — MAP CLICK
# ====================
with tab1:
    st.subheader("Click on Map to Get Address")

    m = folium.Map(location=[22.0, 78.0], zoom_start=5)
    m.add_child(folium.LatLngPopup())

    map_data = st_folium(m, height=450, width=700)

    if map_data and map_data.get("last_clicked"):
        lat = map_data["last_clicked"]["lat"]
        lon = map_data["last_clicked"]["lng"]

        if st.button("Get Address from Map"):
            result = get_address(lat, lon)
            if result:
                st.json(result)

                df_single = pd.DataFrame([result])
                st.download_button(
                    "⬇️ Download CSV",
                    df_single.to_csv(index=False),
                    "location.csv",
                    "text/csv"
                )
            else:
                st.error("No address found")

# ====================
# TAB 2 — BULK UPLOAD
# ====================
with tab2:
    st.subheader("Upload CSV with Latitude & Longitude")

    st.write("CSV format: `latitude, longitude`")

    uploaded_file = st.file_uploader("Upload CSV", type=["csv"])

    if uploaded_file:
        df = pd.read_csv(uploaded_file)

        if not {"latitude", "longitude"}.issubset(df.columns):
            st.error("CSV must contain latitude and longitude columns")
        else:
            results = []

            if st.button("Process Bulk Locations"):
                with st.spinner("Processing... (1 sec per row)"):
                    for _, row in df.iterrows():
                        res = get_address(row["latitude"], row["longitude"])
                        if res:
                            results.append(res)

                out_df = pd.DataFrame(results)
                st.dataframe(out_df)

                st.download_button(
                    "⬇️ Download Results CSV",
                    out_df.to_csv(index=False),
                    "bulk_locations.csv",
                    "text/csv"
                )
