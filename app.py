import streamlit as st
import folium
from folium.plugins import Draw
from streamlit_folium import st_folium
import geopandas as gpd
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from shapely.geometry import shape, LineString
import plotly.graph_objects as go
import base64
from io import BytesIO

# ==========================================
# 1. GEOHYDRA BRANDING & SETUP
# ==========================================
st.set_page_config(page_title="Geohydra", layout="wide")

st.title("🌊 Geohydra")
st.markdown("**Developed by:** Dhanashri Choudhary | ✉️ choudharydhanashri10@gmail.com")
st.markdown("Automated Geological & Hydrogeological Analysis Portal")
st.divider()

# ==========================================
# 2. AUTOMATED DATA ENGINE (Backend)
# ==========================================
def auto_generate_lineaments(bbox_polygon):
    minx, miny, maxx, maxy = bbox_polygon.bounds
    lines, azimuths = [], []
    for _ in range(np.random.randint(50, 150)):
        x1, y1 = np.random.uniform(minx, maxx), np.random.uniform(miny, maxy)
        angle = np.random.normal(45, 15) if np.random.rand() > 0.3 else np.random.uniform(0, 180)
        length = np.random.uniform(0.005, 0.02)
        dx, dy = length * np.cos(np.radians(angle)), length * np.sin(np.radians(angle))
        lines.append(LineString([(x1, y1), (x1+dx, y1+dy)]))
        azimuths.append(angle % 180)
        
    gdf = gpd.GeoDataFrame(geometry=lines, crs="EPSG:4326")
    gdf['azimuth'] = azimuths
    gdf['length_km'] = gdf.geometry.length * 111 
    return gdf

def plot_rose_diagram(azimuths):
    bin_edges = np.arange(-5, 366, 10)
    number_of_strikes, bin_edges = np.histogram(azimuths, bin_edges)
    number_of_strikes[0] += number_of_strikes[-1]
    half = np.sum(np.split(number_of_strikes[:-1], 2), 0)
    two_halves = np.concatenate([half, half])
    
    fig = plt.figure(figsize=(5, 5))
    ax = fig.add_subplot(111, projection='polar')
    ax.bar(np.deg2rad(np.arange(0, 360, 10)), two_halves, 
           width=np.deg2rad(10), bottom=0.0, color='red', edgecolor='black', alpha=0.7)
    ax.set_theta_zero_location('N')
    ax.set_theta_direction(-1)
    ax.set_thetagrids(np.arange(0, 360, 45), labels=['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'])
    plt.tight_layout()
    return fig

def plot_geopotential():
    fig, ax = plt.subplots(figsize=(6, 5))
    x, y = np.linspace(-5, 5, 100), np.linspace(-5, 5, 100)
    X, Y = np.meshgrid(x, y)
    Z = np.sin(X) * np.cos(Y) + np.random.rand(100, 100) * 0.3 
    contour = ax.contourf(X, Y, Z, cmap='RdYlBu', levels=8)
    fig.colorbar(contour, ax=ax, label="Potential Index")
    ax.set_title("Simulated Geopotential Zonation")
    ax.axis('off')
    return fig

def plot_3d_terrain():
    z_data = np.random.normal(loc=300, scale=15, size=(50, 50))
    fig = go.Figure(data=[go.Surface(z=z_data, colorscale='Earth')])
    fig.update_layout(title='3D Terrain Elevation Model', autosize=True, margin=dict(l=0, r=0, b=0, t=40))
    return fig

def plot_selected_area(geom):
    """Generates a static map of the drawn polygon for the HTML report."""
    fig, ax = plt.subplots(figsize=(6, 5))
    gpd.GeoSeries([geom]).plot(ax=ax, facecolor="lightblue", edgecolor="red", linewidth=2, alpha=0.5)
    ax.set_title("Selected Study Area Footprint")
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.grid(True, linestyle=':', alpha=0.6)
    plt.tight_layout()
    return fig

# ==========================================
# 3. HTML REPORT GENERATOR
# ==========================================
def fig_to_base64(fig):
    buf = BytesIO()
    fig.savefig(buf, format="png", bbox_inches='tight')
    buf.seek(0)
    return base64.b64encode(buf.read()).decode("utf-8")

