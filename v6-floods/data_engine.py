# data_engine.py
import os
import pandas as pd
import numpy as np

def generate_synthetic_data(disaster_type='flood'):
    """Internal fallback generator with HIGH-FIDELITY mock data for 3D UI testing."""
    np.random.seed(42) 
    
    # 4 Core Geographical Profiles mapped EXACTLY to the 3D .glb files
    base_zones = [
        {'City': 'Brahmaputra Basin', 'Lat': 26.2, 'Lon': 91.7, 'Terrain': 'River Valley', 'base_rain': 400, 'base_depth': 8.0, 'pop': 1200000},
        {'City': 'Gangetic Plains', 'Lat': 25.6, 'Lon': 85.1, 'Terrain': 'Floodplain', 'base_rain': 250, 'base_depth': 4.0, 'pop': 4500000},
        {'City': 'Mumbai Coast', 'Lat': 19.0, 'Lon': 72.8, 'Terrain': 'Coastal Delta', 'base_rain': 600, 'base_depth': 3.5, 'pop': 8500000},
        {'City': 'Bangalore Catchment', 'Lat': 12.9, 'Lon': 77.5, 'Terrain': 'Urban Catchment', 'base_rain': 180, 'base_depth': 2.0, 'pop': 3200000}
    ]

    data = []
    for year in range(2007, 2018):
        for evt in range(2):
            zone = base_zones[np.random.randint(0, len(base_zones))]
            
            # Add slight variance to coordinates so bubbles scatter naturally
            lat = np.clip(zone['Lat'] + np.random.normal(0, 0.5), 8.0, 35.0)
            lon = np.clip(zone['Lon'] + np.random.normal(0, 0.5), 68.0, 97.0)
            
            # The 55km Snap Logic
            lat_55 = round(lat * 2) / 2
            lon_55 = round(lon * 2) / 2
            city_base = zone['City']
            safe_city = city_base.lower().replace(' ', '_')
            geo_id = f"FLD_{str(lat_55).replace('.', '_')}_{str(lon_55).replace('.', '_')}_{safe_city}"
            
            # Core Flood Metrics
            severity_multiplier = np.random.uniform(0.8, 2.5) 
            rain = int(zone["base_rain"] * severity_multiplier)
            depth = round(zone["base_depth"] * (severity_multiplier ** 1.2), 1)
            
            # Advanced Analytical Metrics
            pop = int(zone["pop"] * np.random.uniform(0.1, 0.8))
            loss = int((depth * pop) / 15000) # Economic loss tied directly to flood depth
            
            record = {
                'City': f"{city_base} {year}-{evt+1}",
                'Lat': round(lat, 4),
                'Lon': round(lon, 4),
                'Rainfall_mm': rain, 
                'Flood_Depth_Meters': depth,
                'Affected_Population': pop,
                'Economic_Loss_Millions': loss,
                'Terrain': zone['Terrain'], # This maps to the correct .glb file!
                'Year': year,
                'Block_ID': geo_id 
            }
            data.append(record)
            
    # Sort chronologically so the timeline scrubber works perfectly
    df = pd.DataFrame(data)
    df = df.sort_values(by="Year").reset_index(drop=True)
    return df

def load_disaster_data(disaster_type='flood', use_real_data=False):
    """Master router: Safely attempts to load files, falls back if missing."""
    if not use_real_data:
        print(f"[DATA] Generating internal SYNTHETIC data for {disaster_type}...")
        return generate_synthetic_data(disaster_type)
    else:
        print(f"[DATA] Searching for REAL dataset for {disaster_type}...")
        csv_path = f"data/real/{disaster_type}_live_feed.csv"
        parquet_path = f"data/real/{disaster_type}_live_feed.parquet"
        
        if os.path.exists(csv_path):
            print(f"📥 SUCCESS: Loaded CSV from {csv_path}")
            return pd.read_csv(csv_path)
        elif os.path.exists(parquet_path):
            print(f"📥 SUCCESS: Loaded Parquet from {parquet_path}")
            return pd.read_parquet(parquet_path)
        else:
            print(f"\n❌ ERROR: Could not find real data files. Reverting to synthetic data...\n")
            return generate_synthetic_data(disaster_type)