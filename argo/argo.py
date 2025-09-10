import os
import pandas as pd
import argopy
from sqlalchemy import create_engine
from dotenv import load_dotenv

# --- CONFIGURATION ---
# Loads the DB_URL from your .env file
load_dotenv()
DB_URL = os.getenv("DB_URL")
if not DB_URL:
    raise ValueError("FATAL ERROR: Please set the full DB_URL from Supabase in your .env file.")

# --- DATA FETCHING ---
print("Fetching data from the Argo servers...")
# Using a one-week date range for faster testing. You can expand this later.
time_range = ['2025-08-01', '2025-08-07']
indian_ocean_box = [40, 100, -30, 30, 0, 6000]
selection_box = indian_ocean_box + time_range

argo_loader = argopy.DataFetcher()
ds = argo_loader.region(selection_box).to_xarray()
print("Data fetch complete!")

# --- DATA TRANSFORMATION ---
print("\nConverting and transforming data...")
df = ds.to_dataframe().reset_index()
df.dropna(subset=['PRES'], inplace=True)

# Create the profiles table
profiles_df = df[['PLATFORM_NUMBER', 'CYCLE_NUMBER', 'LATITUDE', 'LONGITUDE', 'TIME']].drop_duplicates(subset=['PLATFORM_NUMBER', 'CYCLE_NUMBER']).reset_index(drop=True)
profiles_df['profile_id'] = profiles_df.index

# Create the measurements table
measurements_df = pd.merge(df, profiles_df, on=['PLATFORM_NUMBER', 'CYCLE_NUMBER', 'LATITUDE', 'LONGITUDE', 'TIME'])
measurements_df = measurements_df[['profile_id', 'PRES', 'TEMP', 'PSAL']]
measurements_df.rename(columns={'PRES': 'pressure', 'TEMP': 'temperature', 'PSAL': 'salinity'}, inplace=True)

# --- CRITICAL FIX ---
# This guarantees all column names are lowercase before saving to the database.
profiles_df.columns = profiles_df.columns.str.lower()
measurements_df.columns = measurements_df.columns.str.lower()
print("\nEnsured all column names are lowercase for SQL compatibility.")
# --- END FIX ---

# --- DATA LOADING ---
try:
    engine = create_engine(DB_URL)
    print("\nLoading data into Supabase PostgreSQL...")

    # The if_exists='replace' flag will delete the old tables (with uppercase names)
    # and create new ones with the correct lowercase names.
    profiles_df.to_sql('profiles', engine, if_exists='replace', index=False)
    measurements_df.to_sql('measurements', engine, if_exists='replace', index=False)
    
    print("\nSUCCESS! Your Supabase cloud database is populated with lowercase column names.")
except Exception as e:
    print(f"\nAN ERROR OCCURRED: {e}")

