# data_engine.py
import os
import pandas as pd
import numpy as np
import pandas as pd

def aggregate_regional_data(df):
    """
    Groups multiple earthquakes in the same 55km Block_ID into a single analytical profile.
    """
    # Create an aggregation dictionary specifying how to handle overlapping data
    agg_logic = {
        'City': 'first',           # Keep the region name
        'Lat': 'first',            # Keep the snapped 55km coordinates
        'Lon': 'first',
        'Terrain': 'first',
        'Intensity_Metric': 'max', # CRITICAL: Show the absolute worst-case magnitude
        'Max_Vibration_PGA': 'max',# Worst-case structural force
        'Economic_Loss_Millions': 'sum', # Add up the total financial damage over the years
        'Affected_Population': 'max',    # Peak population affected in a single event
        'Depth_km': 'mean',        # Average depth of the faultline activity
        'Year': 'count'            # TRICK: We repurpose the Year column to show "Total Events"
    }
    
    # Group by the 55km block
    df_smart = df.groupby('Block_ID').agg(agg_logic).reset_index()
    
    # Rename the repurposed column so the frontend understands it
    df_smart = df_smart.rename(columns={'Year': 'Total_Historical_Events'})
    
    return df_smart

# Example usage in your pipeline:
# raw_df = load_disaster_data('earthquake', use_real_data=True)
# smart_df = aggregate_regional_data(raw_df)
# export_dashboard_html(smart_df, config, "earthquake_dashboard.html")
def generate_synthetic_data(disaster_type='earthquake'):
    """Internal fallback generator with HIGH-FIDELITY mock data for 3D UI testing."""
    np.random.seed(42) 
    
    # We map specific soil types to terrains to make the UI look highly analytical
    base_zones = [
        {'City': 'Delhi NCR', 'Lat': 28.6, 'Lon': 77.2, 'Terrain': 'Plain', 'State': 'Delhi', 'Soil': 'Alluvium'},
        {'City': 'Guwahati', 'Lat': 26.1, 'Lon': 91.7, 'Terrain': 'Forest', 'State': 'Assam', 'Soil': 'Silt / Clay'},
        {'City': 'Kutch', 'Lat': 23.3, 'Lon': 69.7, 'Terrain': 'Desert', 'State': 'Gujarat', 'Soil': 'Sandy / Arid'},
        {'City': 'Himalayan', 'Lat': 31.0, 'Lon': 77.0, 'Terrain': 'Mountain', 'State': 'HP', 'Soil': 'Granite Bedrock'},
        {'City': 'Andaman', 'Lat': 11.6, 'Lon': 92.7, 'Terrain': 'Coastal', 'State': 'Andaman', 'Soil': 'Marine Silt'},
        {'City': 'Deccan', 'Lat': 18.5, 'Lon': 73.8, 'Terrain': 'Plateau', 'State': 'Maharashtra', 'Soil': 'Basalt Rock'}
    ]

    data = []
    for year in range(2007, 2018):
        for evt in range(2):
            zone = base_zones[np.random.randint(0, len(base_zones))]
            lat = np.clip(zone['Lat'] + np.random.normal(0, 1.0), 8.0, 35.0)
            lon = np.clip(zone['Lon'] + np.random.normal(0, 1.0), 68.0, 97.0)
            
            # The 55km Snap Logic
            lat_55 = round(lat * 2) / 2
            lon_55 = round(lon * 2) / 2
            city_base = zone['City']
            safe_city = city_base.lower().replace(' ', '_')
            geo_id = f"loc_{str(lat_55).replace('.', '_')}_{str(lon_55).replace('.', '_')}_{safe_city}"
            
            # Core Metrics
            intensity = round(np.random.uniform(3.5, 9.2), 1)
            depth = round(np.random.uniform(5.0, 80.0), 1)
            
            # Advanced Analytical Metrics
            pga = round((intensity * 0.15) + np.random.uniform(0.01, 0.1), 3) # Peak Ground Accel
            pop = int(np.random.uniform(10000, 2500000))
            loss = round(np.random.uniform(10.0, 850.5), 1)
            
            # Randomly drop some data to test the "Graceful Degradation" of the UI
            if np.random.random() > 0.8: loss = None
            if np.random.random() > 0.9: depth = None

            record = {
                'City': f"{city_base} {year}-{evt+1}",
                'State': zone['State'],
                'Lat': round(lat, 4),
                'Lon': round(lon, 4),
                'Intensity_Metric': intensity, 
                'Depth_km': depth,
                'Soil_Type': zone['Soil'],
                'Max_Vibration_PGA': pga,
                'Affected_Population': pop,
                'Economic_Loss_Millions': loss,
                'Terrain': zone['Terrain'],
                'Year': year,
                'Block_ID': geo_id 
            }
            data.append(record)
            
    return pd.DataFrame(data)

def load_disaster_data(disaster_type='earthquake', use_real_data=False):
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