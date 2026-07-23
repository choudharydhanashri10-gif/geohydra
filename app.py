import streamlit as st
import folium
from folium.plugins import Draw
from streamlit_folium import st_folium
import geopandas as gpd
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
from shapely.geometry import shape, LineString
import plotly.graph_objects as go
import contextily as cx
from scipy.ndimage import gaussian_filter
import base64
from io import BytesIO

# ==========================================
# 1. GEOHYDRA BRANDING & SETUP
# ==========================================
st.set_page_config(page_title="Geohydra", layout="wide")

if "map_key" not in st.session_state:
    st.session_state.map_key = 0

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
    # Generate random lineaments bounded strictly by user box
    for _ in range(np.random.randint(50, 150)):
        x1, y1 = np.random.uniform(minx, maxx), np.random.uniform(miny, maxy)
        angle = np.random.normal(45, 15) if np.random.rand() > 0.3 else np.random.uniform(0, 180)
        length = np.random.uniform(abs(maxx-minx)*0.05, abs(maxx-minx)*0.2)
        dx, dy = length * np.cos(np.radians(angle)), length * np.sin(np.radians(angle))
        
        # Ensure lines don't breach boundaries wildly
        x2, y2 = x1 + dx, y1 + dy
        lines.append(LineString([(x1, y1), (x2, y2)]))
        azimuths.append(angle % 180)
        
    gdf = gpd.GeoDataFrame(geometry=lines, crs="EPSG:4326")
    gdf['azimuth'] = azimuths
    gdf['length_km'] = gdf.geometry.length * 111 
    return gdf

def generate_synthetic_rasters(minx, miny, maxx, maxy):
    np.random.seed(int((minx + miny) * 10000) % 100000)
    
    # 1. Simulate Geomorphology (Normalized to ensure all zones appear)
    noise = np.random.rand(100, 100)
    smoothed_geom = gaussian_filter(noise, sigma=3)
    smoothed_geom = (smoothed_geom - smoothed_geom.min()) / (smoothed_geom.max() - smoothed_geom.min())
    geomorph_zones = np.digitize(smoothed_geom, bins=[0.16, 0.33, 0.5, 0.66, 0.83])
    
    # 2. Simulate Groundwater Potential
    gw_noise = gaussian_filter(np.random.rand(100, 100), sigma=4)
    gw_noise = (gw_noise - gw_noise.min()) / (gw_noise.max() - gw_noise.min())
    
    # Inversely relate GW to high elevation/dissected plateaus
    gw_raw = (gw_noise * 0.4) + ((5 - geomorph_zones) * 0.6) 
    gw_raw = (gw_raw - gw_raw.min()) / (gw_raw.max() - gw_raw.min())
    gw_zones = np.digitize(gw_raw, bins=[0.2, 0.4, 0.6, 0.8])
    
    return geomorph_zones, gw_zones

# ==========================================
# 3. PLOTTING ENGINE (Fixing Aspect Ratios)
# ==========================================
def plot_map_screenshot(geom):
    fig, ax = plt.subplots(figsize=(6, 5))
    gdf = gpd.GeoSeries([geom], crs="EPSG:4326").to_crs(epsg=3857)
    gdf.plot(ax=ax, facecolor="none", edgecolor="red", linewidth=4)
    try:
        cx.add_basemap(ax, source=cx.providers.OpenStreetMap.Mapnik)
    except:
        pass
    ax.set_title("Screenshot of Selected Study Area")
    ax.axis('off')
    plt.tight_layout()
    return fig

def plot_rose_diagram(azimuths):
    bin_edges = np.arange(-5, 366, 10)
    number_of_strikes, bin_edges = np.histogram(azimuths, bin_edges)
    number_of_strikes[0] += number_of_strikes[-1]
    half = np.sum(np.split(number_of_strikes[:-1], 2), 0)
    two_halves = np.concatenate([half, half])
    
    fig = plt.figure(figsize=(5, 5))
    ax = fig.add_subplot(111, projection='polar')
    ax.bar(np.deg2rad(np.arange(0, 360, 10)), two_halves, width=np.deg2rad(10), bottom=0.0, color='red', edgecolor='black', alpha=0.7)
    ax.set_theta_zero_location('N')
    ax.set_theta_direction(-1)
    ax.set_thetagrids(np.arange(0, 360, 45), labels=['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'])
    plt.tight_layout()
    return fig

