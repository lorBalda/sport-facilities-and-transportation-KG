import os
import pandas as pd


INPUT_DIR = "raw-data/trenitalia"  # GTFS Trenitalia
OUTPUT_DIR = "cleaned-data/gtfs_trentino_filtered" 
KEEP_FULL_TRIP = (
    False  # False = only stops on the Ala-Mezzocorona and Trento-Bassano sections
)

# Trento-Bassano stops
STOPS_VALSUGANA = [
    "02520",  # Bassano del Grappa
    "02504",  # Solagna
    "02503",  # S. Nazario
    "02502",  # Carpanè Valstagna
    "02501",  # S. Marino
    "02500",  # Cismon del Grappa
    "02319",  # Primolano
    "02318",  # Tezze di Grigno
    "02317",  # Grigno
    "02315",  # Strigno
    "02314",  # Borgo Valsugana Est
    "02313",  # Borgo Valsugana Centro
    "02312",  # Roncegno Bagni-Marter
    "02309",  # Levico
    "02308",  # Caldonazzo
    "02307",  # Calceranica
    "02306",  # S. Cristoforo al Lago-Ischia
    "02305",  # Pergine
    "02302",  # Povo
    "02300",  # Villazzano
    "02013",  # Trento S. Bartolameo
    "02003",  # Trento S. Chiara
    "02038",  # Trento
]

STOPS_BRENNERO = [
    "02049",  # Ala
    "02048",  # Serravalle
    "02046",  # Mori
    "02044",  # Rovereto
    "02047",  # Calliano
    "02038",  # Trento
    "02037",  # Lavis
    "02035",  # Mezzocorona
]

TARGET_PREFIXES = set(STOPS_VALSUGANA + STOPS_BRENNERO)


def filter_gtfs():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    stops = pd.read_csv(f"{INPUT_DIR}/stops.txt", dtype={"stop_id": str})
    stop_times = pd.read_csv(
        f"{INPUT_DIR}/stop_times.txt", dtype={"stop_id": str, "trip_id": str}
    )
    trips = pd.read_csv(
        f"{INPUT_DIR}/trips.txt",
        dtype={"route_id": str, "trip_id": str, "service_id": str},
    )
    routes = pd.read_csv(f"{INPUT_DIR}/routes.txt", dtype={"route_id": str})
    calendar = pd.read_csv(
        f"{INPUT_DIR}/calendar.txt", dtype={"service_id": str}
    )

    stop_times["base_stop_id"] = stop_times["stop_id"].str.split(":").str[0]

    # Identifying trips that reach at least 2 stops in the target corridors
    in_corridor = stop_times["base_stop_id"].isin(TARGET_PREFIXES)
    stops_per_trip = (
        stop_times[in_corridor].groupby("trip_id")["base_stop_id"].nunique()
    )
    valid_trip_ids = set(stops_per_trip[stops_per_trip >= 2].index)

    # Cascade filtering
    if KEEP_FULL_TRIP:
        filtered_stop_times = stop_times[
            stop_times["trip_id"].isin(valid_trip_ids)
        ].copy()
    else:
        filtered_stop_times = stop_times[
            stop_times["trip_id"].isin(valid_trip_ids) & in_corridor
        ].copy()

    filtered_stop_times.drop(columns=["base_stop_id"], inplace=True)

    # Filter trips
    filtered_trips = trips[trips["trip_id"].isin(valid_trip_ids)].copy()

    # Filter routes
    valid_route_ids = set(filtered_trips["route_id"])
    filtered_routes = routes[routes["route_id"].isin(valid_route_ids)].copy()

    # Filter calendar
    valid_service_ids = set(filtered_trips["service_id"])
    filtered_calendar = calendar[
        calendar["service_id"].isin(valid_service_ids)
    ].copy()

    # Filter stops
    used_stop_ids = set(filtered_stop_times["stop_id"])
    used_base_ids = set(
        filtered_stop_times["stop_id"].str.split(":").str[0]
    ) | {f"{b}:station" for b in TARGET_PREFIXES}
    filtered_stops = stops[
        stops["stop_id"].isin(used_stop_ids | used_base_ids)
    ].copy()

    # 
    filtered_stops.to_csv(f"{OUTPUT_DIR}/stops.txt", index=False)
    filtered_stop_times.to_csv(f"{OUTPUT_DIR}/stop_times.txt", index=False)
    filtered_trips.to_csv(f"{OUTPUT_DIR}/trips.txt", index=False)
    filtered_routes.to_csv(f"{OUTPUT_DIR}/routes.txt", index=False)
    filtered_calendar.to_csv(f"{OUTPUT_DIR}/calendar.txt", index=False)

    print(f"Esportazione completata in '{OUTPUT_DIR}':")
    print(f" - routes.txt:     {len(filtered_routes)} righe")
    print(f" - trips.txt:      {len(filtered_trips)} righe")
    print(f" - stops.txt:      {len(filtered_stops)} righe")
    print(f" - stop_times.txt: {len(filtered_stop_times)} righe")
    print(f" - calendar.txt:   {len(filtered_calendar)} righe")


if __name__ == "__main__":
    filter_gtfs()