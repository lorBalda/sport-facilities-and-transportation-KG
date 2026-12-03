import json
import pandas as pd

# convert the geojson file into a csv one

def clean_osm_geojson(input_geojson_path, output_csv_path):
    with open(input_geojson_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    rows = []
    for feat in data.get("features", []):
        props = feat.get("properties", {})
        geom = feat.get("geometry", {})
        coords = geom.get("coordinates", [])

        # Verify that the geometry is a valid Point [lon, lat]
        if geom.get("type") == "Point" and len(coords) >= 2:
            lon, lat = coords[0], coords[1]
        else:
            continue

        # Don't consider private facilities
        if props.get("access") == "private":
            continue
        name = props.get("name")
        if not name or str(name).strip() == "":
            name=None

        # Constructs the address by combining street and civic if present
        street = props.get("addr:street", "")
        housenumber = props.get("addr:housenumber", "")
        address = f"{street} {housenumber}".strip() if street else None

        rows.append({
            "facility_id": props.get("@id"),
            "name": str(name).strip(),
            "facility_type": props.get("leisure") or props.get("amenity"),
            "sport_discipline": props.get("sport"),
            "access_type": props.get("access", "public/customers"),
            "municipality": props.get("addr:city"),
            "address": address,
            "operator": props.get("operator"),
            "website": props.get("website"),
            "latitude": float(lat),
            "longitude": float(lon),
            "source": "OpenStreetMap"
        })

    df_osm = pd.DataFrame(rows)
    
    df_osm = df_osm.drop_duplicates(subset=["facility_id"])
    
    # Save in CSV UTF-8 standard
    df_osm.to_csv(output_csv_path, index=False, encoding="utf-8")
    print(f"[OSM] Salvate {len(df_osm)} strutture in '{output_csv_path}'")
    return df_osm

if __name__ == "__main__":
    df_osm = clean_osm_geojson("osm_facilities.geojson", "osm-facilities.csv")