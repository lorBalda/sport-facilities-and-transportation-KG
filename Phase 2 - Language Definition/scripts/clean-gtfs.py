import pandas as pd
import os


PATH= "merged_gtfs/"
TABLES=["routes", "trips", "stops", "stop_times", "calendar"]
dfs={}

for t in TABLES:
    path = os.path.join(PATH, f"{t}.csv")
    dfs[t] = pd.read_csv(path, dtype=str)

dfs["routes"] = dfs["routes"].drop(columns=["agency_id", "route_color", "route_text_color"], errors="ignore")
dfs["trips"] = dfs["trips"].drop(columns=["shape_id","wheelchair_accessible","trip_short_name","block_id"], errors="ignore")
dfs["stops"] = dfs["stops"].drop(columns=["zone_id","wheelchair_boarding","location_type","parent_station","platform_code", "stop_desc"], errors="ignore")
dfs["stop_times"] = dfs["stop_times"].drop(columns=["pickup_type","drop_off_type","timepoint","shape_dist_traveled"], errors="ignore")

for t in TABLES:
    out_path = os.path.join(PATH, f"{t}.csv")
    dfs[t].to_csv(out_path, index=False)