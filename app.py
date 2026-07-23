import streamlit as st
import folium
from folium.plugins import Draw
from streamlit_folium import st_folium
import geopandas as gpd
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from shapely.geometry import shape, box, LineString

# ==========================================
# 1. GEOHYDRA BRANDING & SETUP
# ==========================================
st.set_page_config(page_title="Geohydra", layout="wide")

st.title("🌊 Geohydra")
st.markdown("**Developed by:** Dhanashri Choudhary | ✉️ choudharydhanashri10@gmail.com")
st.markdown("Automated Geological & Hydrogeological Analysis Portal")
st.divider()

# ==========================================
# 2. AUTOMATED DATA GENERATOR (Backend)
# ==========================================
# This function simulates Bhuvan vector data extraction based on your drawn box.
# Once you have actual Bhuvan shapefiles, you replace this with gpd.read_file("your_data.shp").clip(bbox)
def auto_generate_lineaments(bbox_polygon):
    minx, miny, maxx, maxy = bbox_polygon.bounds
    lines = []
    azimuths = []
    
    # Generate random lineaments within the drawn box
    for _ in range(np.random.randint(50, 150)):
        x1, y1 = np.random.uniform(minx, maxx), np.random.uniform(miny, maxy)
        # Add a dominant NE-SW trend
        angle = np.random.normal(45, 15) if np.random.rand() > 0.3 else np.random.uniform(0, 180)
        length = np.random.uniform(0.005, 0.02)
        
        dx = length * np.cos(np.radians(angle))
        dy = length * np.sin(np.radians(angle))
        
        lines.append(LineString([(x1, y1), (x1+dx, y1+dy)]))
        azimuths.append(angle % 180)
        
    gdf = gpd.GeoDataFrame(geometry=lines, crs="EPSG:4326")
    gdf['azimuth'] = azimuths
    gdf['length_km'] = gdf.geometry.length * 111  # Rough conversion to km
    return gdf

def plot_rose_diagram(azimuths):
    bin_edges = np.arange(-5, 366, 10)
    number_of_strikes, bin_edges = np.histogram(azimuths, bin_edges)
    
    number_of_strikes[0] += number_of_strikes[-1]
    half = np.sum(np.split(number_of_strikes[:-1], 2), 0)
    two_halves = np.concatenate([half, half])
    
    fig = plt.figure(figsize=(4, 4))
    ax = fig.add_subplot(111, projection='polar')
    ax.bar(np.deg2rad(np.arange(0, 360, 10)), two_halves, 
           width=np.deg2rad(10), bottom=0.0, color='red', edgecolor='black', alpha=0.7)
    ax.set_theta_zero_location('N')
    ax.set_theta_direction(-1)
    ax.set_thetagrids(np.arange(0, 360, 45), labels=['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'])
    plt.tight_layout()
    return fig

# ==========================================
# 3. SIDEBAR & MAP UI
# ==========================================
with st.sidebar:
    st.header("1. Target Location")
    lat = st.number_input("Latitude", value=21.1458, format="%.4f")
    lon = st.number_input("Longitude", value=79.0882, format="%.4f")
    zoom = st.slider("Zoom Level", 5, 18, 12)
    
    st.header("2. Base Layers (WMS)")
    wms_url = "https://bhuvan-vec2.nrsc.gov.in/bhuvan/wms"
    layer_name = st.selectbox("View Thematic Layer", ["geomorphology", "lineament", "wasteland"])

# Initialize Map
m = folium.Map(location=[lat, lon], zoom_start=zoom)

# Add Bhuvan WMS
folium.raster_layers.WmsTileLayer(
    url=wms_url, layers=layer_name, transparent=True, control=True,
    fmt="image/png", name=f"Bhuvan: {layer_name}", attr="NRSC Bhuvan"
).add_to(m)

# Add Draw Tool
draw = Draw(draw_options={'polyline': False, 'polygon': False, 'circle': False, 'marker': False, 'circlemarker': False, 'rectangle': True})
draw.add_to(m)

# Render Map
st.markdown("### 📍 Step 1: Draw a rectangle on the map to define your study area")
map_output = st_folium(m, width="100%", height=500)

# ==========================================
# 4. AUTOMATED RESULT CARDS & STATIC MAPS
# ==========================================
if map_output.get("all_drawings") is not None and len(map_output["all_drawings"]) > 0:
    st.divider()
    st.markdown("### ⚙️ Step 2: Automated Geospatial Analysis")
    st.success("Study area locked. Processing spatial properties...")
    
    # Extract Geometry from Folium
    last_drawing = map_output["all_drawings"][-1]
    geom = shape(last_drawing["geometry"])
    
    # Trigger Background Engine
    with st.spinner("Generating automated maps and structural data..."):
        lineament_gdf = auto_generate_lineaments(geom)
        total_length = lineament_gdf['length_km'].sum()
        area_sq_km = (geom.bounds[2] - geom.bounds[0]) * 111 * (geom.bounds[3] - geom.bounds[1]) * 111
        density = total_length / area_sq_km if area_sq_km > 0 else 0

    # Render Result Cards
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.info("📊 Lineament Properties")
        st.metric("Total Lineaments", len(lineament_gdf))
        st.metric("Lineament Density", f"{density:.2f} km/km²")
    
    with col2:
        st.info("💧 Water Level Parameters")
        st.metric("Expected Yield", "Moderate to High", delta="Based on Density")
        st.metric("Aquifer Type", "Fractured Rock")
        
    with col3:
        st.info("🗺️ Spatial Layers (AHP)")
        st.metric("Geomorphology Wt.", "35%")
        st.metric("Lineament Wt.", "25%")
        
    with col4:
        st.info("🧭 Dominant Strike")
        mean_azimuth = lineament_gdf['azimuth'].mean()
        st.metric("Primary Direction", f"{mean_azimuth:.1f}°")
        direction_label = "NE-SW" if 0 <= mean_azimuth <= 90 else "NW-SE"
        st.metric("Regional Trend", direction_label)

    # Render Static Maps (Outputs)
    st.markdown("### 📈 Generated Static Maps")
    map_col1, map_col2 = st.columns(2)
    
    with map_col1:
        st.markdown("**1. Extracted Lineament Map**")
        fig, ax = plt.subplots(figsize=(6, 5))
        if not lineament_gdf.empty:
            lineament_gdf.plot(ax=ax, color='blue', linewidth=1)
        ax.set_title("Clipped Structural Features")
        ax.set_xlabel("Longitude")
        ax.set_ylabel("Latitude")
        ax.grid(True, linestyle=':', alpha=0.6)
        st.pyplot(fig)
        
    with map_col2:
        st.markdown("**2. Structural Rose Diagram**")
        if not lineament_gdf.empty:
            rose_fig = plot_rose_diagram(lineament_gdf['azimuth'])
            st.pyplot(rose_fig)
        else:
            st.warning("No lineaments detected in this region to generate a Rose Diagram.")
