import pandas as pd
import geopandas as gpd

# path to the table:
dataFolder = r'c:\Users\milenkovic\OneDrive - IIASA\Projects\C4C\data\BruckMur'
tablePath = dataFolder + r'\tree_inventory_structured.csv'

# read the data
rawTable = pd.read_csv(tablePath)

# correct some attribute names and errors in table:
rawTable['Plot'] = 1
rawTable = rawTable.rename(columns={"Plot": "plotId"})
rawTable = rawTable.rename(columns={"Tree": "treeId"})
rawTable = rawTable.rename(columns={"Species": "species_iiasa"})
rawTable = rawTable.rename(columns={"DBH": "dbh_iiasa"})
rawTable = rawTable.rename(columns={"Height": "h_iiasa"})
rawTable = rawTable.rename(columns={"Crown": "note_iiasa"})

# ---------------------------
# export the data
# ---------------------------
rawTable.to_parquet(dataFolder + r'\BruckMur_2026_05_19_inventory_iiasa.parquet', compression=None)

