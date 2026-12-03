import pandas as pd
import numpy as np
import geopandas as gpd

df = pd.read_csv("facilities_geo.csv", na_values=["None", "none", "NULL", ""], dtype={"istat_code": str})
print(f"Righe iniziali: {len(df)}")


typo_map = {"equastrian": "equestrian", "ski": "skiing", "bicycle": "cycling"}
for wrong, right in typo_map.items():
    df["sport_discipline"] = df["sport_discipline"].str.replace(rf"\b{wrong}\b", right, regex=True)

# Remove records without type and discipline, out-of-domain and non-sporting records
df = df[~(df["facility_type"].isna() & df["sport_discipline"].isna())].copy()
df = df[~df["sport_discipline"].isin(["via_ferrata", "orienteering", "tamburello", "model_aerodrome"])].copy()
non_sport_types = {"bar", "cafe", "restaurant", "ski_rental", "boat_rental"}
df = df[~df["facility_type"].isin(non_sport_types)].copy()

FACILITY_TO_SPORT = {
    "swimming_pool": "swimming",
    "fitness_centre": "fitness",
    "horse_riding": "equestrian",
    "golf_course": "golf",
    "ice_rink": "ice_skating",
}
SPORT_TO_FACILITY = {
    "climbing": "climbing_site",
    "skiing": "ski_area",
    "equestrian": "horse_riding",
    "motocross": "track",
    "soccer": "pitch",
    "tennis": "pitch",
    "swimming": "swimming_pool",

}

mask_no_sport = df["sport_discipline"].isna()
df.loc[mask_no_sport, "sport_discipline"] = df.loc[mask_no_sport, "facility_type"].map(FACILITY_TO_SPORT)

mask_no_fac = df["facility_type"].isna()
df.loc[mask_no_fac, "facility_type"] = df.loc[mask_no_fac, "sport_discipline"].map(SPORT_TO_FACILITY)

df.loc[(df["facility_type"] == "sports_centre") & (df["sport_discipline"].isna()), "sport_discipline"] = "multi"

# Aggregates sports facilities adjacent to sports centers (within 100 meters)

gdf = gpd.GeoDataFrame(
    df,
    geometry=gpd.points_from_xy(df["longitude"], df["latitude"]),
    crs="EPSG:4326"
).to_crs(epsg=25832)

centri = gdf[gdf["facility_type"] == "sports_centre"][["facility_id", "name", "geometry"]].rename(
    columns={"facility_id": "centro_id", "name": "centro_name"}
)
altre_strutture = gdf[gdf["facility_type"] != "sports_centre"][["facility_id", "sport_discipline", "geometry"]]

abbinati = gpd.sjoin_nearest(
    altre_strutture,
    centri,
    how="inner",
    max_distance=100,
    distance_col="dist_to_centre_m"
)

mappa_parent_id = abbinati.set_index("facility_id")["centro_id"]
df["parent_sports_centre_id"] = df["facility_id"].map(mappa_parent_id)

# Transfer child facility sports to the containing sports_center
sport_trovati = (
    abbinati.dropna(subset=["sport_discipline"])
    .groupby("centro_id")["sport_discipline"]
    .apply(lambda s: set(";".join(s).split(";")))
)

for cid, nuovi_sport in sport_trovati.items():
    idx = df.index[df["facility_id"] == cid]
    attuale = df.loc[idx, "sport_discipline"].values[0]
    if pd.isna(attuale) or str(attuale).strip() in ["multi", ""]:
        df.loc[idx, "sport_discipline"] = ";".join(sorted(nuovi_sport))
    else:
        esistenti = set(str(attuale).split(";"))
        esistenti.discard("multi")
        df.loc[idx, "sport_discipline"] = ";".join(sorted(esistenti | nuovi_sport))

# Remove unnamed pools and embedded daughter structures
mask_piscine_no_nome = (
    (df["name"].isna() | (df["name"].astype(str).str.strip() == ""))
    & (df["facility_type"] == "swimming_pool")
)
df = df[~mask_piscine_no_nome].copy()
df = df[df["parent_sports_centre_id"].isna()].copy()
df = df.drop(columns=["parent_sports_centre_id"], errors="ignore")


# Print any facilities that have 'school/institute/high school' in their name for quick verification
scuole_nel_nome = df[df["name"].str.contains("scuola|istituto|liceo", case=False, na=False)]
if not scuole_nel_nome.empty:
    print("ATTENZIONE - Strutture con parola chiave scolastica nel nome:")
    print(scuole_nel_nome[[ "name", "municipality_name"]])


