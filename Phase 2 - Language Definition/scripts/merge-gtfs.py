import pandas as pd
import os

# Configura qui i percorsi/nomi dei tuoi 15 file
FEEDS = {
    "urb": {
        "folder": "google_transit_urbano_tte",              # Cambia con il percorso della cartella se sono in sottocartelle
        "prefix_file": "",   
    },
    "ext": {
        "folder": "google_transit_extraurbano_tte",
        "prefix_file": "",
    },
    "trn": {
        "folder": "gtfs_trentino_filtered",
        "prefix_file": "",
    },
}

TABLES = ["routes", "trips", "stops", "stop_times", "calendar"]
merged = {
    "routes": [],
    "trips": [],
    "stops": [],
    "stop_times": [],
    "calendar": []
}

def add_prefix(series, prefix):
    return prefix + series.astype(str).str.strip()

for pfx, cfg in FEEDS.items():
    id_prefix = f"{pfx}_"
    print(f"Elaborazione feed:  (prefisso '{id_prefix}')...")

    dfs = {}
    for t in TABLES:
        path = os.path.join(cfg["folder"], f"{cfg['prefix_file']}{t}.csv")
        dfs[t] = pd.read_csv(path, dtype=str) # Creo i vari dataframe relative alle 5 tabelle

    # riscrivo i prefissi 
    # 1. ROUTES
    dfs["routes"]["route_id"] = add_prefix(dfs["routes"]["route_id"], id_prefix)

    # 2. CALENDAR
    dfs["calendar"]["service_id"] = add_prefix(dfs["calendar"]["service_id"], id_prefix)

    # 3. TRIPS
    dfs["trips"]["trip_id"] = add_prefix(dfs["trips"]["trip_id"], id_prefix)
    dfs["trips"]["route_id"] = add_prefix(dfs["trips"]["route_id"], id_prefix)
    dfs["trips"]["service_id"] = add_prefix(dfs["trips"]["service_id"], id_prefix)

    # 4. STOPS
    dfs["stops"]["stop_id"] = add_prefix(dfs["stops"]["stop_id"], id_prefix)

    # 5. STOP_TIMES
    dfs["stop_times"]["trip_id"] = add_prefix(dfs["stop_times"]["trip_id"], id_prefix)
    dfs["stop_times"]["stop_id"] = add_prefix(dfs["stop_times"]["stop_id"], id_prefix)

    # Integrity check
    valid_routes = set(dfs["routes"]["route_id"])
    valid_services = set(dfs["calendar"]["service_id"])
    dfs["trips"] = dfs["trips"][
        dfs["trips"]["route_id"].isin(valid_routes) &
        dfs["trips"]["service_id"].isin(valid_services)
    ].copy()

    valid_trips = set(dfs["trips"]["trip_id"])
    valid_stops = set(dfs["stops"]["stop_id"])
    dfs["stop_times"] = dfs["stop_times"][
        dfs["stop_times"]["trip_id"].isin(valid_trips) &
        dfs["stop_times"]["stop_id"].isin(valid_stops)
    ].copy()

    for t in TABLES:
        merged[t].append(dfs[t])

os.makedirs("merged_gtfs", exist_ok=True)
for t in TABLES:
    df_final = pd.concat(merged[t], ignore_index=True) # sto concatenando i 3 dataframe per ogni table
    out_path = os.path.join("merged_gtfs", f"{t}.csv")
    df_final.to_csv(out_path, index=False)
    print(f"Salvato {out_path}: {len(df_final)} righe | Colonne: {list(df_final.columns)}")