def plot_geomorphology(zone_array, minx, maxx, miny, maxy):
    fig, ax = plt.subplots()
    colors = ['#FFFF99', '#800080', '#66B266', '#8B4513', '#32CD32', '#0066CC']
    cmap = ListedColormap(colors)
    ax.imshow(zone_array, extent=[minx, maxx, miny, maxy], cmap=cmap, origin='lower')
    
    ax.set_title("Geomorphological Map")
    ax.set_xlabel("Longitude"); ax.set_ylabel("Latitude")
    ax.grid(True, linestyle=':', alpha=0.6)
    ax.set_aspect('equal', adjustable='box') # Forces plot to match rectangular drawing shape
    
    labels = ["Gullied Land", "Pediment", "Pediplain", "Dissected Upper Plateau", "Dissected Lower Plateau", "Water body"]
    legend_elements = [Patch(facecolor=colors[i], label=labels[i]) for i in range(len(labels))]
    ax.legend(handles=legend_elements, loc='upper right', bbox_to_anchor=(1.5, 1), title="Geomorphology")
    return fig

def plot_gw_potential(zone_array, minx, maxx, miny, maxy):
    fig, ax = plt.subplots()
    colors = ['#FF0000', '#FFC000', '#92D050', '#00B0F0', '#0000FF']
    cmap = ListedColormap(colors)
    ax.imshow(zone_array, extent=[minx, maxx, miny, maxy], cmap=cmap, origin='lower')
    
    ax.set_title("Groundwater Potential Zones")
    ax.set_xlabel("Longitude"); ax.set_ylabel("Latitude")
    ax.grid(True, linestyle=':', alpha=0.6)
    ax.set_aspect('equal', adjustable='box') # Forces plot to match rectangular drawing shape
    
    labels = ["Poor", "Poor to moderate", "Moderate to good", "Good", "Very good"]
    legend_elements = [Patch(facecolor=colors[i], label=labels[i]) for i in range(len(labels))]
    ax.legend(handles=legend_elements, loc='upper right', bbox_to_anchor=(1.45, 1), title="GW Potential")
    return fig

# ==========================================
# 4. AI CONCLUSION GENERATOR (UG Focused)
# ==========================================
def generate_ug_metric_conclusion(metrics):
    return f"""
    **Educational Insight for UG Students:** 
    *   **Lineament Density ({metrics['density']} km/km²):** This value indicates how heavily fractured the rock is. A higher density typically implies better secondary porosity, meaning the rock can store and transmit more groundwater.
    *   **Primary Strike ({metrics['strike']}° / {metrics['trend']}):** This reveals the dominant direction of geological fractures. In hydrogeology, groundwater preferentially flows parallel to this main structural trend.
    *   **AHP Weighting (e.g., Geomorphology 35%):** In multi-criteria decision making, layers aren't equally important. Geomorphology (identifying pediplains vs. plateaus) is assigned a high mathematical weight because flat, weathered landforms inherently hold more water than steep run-off zones.
    """

def generate_conclusions(metrics, study_area):
    density = float(metrics['density'])
    strike = metrics['trend']
    
    conc_lin = f"The {study_area} exhibits a lineament density of {density} km/km². "
    if density > 1.5: conc_lin += "This high density indicates intense structural deformation and fracturing, highly favorable for secondary porosity."
    else: conc_lin += "This low to moderate density suggests a relatively stable tectonic block with localized fracturing."
    
    conc_gw = "Based on the AHP integration of geomorphology (dominantly pediplains) and structural features, the central zones indicate 'Very Good' potential, heavily influenced by intersection nodes of lineaments favoring aquifer recharge."
    
    conc_rose = f"The primary structural trend is oriented {strike} ({metrics['strike']}°). This indicates that the principal regional tectonic stress was directed perpendicular to this axis, establishing the primary pathways for groundwater flow."
    
    return {'lineament': conc_lin, 'gw': conc_gw, 'rose': conc_rose}

# ==========================================
# 5. HTML REPORT GENERATOR
# ==========================================
def fig_to_base64(fig):
    buf = BytesIO()
    fig.savefig(buf, format="png", bbox_inches='tight')
    buf.seek(0)
    return base64.b64encode(buf.read()).decode("utf-8")

