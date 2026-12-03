import pandas as pd
import geopandas as gpd


INPUT_GPKG = "limiti-amministrativi.gpkg"
LAYER_COMUNI = "ammcom_v"

municipalities = pd.read_csv("municipalities.csv", dtype={"istat_code": str})
nome_to_istat = dict(zip(municipalities["name"].str.upper(), municipalities["istat_code"]))

# Load from.gpkg only istat and geometry for spatial join
comuni_geo = (
    gpd.read_file("limiti-amministrativi.gpkg", layer="ammcom_v")
    .query("datafine.isna()")
    .copy()
)
comuni_geo["istat_code"] = comuni_geo["istat"].astype(str).str.strip().str.zfill(6)
comuni_geo = (
    comuni_geo[["istat_code", "geometry"]]
    .merge(municipalities[["istat_code", "name"]], on="istat_code", how="inner")
    .rename(columns={"name": "municipality_name"})
    .to_crs(epsg=4326)
)

sf = pd.read_csv("osm-facilities.csv", na_values=["None", "none", "NULL", ""])
sf["name"] = sf["name"].astype("string").str.strip()
sf["facility_type"] = sf["facility_type"].astype("string").str.strip().str.lower()
sf["sport_discipline"] = sf["sport_discipline"].astype("string").str.strip().str.lower()


# Spatial join on facilities
sf_gdf = gpd.GeoDataFrame(
    sf.drop(columns=["municipality"], errors="ignore"),
    geometry=gpd.points_from_xy(sf["longitude"], sf["latitude"]),
    crs="EPSG:4326"
)
sf_joined = (
    gpd.sjoin(sf_gdf, comuni_geo, how="left", predicate="within")
    .drop(columns=["geometry", "index_right"])
)

sf_joined.to_csv("facilities_geo.csv", index=False)
print(f"Impianti georeferenziati salvati in 'facilities_geo.csv': {len(sf_joined)}")