cols_to_drop = ["operator", "address", "contained_facilities_ids"]
df = df.drop(columns=[c for c in cols_to_drop if c in df.columns])


def normalize_sport(val):
    if pd.isna(val):
        return np.nan
    tokens = [t.strip().lower() for t in str(val).split(";") if t.strip()]
    sport_map = {
        "motocross": "motors", "karting": "motors", "motor": "motors",
        "sci": "skiing", "snowboard": "snowboarding", "pesca": "fishing",
        "bowls": "boules", "paddle_tennis": "padel"
    }
    mapped = []
    for t in tokens:
        t_norm = sport_map.get(t, t)
        if t_norm not in mapped:
            mapped.append(t_norm)
    return ";".join(mapped) if mapped else np.nan

df["sport_discipline"] = df["sport_discipline"].apply(normalize_sport)

golf_values = {"golf", "mini_golf", "golf_miniature", "miniature_golf"}
df.loc[df["facility_type"].isin(golf_values) | df["sport_discipline"].isin(golf_values), "facility_type"] = "golf_course"

facility_type_map = {
    "sport_hall": "sports_centre", "fitness_station": "fitness_centre",
    "sports_hall": "sports_centre", "sports_center": "sports_centre",
    "water_park": "swimming_pool", "parking": "other", "playground": "other",
    "community_centre": "other", "park": "other", "fishing": "other",
    "school": "other", "disc_golf_course": "other", "shooting_ground": "other",
    "bowling_alley": "other"
}
df["facility_type"] = df["facility_type"].replace(facility_type_map)

access_map = {
    "public/customers": "public", "yes": "public", "permissive": "public",
    "customers": "customers", "members": "members",
    "permit": "restricted", "no": "restricted"
}
df["access_type"] = df["access_type"].replace(access_map)

df.loc[df["sport_discipline"].isna() & df["name"].str.contains("calcetto|calcio", case=False, na=False), "sport_discipline"] = "soccer"
df.loc[df["sport_discipline"].isna() & df["name"].str.contains("tamburello", case=False, na=False), "sport_discipline"] = "tamburello"
df.loc[df["sport_discipline"].isna() & df["name"].str.contains("skiroll", case=False, na=False), "sport_discipline"] = "skiing"
df["sport_discipline"] = df["sport_discipline"].fillna("unknown")

def impute_facility_type(row):
    if pd.notna(row["facility_type"]):
        return row["facility_type"]
    name = str(row["name"]).lower() if pd.notna(row["name"]) else ""
    sport = str(row["sport_discipline"]).lower()
    if "palestra" in name or "judo" in name:
        return "sports_centre"
    if "bocciodromo" in name or "bocce" in name or "skatepark" in name:
        return "pitch"
    if "stadio" in name or "salto" in name:
        return "stadium"
    if "kartodromo" in name or "pit lane" in name:
        return "track"
    if "padel" in sport:
        return "pitch"
    return "other"

df["facility_type"] = df.apply(impute_facility_type, axis=1)

# Synthetic names for plants left unnamed
def impute_name(row):
    if pd.notna(row["name"]) and str(row["name"]).strip() != "":
        return str(row["name"]).strip()
    ftype = row["facility_type"].replace("_", " ").title()
    muni = str(row["municipality_name"]).title() if pd.notna(row["municipality_name"]) else "Trentino"
    return f"{ftype} ({muni})"

df["name"] = df.apply(impute_name, axis=1)

# Sequential IDs
df = df.reset_index(drop=True)
df["facility_id"] = [f"fac_{i:04d}" for i in range(1, len(df) + 1)]

df_facility_sports = (
    df[["facility_id", "sport_discipline"]]
    .assign(sport=df["sport_discipline"].str.split(";"))
    .explode("sport")
    .drop(columns=["sport_discipline"])
)
df_facility_sports["sport"] = df_facility_sports["sport"].str.strip()
df_facility_sports = df_facility_sports.drop_duplicates().reset_index(drop=True)

df.to_csv("facilities.csv", index=False)
df_facility_sports.to_csv("facility_sports.csv", index=False)

print(f"Completato! 'facilities.csv': {len(df)} impianti | 'facility_sports.csv': {len(df_facility_sports)} relazioni.")