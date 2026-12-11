# %%
import pandas as pd
import geopandas as gpd

# path to the data:
dataFolder = '/home/milenkovic/hdrive/Data/C4C/BruckMur/'
files = {
    'iiasa': dataFolder + 'BruckMur_2026_05_19_inventory_iiasa.parquet',
    'efi': dataFolder + 'BruckMur_2026_05_19_inventory_efi_treeLoc_UTM33N.parquet',
    'tq': dataFolder + 'BruckMur_2026_05_19_TQ_userLocation.parquet',
}


def read_table(path):
    # the EFI and TreeQuest files are GeoParquet, the IIASA file is a plain parquet
    try:
        return gpd.read_parquet(path)
    except ValueError:
        return pd.read_parquet(path)


# read all files
tables = {name: read_table(path) for name, path in files.items()}

# %%
# print the attributes (columns) of each file
for name, df in tables.items():
    print(f'\n=== {name}: {len(df)} rows, {len(df.columns)} columns ({type(df).__name__}) ===')
    print(df.dtypes.to_string())
    print('\nfirst rows:')
    print(df.head(3).to_string())

# %%
# --- spatial filter of TreeQuest: keep points within 1 km of the EFI plot center ---
bufferRadius = 1000  # m
efiCrs = tables['efi'].crs  # UTM33N (EPSG:32633)
plotCenter = tables['efi'].geometry.union_all().centroid
plotBuffer = plotCenter.buffer(bufferRadius)

tq_utm = tables['tq'].to_crs(efiCrs)  # TreeQuest is WGS84 lat/lon (EPSG:4326)
tq_utm['dist_to_center_m'] = tq_utm.distance(plotCenter)
tq_filtered = tq_utm[tq_utm.within(plotBuffer)].copy()
print(f'EFI plot center (UTM33N): {plotCenter.x:.1f}, {plotCenter.y:.1f}')
print(f'TreeQuest records: {len(tq_utm)} in total, {len(tq_filtered)} within {bufferRadius} m')

# clean treeId: drop rows without treeId, keep only the number before '_' (e.g. '1012_2' -> 1012)
tq_filtered = tq_filtered.dropna(subset=['treeId'])
tq_filtered['treeId'] = tq_filtered['treeId'].str.split('_').str[0].astype('int64')
print(f'TreeQuest records with a treeId: {len(tq_filtered)}')

# %%
# --- explore the filtered TreeQuest records ---
pd.set_option('display.max_columns', None)
tq_filtered[['Id', 'UserId', 'treeId', 'plantNetCombo', 'DiameterMean', 'TreeHeight',
             'dist_to_center_m', 'CreationTime']]

# %%
# --- merge 1: IIASA + EFI inventories on treeId (one row per tree) ---
merged_inv = tables['efi'].merge(tables['iiasa'], on='treeId', how='outer')
merged_inv = gpd.GeoDataFrame(merged_inv, geometry='geometry', crs=efiCrs)

# keep only the selected columns
merged_inv = merged_inv[['treeId', 'species_efi', 'dbh_efi', 'h_efi', 'BA_efi', 'V_efi',
                         'x_proj', 'y_proj', 'geometry', 'plotId',
                         'species_iiasa', 'dbh_iiasa', 'h_iiasa', 'note_iiasa']]
print(f'IIASA + EFI: {len(merged_inv)} rows, {len(merged_inv.columns)} columns')

merged_inv.to_parquet(dataFolder + 'BruckMur_2026_05_19_merged_iiasa_efi_UTM33N.parquet', compression=None)

# %%
# --- merge 2: TreeQuest records + IIASA/EFI inventory on treeId ---
# only TreeQuest records are kept: inventory trees without a TreeQuest record are dropped,
# a tree measured several times in TreeQuest gets one row per measurement
tq = pd.DataFrame(tq_filtered.rename(columns={'geometry': 'geometry_tq'}))
tq['geometry_tq'] = gpd.GeoSeries(tq['geometry_tq'], crs=efiCrs).to_wkt()

merged_tq = tq.merge(pd.DataFrame(merged_inv), on='treeId', how='left', suffixes=('_tq', ''))
merged_tq = gpd.GeoDataFrame(merged_tq, geometry='geometry', crs=efiCrs)  # geometry = EFI tree location

# keep only the selected columns (geometry = EFI tree location, geometry_tq = TreeQuest location as WKT)
keepColumns = ['Id', 'CreationTime', 'treeId',
               'plantNetCombo', 'treeAlive', 'treeDamaged', 'treePlanted',
               'DiameterMin', 'DiameterMax', 'DiameterMean', 'BranchingHeight', 'TreeHeight',
               'species_efi', 'dbh_efi', 'h_efi', 'BA_efi', 'V_efi',
               'species_iiasa', 'dbh_iiasa', 'h_iiasa', 'note_iiasa',
               'geometry', 'geometry_tq']
merged_tq = merged_tq[keepColumns]
print(f'TreeQuest + IIASA + EFI: {len(merged_tq)} rows ({merged_tq["treeId"].nunique()} trees), '
      f'{len(merged_tq.columns)} columns')
print(f'TreeQuest treeIds not in the inventory: {sorted(set(tq["treeId"]) - set(merged_inv["treeId"]))}')

merged_tq.to_parquet(dataFolder + 'BruckMur_2026_05_19_merged_iiasa_efi_TQ_UTM33N.parquet', compression=None)
