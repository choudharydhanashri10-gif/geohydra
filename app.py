import streamlit as st
import folium
from folium.plugins import Draw
from streamlit_folium import st_folium

# 1. Setup the Web App UI
st.set_page_config(page_title="Bhuvan WMS Geology Mapper", layout="wide")
st.title("Bhuvan WMS: Geological Study Area Selector")
st.markdown("Navigate to your study area, visualize Bhuvan's thematic layers, and draw a bounding box to extract study area coordinates.")

# 2. Sidebar Controls for User Input
with st.sidebar:
    st.header("1. Target Location")
    # Default coordinates set to Nagpur (Central India)
    lat = st.number_input("Latitude (Center)", value=21.1458, format="%.4f")
    lon = st.number_input("Longitude (Center)", value=79.0882, format="%.4f")
    zoom = st.slider("Zoom Level", 5, 18, 10)
    
    st.header("2. Bhuvan WMS Settings")
    st.caption("Connect directly to NRSC Bhuvan servers to stream spatial data.")
    
    # Official Bhuvan WMS Vector Endpoint
    wms_url = st.text_input("WMS URL", value="https://bhuvan-vec2.nrsc.gov.in/bhuvan/wms")
    
    # Thematic Layer Name Input
    layer_name = st.text_input("Layer Name", value="geomorphology")
    st.caption("Common names: `geomorphology`, `lineament`, `wasteland`. Exact layer names vary by state (check Bhuvan's GetCapabilities).")

# 3. Initialize the Map
m = folium.Map(location=[lat, lon], zoom_start=zoom)

# 4. Add the Bhuvan WMS Layer
folium.raster_layers.WmsTileLayer(
    url=wms_url,
    layers=layer_name,
    transparent=True,
    control=True,
    fmt="image/png",
    name=f"Bhuvan: {layer_name}",
    attr="© NRSC Bhuvan (ISRO)"
).add_to(m)

# 5. Add Draw Tools (For Bounding Box extraction)
draw = Draw(
    draw_options={
        'polyline': False,
        'polygon': True,
        'circle': False,
        'marker': False,
        'circlemarker': False,
        'rectangle': True  # Bounding Box tool
    },
    edit_options={'edit': True}
)
draw.add_to(m)
folium.LayerControl().add_to(m)

# 6. Render Map in Streamlit and capture user interactions
st.markdown("### Draw a rectangle on the map to extract study area boundaries")
output = st_folium(m, width="100%", height=600)

# 7. Extract and display Bounding Box coordinates
if output.get("all_drawings") is not None and len(output["all_drawings"]) > 0:
    st.success("Bounding Box / Polygon successfully captured!")
    
    # Get the most recently drawn shape
    last_drawing = output["all_drawings"][-1]
    geometry = last_drawing["geometry"]
    
    st.subheader("Extracted Coordinates (GeoJSON format)")
    st.json(geometry)
    
    st.info("You can pass these coordinates directly into your GeoPandas or rasterio clipping functions to subset your DEMs and satellite imagery.")
