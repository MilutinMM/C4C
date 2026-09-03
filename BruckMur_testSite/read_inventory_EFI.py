import pandas as pd
import geopandas as gpd
import numpy as np
from pyproj import Geod
from pyproj import Transformer
#
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# path to the table:
dataFolder = r'c:\Users\milenkovic\OneDrive - IIASA\Projects\C4C\data\BruckMur'
tablePath = dataFolder + r'\EFI_inventory_dataQ1.csv'
# tree location measurments table:
locMeasPath = dataFolder + r'\EFI_inventory_dataQ1_locationMeasurments.csv'

# plot lower left origin absolute coordinates:
ll_lat = 47.412213
ll_lon = 15.247787



# convert to wgs84/utm33N (EPSG:32633) as this is local projection for Burck Mur:
transformer = Transformer.from_crs("EPSG:4326", "EPSG:32633", always_xy=True)
ll_x, ll_y = transformer.transform(ll_lon, ll_lat)

# correct the LL plot corrdinates to the 1st quadrant center point (quadrant is 30mx30m)
ll_xc1, ll_yc1 = ll_x + 0.5 * 30 + 15 , ll_y + 0.5 * 30 - 15


# read the data
rawTable = pd.read_csv(tablePath)
locMeas = pd.read_csv(locMeasPath)

# plot azimuth (deg):
PlotAZ = locMeas['Plot azimuth'][0]


# select only plot Q1:
locMeas = locMeas[locMeas['Tree No'] < 2000]

# select the columns of interest:
rawTable = rawTable[["Tree No", "TrSpec", "d 1.3 [cm]",
                     "h [m]", "BA [m²]", "V [m³]",
                     "xplot", "yplot"
                     ]].copy()

# correct some attribute names in table:
rawTable = rawTable.rename(columns={"Tree No": "treeId"})
rawTable = rawTable.rename(columns={"TrSpec": "species_efi"})
rawTable = rawTable.rename(columns={"d 1.3 [cm]": "dbh_efi"})
rawTable = rawTable.rename(columns={"h [m]": "h_efi"})
rawTable = rawTable.rename(columns={"BA [m²]": "BA_efi"})
rawTable = rawTable.rename(columns={"V [m³]": "V_efi"})
#
locMeas = locMeas.rename(columns={"Tree No": "treeId"})

# -------------------------------
# deal with the location data:
# -------------------------------
# calculate my coordinates:
# convert to counterclocwise measured from x-axis:
az_y_cw = locMeas["AZ"]   +   PlotAZ        # degrees, 0 at +Y, clockwise
#az_y_cw = locMeas["AZ"]
alpha_x_ccw_deg = (az_y_cw) % 360
alpha = np.deg2rad(alpha_x_ccw_deg)

r = locMeas["D"]
#
locMeas["x_calc"] = r * np.sin(alpha)
locMeas["y_calc"] = r * np.cos(alpha)

plt.figure(figsize=(8, 8))
plt.scatter(locMeas["x_calc"], locMeas["y_calc"], s=10)
for _, row in locMeas.iterrows():
    plt.annotate(str(row["treeId"].astype(int)),
                 xy=(row["x_calc"], row["y_calc"]),
                 fontsize=6, ha='center', va='bottom')
plt.xlabel("x in QMP")
plt.ylabel("y in QMP")
plt.title("Tree Locations")
plt.axis("equal")  # keeps aspect ratio square so coords aren't distorted
plt.tight_layout()
plt.savefig(dataFolder + r'\locMeas_plot.png', dpi=150)

# convert to utm 33N/wgs84 (epsg:32633)
locMeas["x_proj"] = ll_xc1 + locMeas["x_calc"]
locMeas["y_proj"] = ll_yc1 + locMeas["y_calc"]

# plotting
plt.figure(figsize=(8, 8))
plt.scatter(locMeas["x_proj"], locMeas["y_proj"], s=10)
for _, row in locMeas.iterrows():
    plt.annotate(str(row["treeId"].astype(int)),
                 xy=(row["x_proj"], row["y_proj"]),
                 fontsize=6, ha='center', va='bottom')
plt.xlabel("x utm33N")
plt.ylabel("y utm33n")
plt.title("Tree Locations")
plt.axis("equal")  # keeps aspect ratio square so coords aren't distorted
plt.tight_layout()
plt.savefig(dataFolder + r'\locMeas_plot_utm33N.png', dpi=150)
# --------------------------------
# mearge tables and make geopandas dataset
# --------------------------------
merged = rawTable.merge(locMeas, on="treeId", how="left")
#
gdf = gpd.GeoDataFrame(
    merged,
    geometry=gpd.points_from_xy(merged["x_proj"], merged["y_proj"]),
    crs="EPSG:32633"
)

# ---------------------------
# export the data
# ---------------------------
gdf.to_parquet(dataFolder + r'\BruckMur_2026_05_19_inventory_efi_treeLoc_UTM33N.parquet', compression=None)
gdf.to_file(dataFolder + r'\BruckMur_2026_05_19_inventory_efi_treeLoc_UTM33N.geojson', driver='GeoJSON')


