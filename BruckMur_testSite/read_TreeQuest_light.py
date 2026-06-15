import pandas as pd
import geopandas as gpd

# path to the table:
dataFolder = r'c:\Users\milenkovic\OneDrive - IIASA\Projects\C4C\data\BruckMur'
tablePath = dataFolder + r'\3a0edfe5-a586-f561-e229-6714efe6033e_submissions_new_TreeQuest.csv'

# read the data
rawTable = pd.read_csv(tablePath)

# ---------------------------
# convert to geo-DataFrames:
# ---------------------------
# (1) get the geometry from user location input:
user_coords = rawTable["sourceLocation"].astype(str).str.split(";", n=1, expand=True)
lat_user = pd.to_numeric(user_coords[0].str.strip(), errors="coerce")
lon_user = pd.to_numeric(user_coords[1].str.strip(), errors="coerce")
#
gdf_user = gpd.GeoDataFrame(rawTable, geometry=gpd.points_from_xy(lon_user, lat_user), crs="EPSG:4326")

# (2) get the geometry from the location recorded by app:
gdf_app = gpd.GeoDataFrame(rawTable, geometry=gpd.points_from_xy(rawTable["Longitude"], rawTable["Latitude"]), crs="EPSG:4326")

# ---------------------------
# export the data
# ---------------------------
gdf_user.to_parquet(dataFolder + r'\BruckMur_2026_05_19_TQ_userLocation.parquet', compression=None)
gdf_app.to_parquet(dataFolder + r'\BruckMur_2026_05_19_TQ_appLocation.parquet', compression=None)



