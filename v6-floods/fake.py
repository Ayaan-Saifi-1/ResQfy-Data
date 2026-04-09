# fake.py
import pandas as pd
import numpy as np
import random

def generate_synthetic_flood_data():
    """Generates a highly realistic synthetic dataset for Indian Flood Analysis."""
    
    # 4 Core Geographical Profiles
    profiles = [
        {"name": "Brahmaputra Basin", "lat": 26.2, "lon": 91.7, "terrain": "River Valley", "base_rain": 400, "base_depth": 8.0, "pop": 1200000},
        {"name": "Gangetic Plains", "lat": 25.6, "lon": 85.1, "terrain": "Floodplain", "base_rain": 250, "base_depth": 4.0, "pop": 4500000},
        {"name": "Mumbai Coast", "lat": 19.0, "lon": 72.8, "terrain": "Coastal Delta", "base_rain": 600, "base_depth": 3.5, "pop": 8500000},
        {"name": "Bangalore Catchment", "lat": 12.9, "lon": 77.5, "terrain": "Urban Catchment", "base_rain": 180, "base_depth": 2.0, "pop": 3200000}
    ]
    
    records = []
    
    for profile in profiles:
        # Generate 3 to 5 historical flood events per region between 2007 and 2017
        num_events = random.randint(3, 5)
        years = random.sample(range(2007, 2018), num_events)
        
        for year in years:
            # Randomize severity
            severity_multiplier = random.uniform(0.8, 2.5) 
            
            rain = int(profile["base_rain"] * severity_multiplier)
            depth = round(profile["base_depth"] * (severity_multiplier ** 1.2), 1)
            loss = int((depth * profile["pop"]) / 15000) # Economic loss tied to depth and population
            
            # 55km Grid ID generation
            lat_grid = round(profile["lat"] * 2) / 2
            lon_grid = round(profile["lon"] * 2) / 2
            block_id = f"FLD_{lat_grid}_{lon_grid}_{profile['terrain'][:4].upper()}"
            
            records.append({
                "City": f"{profile['name']} {year}-{random.randint(1,4)}",
                "Lat": profile["lat"],
                "Lon": profile["lon"],
                "Year": year,
                "Rainfall_mm": rain,
                "Flood_Depth_Meters": depth,
                "Terrain": profile["terrain"],
                "Affected_Population": int(profile["pop"] * random.uniform(0.1, 0.8)),
                "Economic_Loss_Millions": loss,
                "Block_ID": block_id
            })
            
    df = pd.DataFrame(records)
    df = df.sort_values(by="Year").reset_index(drop=True)
    
    return df

if __name__ == "__main__":
    df = generate_synthetic_flood_data()
    df.to_csv("synthetic_floods.csv", index=False)
    print("✅ Synthetic Flood Data Generated!")