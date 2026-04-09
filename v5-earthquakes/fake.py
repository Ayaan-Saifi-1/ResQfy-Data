# fake.py
import os
import pandas as pd
import numpy as np

def create_mock_live_data(disaster_type='earthquake', num_records=15):
    """Generates a standalone CSV file to mimic a downloaded dataset (Strictly 2007-2017)."""
    print(f"🛠️ Generating mock 'real' data for {disaster_type}...")
    np.random.seed(99) # Using a different seed so the data looks distinct
    
    base_zones = [
        {'City': 'Delhi NCR', 'Lat': 28.6, 'Lon': 77.2, 'Terrain': 'Plain', 'State': 'Delhi'},
        {'City': 'Guwahati', 'Lat': 26.1, 'Lon': 91.7, 'Terrain': 'Forest', 'State': 'Assam'},
        {'City': 'Kutch', 'Lat': 23.3, 'Lon': 69.7, 'Terrain': 'Desert', 'State': 'Gujarat'}
    ]

    data = []
    for i in range(num_records):
        zone = base_zones[np.random.randint(0, len(base_zones))]
        lat = np.clip(zone['Lat'] + np.random.normal(0, 1.0), 8.0, 35.0)
        lon = np.clip(zone['Lon'] + np.random.normal(0, 1.0), 68.0, 97.0)
        
        # Slightly higher intensities to simulate major events
        intensity = round(np.random.uniform(5.5, 9.0), 1)
        
        # STRICTLY ENFORCE 2007 TO 2017
        random_year = np.random.randint(2007, 2018) 
        
        # Coordinate-based naming logic
        city_base = zone['City']
        safe_city = city_base.lower().replace(' ', '_')
        lat_str = str(round(lat, 1)).replace('.', '_')
        lon_str = str(round(lon, 1)).replace('.', '_')
        geo_id = f"loc_{lat_str}_{lon_str}_{safe_city}"
            
        record = {
            'City': f"{city_base} [LIVE-MOCK {i+1}]",
            'State': zone['State'],
            'Lat': round(lat, 4),
            'Lon': round(lon, 4),
            'Intensity_Metric': intensity, 
            'Terrain': zone['Terrain'],
            'Year': random_year, # Uses the constrained year
            'Block_ID': geo_id 
        }
        data.append(record)
        
    df = pd.DataFrame(data)
    
    # Create the data folder if it doesn't exist
    os.makedirs('data/real', exist_ok=True)
    
    # Save as CSV
    filepath = f"data/real/{disaster_type}_live_feed.csv"
    df.to_csv(filepath, index=False)
    
    print(f"✅ Mock live data saved to: {filepath}")
    print(f"📊 Total records generated: {len(df)}")
    print("⏳ Timeframe: 2007 - 2017\n")

if __name__ == "__main__":
    create_mock_live_data('earthquake')