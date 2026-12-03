import geopandas as gpd
import pandas as pd

# Create the table with all the municipalities of the "Provincia Autonoma di Trento"

INPUT_GPKG = "limiti-amministrativi.gpkg"
LAYER_COMUNI = "ammcom_v"  

# Active municipalities filter (datafine nullo)
gdf = gpd.read_file(INPUT_GPKG, layer=LAYER_COMUNI)
gdf = gdf[gdf["datafine"].isna()].copy()

# Normalization
gdf["istat_code"] = gdf["istat"].astype(str).str.strip().str.zfill(6) 
gdf["name"] = gdf["nome"].astype(str).str.strip() 
gdf["surface_km2"] = pd.to_numeric(gdf["supcom"], errors="coerce")
gdf["altitude_m"] = pd.to_numeric(gdf["altcom"], errors="coerce").astype("Int64")

municipalities = gdf[["istat_code", "name", "surface_km2", "altitude_m"]]

municipalities.to_csv("municipalities.csv", index=False)

print(f"Creati {len(municipalities)} comuni attivi.")
