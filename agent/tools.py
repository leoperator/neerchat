from langchain_core.tools import tool
import pandas as pd
import argopy
from database.database import db, engine

@tool
def query_local_database(query: str) -> str:
    """
    Executes a SQL query against the local PostgreSQL database to answer a user's question.
    """
    print(f"--- Using Tool: query_local_database with query: {query} ---")
    try:
        with engine.connect() as connection:
            results_df = pd.read_sql_query(query, connection)

        if results_df.empty:
            return "The SQL query returned an empty result. No data was found for this query."
            
        # --- THE FINAL FIX ---
        # Instead of returning the entire dataset (which can be huge),
        # only return the first 20 rows as a string. This is enough for the
        # LLM to summarize without hitting API rate limits.
        return results_df.head(20).to_string()
        # --- END FIX ---

    except Exception as e:
        return f"Error executing SQL query: {e}. Please check your SQL syntax and ensure the table and column names are correct, lowercase, and double-quoted."

@tool
def fetch_new_argo_data(bounding_box: list[float], time_range: list[str]):
    """
    Fetches new ARGO float data for a given geographical area and time range, then loads it into the database.
    """
    print(f"--- Using Tool: fetch_new_argo_data with bbox: {bounding_box} and time: {time_range} ---")
    try:
        selection_box = bounding_box + time_range
        ds = argopy.DataFetcher().region(selection_box).to_xarray()
        
        df = ds.to_dataframe().reset_index()
        df.dropna(subset=['PRES'], inplace=True)

        if df.empty:
            return "No new data could be fetched from the ARGO servers for the specified region and time."
        
        profiles_df = df[['PLATFORM_NUMBER', 'CYCLE_NUMBER', 'LATITUDE', 'LONGITUDE', 'TIME']].drop_duplicates(subset=['PLATFORM_NUMBER', 'CYCLE_NUMBER']).reset_index(drop=True)
        profiles_df['profile_id'] = profiles_df.index
        
        measurements_df = pd.merge(df, profiles_df, on=['PLATFORM_NUMBER', 'CYCLE_NUMBER', 'LATITUDE', 'LONGITUDE', 'TIME'])
        measurements_df = measurements_df[['profile_id', 'PRES', 'TEMP', 'PSAL']]
        measurements_df.rename(columns={'PRES': 'pressure', 'TEMP': 'temperature', 'PSAL': 'salinity'}, inplace=True)
        
        profiles_df.columns = profiles_df.columns.str.lower()
        measurements_df.columns = measurements_df.columns.str.lower()
        
        profiles_df.to_sql('profiles', engine, if_exists='append', index=False)
        measurements_df.to_sql('measurements', engine, if_exists='append', index=False)
        
        return f"Successfully fetched and loaded {len(df)} new data points. The database is now updated."
    except Exception as e:
        return f"Error fetching new data: {e}"