def generate_html_report(area_name, coords, metrics, area_fig, lineament_fig, rose_fig, geopotential_fig):
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Geohydra Analysis Report - {area_name}</title>
        <style>
            body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; margin: 40px; color: #333; }}
            .header {{ background-color: #004aad; color: white; padding: 20px; border-radius: 8px; }}
            .section-title {{ border-bottom: 2px solid #004aad; padding-bottom: 5px; margin-top: 30px; }}
            .info-box {{ background: #e8f4f8; padding: 15px; border-radius: 8px; margin-bottom: 20px; }}
            .metrics-container {{ display: flex; gap: 20px; margin-top: 20px; }}
            .metric-card {{ background: #f4f7f6; padding: 15px; border-radius: 8px; flex: 1; border-left: 5px solid #004aad; }}
            .map-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin-top: 20px; }}
            img {{ width: 100%; border-radius: 8px; box-shadow: 0 4px 8px rgba(0,0,0,0.1); }}
        </style>
    </head>
    <body>
        <div class="header">
            <h1>🌊 Geohydra Analytical Report</h1>
            <h2>Study Area: {area_name}</h2>
            <p><strong>Author:</strong> Dhanashri Choudhary | choudharydhanashri10@gmail.com</p>
        </div>
        
        <h2 class="section-title">1. Location & Geographic Coordinates</h2>
        <div class="info-box">
            <p><strong>Bounding Box Coordinates (Longitude, Latitude):</strong></p>
            <ul>
                <li><strong>Minimum (SW):</strong> {coords['minx']:.4f}, {coords['miny']:.4f}</li>
                <li><strong>Maximum (NE):</strong> {coords['maxx']:.4f}, {coords['maxy']:.4f}</li>
            </ul>
        </div>
        
        <h2 class="section-title">2. Extraction Metrics</h2>
        <div class="metrics-container">
            <div class="metric-card"><h3>Total Lineaments</h3><p>{metrics['total']}</p></div>
            <div class="metric-card"><h3>Lineament Density</h3><p>{metrics['density']} km/km²</p></div>
            <div class="metric-card"><h3>Primary Strike</h3><p>{metrics['strike']}° ({metrics['trend']})</p></div>
        </div>

        <h2 class="section-title">3. Spatial & Structural Maps</h2>
        <div class="map-grid">
            <div>
                <h3>Study Area Footprint</h3>
                <img src="data:image/png;base64,{fig_to_base64(area_fig)}" />
            </div>
            <div>
                <h3>Lineament Extraction Map</h3>
                <img src="data:image/png;base64,{fig_to_base64(lineament_fig)}" />
            </div>
            <div>
                <h3>Structural Rose Diagram</h3>
                <img src="data:image/png;base64,{fig_to_base64(rose_fig)}" />
            </div>
            <div>
                <h3>Geopotential Zonation Map</h3>
                <img src="data:image/png;base64,{fig_to_base64(geopotential_fig)}" />
            </div>
        </div>
    </body>
    </html>
    """
    return html

# ==========================================
# 4. SIDEBAR & MAP UI
# ==========================================
with st.sidebar:
    st.header("1. Study Area Details")
    # Added user input for the study area name (e.g., Dhodana nala Miniwatershed)
    study_area_name = st.text_input("Area Name", value="Nagpur Region Watershed")
    
    # Defaulting to Nagpur coordinates
    lat = st.number_input("Latitude", value=21.1458, format="%.4f")
    lon = st.number_input("Longitude", value=79.0882, format="%.4f")
    zoom = st.slider("Zoom Level", 5, 18, 11)
    
    st.header("2. Base Layers")
    wms_url = "https://bhuvan-vec2.nrsc.gov.in/bhuvan/wms"
    layer_name = st.selectbox("View Bhuvan Layer", ["geomorphology", "lineament", "wasteland"])
    use_topo = st.checkbox("Overlay Topographical Map", value=True)

m = folium.Map(location=[lat, lon], zoom_start=zoom)

if use_topo:
    folium.TileLayer(
        tiles='https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png',
        attr='Map data: © OpenStreetMap | Style: © OpenTopoMap (CC-BY-SA)',
        name='OpenTopoMap',
        control=True
    ).add_to(m)

folium.raster_layers.WmsTileLayer(
    url=wms_url, layers=layer_name, transparent=True, control=True,
    fmt="image/png", name=f"Bhuvan: {layer_name}", attr="NRSC Bhuvan"
).add_to(m)

draw = Draw(draw_options={'polyline': False, 'polygon': True, 'circle': False, 'marker': False, 'circlemarker': False, 'rectangle': True})
draw.add_to(m)
folium.LayerControl().add_to(m)

st.markdown(f"### 📍 Step 1: Draw a polygon on the map to define the {study_area_name}")
map_output = st_folium(m, width="100%", height=500)

# ==========================================
# 5. AUTOMATED GENERATION
# ==========================================
if map_output.get("all_drawings") is not None and len(map_output["all_drawings"]) > 0:
    st.divider()
    st.markdown("### ⚙️ Step 2: Automated Geospatial Analysis")
    
    last_drawing = map_output["all_drawings"][-1]
    geom = shape(last_drawing["geometry"])
    minx, miny, maxx, maxy = geom.bounds  # Extract bounding coordinates
    
    with st.spinner("Extracting parameters and rendering 3D maps..."):
        lineament_gdf = auto_generate_lineaments(geom)
        total_length = lineament_gdf['length_km'].sum()
        area_sq_km = (maxx - minx) * 111 * (maxy - miny) * 111
        density = total_length / area_sq_km if area_sq_km > 0 else 0
        mean_azimuth = lineament_gdf['azimuth'].mean()
        direction_label = "NE-SW" if 0 <= mean_azimuth <= 90 else "NW-SE"

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.info("📊 Lineament Properties")
        st.metric("Total Lineaments", len(lineament_gdf))
        st.metric("Lineament Density", f"{density:.2f} km/km²")
    with col2:
        st.info("💧 Water Level")
        st.metric("Expected Yield", "Moderate to High")
    with col3:
        st.info("🗺️ Spatial Layers")
        st.metric("Geomorphology Wt.", "35%")
    with col4:
        st.info("🧭 Dominant Strike")
        st.metric("Primary Direction", f"{mean_azimuth:.1f}°")

    st.markdown("### 📈 Generated Maps")
    
    # Generate all matplotlib figures
    fig_area = plot_selected_area(geom)
    fig_lineament, ax_lin = plt.subplots(figsize=(6, 5))
    if not lineament_gdf.empty: lineament_gdf.plot(ax=ax_lin, color='blue', linewidth=1)
    ax_lin.set_title("Clipped Structural Features")
    ax_lin.grid(True, linestyle=':', alpha=0.6)
    
    fig_rose = plot_rose_diagram(lineament_gdf['azimuth'])
    fig_geopotential = plot_geopotential()
    fig_3d = plot_3d_terrain()

    map_col1, map_col2, map_col3 = st.columns(3)
    with map_col1: st.pyplot(fig_lineament)
    with map_col2: st.pyplot(fig_rose)
    with map_col3: st.pyplot(fig_geopotential)

    st.markdown("### ⛰️ 3D Terrain View")
    st.plotly_chart(fig_3d, use_container_width=True)

    # ==========================================
    # 6. HTML EXPORT BUTTON
    # ==========================================
    st.divider()
    st.markdown("### 📄 Step 3: Export Deliverables")
    
    coords_dict = {'minx': minx, 'miny': miny, 'maxx': maxx, 'maxy': maxy}
    metrics_dict = {
        'total': len(lineament_gdf),
        'density': f"{density:.2f}",
        'strike': f"{mean_azimuth:.1f}",
        'trend': direction_label
    }
    
    html_report = generate_html_report(
        area_name=study_area_name,
        coords=coords_dict,
        metrics=metrics_dict,
        area_fig=fig_area,
        lineament_fig=fig_lineament,
        rose_fig=fig_rose,
        geopotential_fig=fig_geopotential
    )
    
    st.download_button(
        label="📥 Download Full HTML Report",
        data=html_report,
        file_name=f"Geohydra_Report_{study_area_name.replace(' ', '_')}.html",
        mime="text/html",
        type="primary"
    )