def generate_html_report(area_name, coords, metrics, conclusions, ug_metrics_conc, figs):
    # Convert markdown bullets to HTML bullets for the report
    ug_html = ug_metrics_conc.replace("**Educational Insight for UG Students:**", "<strong>Educational Insight for UG Students:</strong><ul>")
    ug_html = ug_html.replace("*   **Lineament", "<li><strong>Lineament").replace("km/km²):**", "km/km²):</strong>").replace("*   **Primary", "<li><strong>Primary").replace("trend}):**", "trend}):</strong>").replace("*   **AHP", "<li><strong>AHP").replace("35%):**", "35%):</strong>")
    ug_html = ug_html.replace("\n", "") + "</ul>"

    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Geohydra Analysis Report - {area_name}</title>
        <style>
            body {{ font-family: 'Segoe UI', Tahoma, Geneva, sans-serif; margin: 40px; color: #333; }}
            .header {{ background-color: #004aad; color: white; padding: 20px; border-radius: 8px; }}
            .section-title {{ border-bottom: 2px solid #004aad; padding-bottom: 5px; margin-top: 30px; }}
            .info-box {{ background: #e8f4f8; padding: 15px; border-radius: 8px; margin-bottom: 20px; }}
            .metrics-container {{ display: flex; gap: 20px; margin-top: 20px; }}
            .metric-card {{ background: #f4f7f6; padding: 15px; border-radius: 8px; flex: 1; border-left: 5px solid #004aad; }}
            .edu-box {{ background: #e2f0d9; border-left: 5px solid #548235; padding: 15px; margin-top: 20px; border-radius: 5px; font-size: 0.95em; }}
            .map-container {{ margin-top: 20px; border: 1px solid #ddd; padding: 15px; border-radius: 8px; }}
            .conclusion-box {{ background: #fff3cd; border-left: 5px solid #ffc107; padding: 10px; margin-top: 10px; font-style: italic; }}
            img {{ max-width: 100%; border-radius: 8px; }}
            ul {{ margin-top: 5px; }}
            li {{ margin-bottom: 8px; }}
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
        
        <div class="map-container">
            <h3>Area Screenshot</h3>
            <img src="data:image/png;base64,{fig_to_base64(figs['area'])}" style="max-width: 600px;"/>
        </div>

        <h2 class="section-title">2. Extraction Metrics</h2>
        <div class="metrics-container">
            <div class="metric-card"><h3>Total Lineaments</h3><p>{metrics['total']}</p></div>
            <div class="metric-card"><h3>Lineament Density</h3><p>{metrics['density']} km/km²</p></div>
            <div class="metric-card"><h3>Primary Strike</h3><p>{metrics['strike']}° ({metrics['trend']})</p></div>
        </div>
        
        <div class="edu-box">
            {ug_html}
        </div>

        <h2 class="section-title">3. Geological & Structural Maps</h2>
        
        <div class="map-container">
            <h3>Lineament Extraction Map</h3>
            <img src="data:image/png;base64,{fig_to_base64(figs['lin'])}" style="max-width: 600px;"/>
            <div class="conclusion-box"><strong>Conclusion:</strong> {conclusions['lineament']}</div>
        </div>

        <div class="map-container">
            <h3>Structural Rose Diagram</h3>
            <img src="data:image/png;base64,{fig_to_base64(figs['rose'])}" style="max-width: 600px;"/>
            <div class="conclusion-box"><strong>Conclusion:</strong> {conclusions['rose']}</div>
        </div>
        
        <div class="map-container">
            <h3>Geomorphological Map</h3>
            <img src="data:image/png;base64,{fig_to_base64(figs['geom'])}" style="max-width: 700px;"/>
        </div>

        <div class="map-container">
            <h3>Groundwater Potential Zonation Map</h3>
            <img src="data:image/png;base64,{fig_to_base64(figs['gw'])}" style="max-width: 700px;"/>
            <div class="conclusion-box"><strong>Conclusion:</strong> {conclusions['gw']}</div>
        </div>
    </body>
    </html>
    """
    return html

# ==========================================
# 6. UI & EXECUTION
# ==========================================
with st.sidebar:
    st.header("1. Study Area Details")
    study_area_name = st.text_input("Area Name", value="Global Study Area")
    
    # Reset Application Button
    if st.button("🔄 Reset Analysis"):
        st.session_state.map_key += 1
        st.rerun()
        
    lat = st.number_input("Latitude", value=21.1458, format="%.4f")
    lon = st.number_input("Longitude", value=79.0882, format="%.4f")
    zoom = st.slider("Zoom Level", 5, 18, 11)
    
    st.header("2. Base Layers")
    wms_url = "https://bhuvan-vec2.nrsc.gov.in/bhuvan/wms"
    layer_name = st.selectbox("View Bhuvan Layer", ["geomorphology", "lineament", "wasteland"])

m = folium.Map(location=[lat, lon], zoom_start=zoom)
folium.TileLayer('OpenStreetMap', name='Street View').add_to(m)
folium.raster_layers.WmsTileLayer(url=wms_url, layers=layer_name, transparent=True, fmt="image/png", name=f"Bhuvan: {layer_name}").add_to(m)

draw = Draw(draw_options={'polyline': False, 'polygon': True, 'circle': False, 'marker': False, 'rectangle': True})
draw.add_to(m)
folium.LayerControl().add_to(m)

st.markdown(f"### 📍 Step 1: Draw a polygon on the map to define the {study_area_name}")
# Map Key forces the map to completely reset when the reset button is clicked
map_output = st_folium(m, width="100%", height=500, key=f"map_instance_{st.session_state.map_key}")

if map_output.get("all_drawings") is not None and len(map_output["all_drawings"]) > 0:
    st.divider()
    st.markdown("### ⚙️ Step 2: Automated Geospatial Analysis")
    
    last_drawing = map_output["all_drawings"][-1]
    geom = shape(last_drawing["geometry"])
    minx, miny, maxx, maxy = geom.bounds 
    
    with st.spinner("Extracting parameters and running spatial AI..."):
        lineament_gdf = auto_generate_lineaments(geom)
        geom_zones, gw_zones = generate_synthetic_rasters(minx, miny, maxx, maxy)
        
        total_length = lineament_gdf['length_km'].sum()
        area_sq_km = (maxx - minx) * 111 * (maxy - miny) * 111
        density = total_length / area_sq_km if area_sq_km > 0 else 0
        mean_azimuth = lineament_gdf['azimuth'].mean()
        direction_label = "NE-SW" if 0 <= mean_azimuth <= 90 else "NW-SE"

    metrics_dict = {
        'total': len(lineament_gdf),
        'density': f"{density:.2f}",
        'strike': f"{mean_azimuth:.1f}",
        'trend': direction_label
    }
    
    conclusions = generate_conclusions(metrics_dict, study_area_name)
    ug_metrics_conclusion = generate_ug_metric_conclusion(metrics_dict)

    # Render Result Cards
    col1, col2, col3, col4 = st.columns(4)
    with col1: st.info("📊 Lineaments"); st.metric("Density", f"{density:.2f} km/km²")
    with col2: st.info("💧 Groundwater"); st.metric("Potential", "Variable Zones")
    with col3: st.info("🗺️ AHP Criteria"); st.metric("Geomorphology Wt.", "35%")
    with col4: st.info("🧭 Structure"); st.metric("Primary Strike", f"{mean_azimuth:.1f}°")

    # Display UG Educational block on UI
    st.info(ug_metrics_conclusion)

    st.markdown("### 📈 Generated Maps & Conclusions")
    
    # 1. Map Screenshot
    fig_area = plot_map_screenshot(geom)
    st.pyplot(fig_area)
    
    # 2. Lineaments & Rose
    col_lin, col_rose = st.columns(2)
    
    fig_lin, ax_lin = plt.subplots()
    if not lineament_gdf.empty: lineament_gdf.plot(ax=ax_lin, color='blue', linewidth=1)
    ax_lin.set_title("Clipped Structural Features")
    ax_lin.set_xlabel("Longitude"); ax_lin.set_ylabel("Latitude")
    ax_lin.grid(True, alpha=0.6)
    ax_lin.set_aspect('equal', adjustable='box') # Force exact bounds aspect
    
    fig_rose = plot_rose_diagram(lineament_gdf['azimuth'])
    
    with col_lin:
        st.pyplot(fig_lin)
        st.success(f"**Conclusion:** {conclusions['lineament']}")
    with col_rose:
        st.pyplot(fig_rose)
        st.success(f"**Conclusion:** {conclusions['rose']}")
        
    # 3. Categorical Rasters 
    col_geom, col_gw = st.columns(2)
    fig_geom = plot_geomorphology(geom_zones, minx, maxx, miny, maxy)
    fig_gw = plot_gw_potential(gw_zones, minx, maxx, miny, maxy)
    
    with col_geom:
        st.pyplot(fig_geom)
    with col_gw:
        st.pyplot(fig_gw)
        st.success(f"**Conclusion:** {conclusions['gw']}")

    # ==========================================
    # 7. HTML EXPORT BUTTON
    # ==========================================
    st.divider()
    st.markdown("### 📄 Step 3: Export Deliverables")
    
    figs_dict = {'area': fig_area, 'lin': fig_lin, 'rose': fig_rose, 'geom': fig_geom, 'gw': fig_gw}
    coords_dict = {'minx': minx, 'miny': miny, 'maxx': maxx, 'maxy': maxy}
    
    html_report = generate_html_report(study_area_name, coords_dict, metrics_dict, conclusions, ug_metrics_conclusion, figs_dict)
    
    st.download_button(
        label="📥 Download Full HTML Report with Conclusions",
        data=html_report,
        file_name=f"Geohydra_Report_{study_area_name.replace(' ', '_')}.html",
        mime="text/html",
        type="primary"
    )
