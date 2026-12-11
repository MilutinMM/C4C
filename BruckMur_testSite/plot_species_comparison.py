# %%
import numpy as np
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap

# path to the data:
dataFolder = '/home/milenkovic/hdrive/Data/C4C/BruckMur/'
merged_tq = gpd.read_parquet(dataFolder + 'BruckMur_2026_05_19_merged_iiasa_efi_TQ_UTM33N.parquet')

# %%
# --- harmonise species names ---
# TreeQuest: plantNetCombo is '<confidence>% <Genus species>'
tqSplit = merged_tq['plantNetCombo'].str.extract(r'^\s*([\d.]+)%\s*(.+?)\s*$')
merged_tq['tq_confidence'] = tqSplit[0].astype(float)
merged_tq['tq_species'] = tqSplit[1]
merged_tq['tq_genus'] = merged_tq['tq_species'].str.split().str[0]

# EFI: Latin names, oaks only as 'Quercus sp.' (genus level)
merged_tq['efi_genus'] = merged_tq['species_efi'].str.split().str[0]

# IIASA: English / German common names -> genus
iiasaToGenus = {
    'oak': 'Quercus', 'eiche': 'Quercus', 'dead oak': 'Quercus',
    'beech': 'Fagus', 'buche': 'Fagus',
    'spruce': 'Picea', 'silver fir': 'Abies',
    'lime': 'Tilia', 'linde': 'Tilia',
    'schwarzkiefer': 'Pinus',  # black pine, Pinus nigra
    'cherry': 'Prunus', 'larix': 'Larix',
}
merged_tq['iiasa_genus'] = merged_tq['species_iiasa'].str.strip().str.lower().map(iiasaToGenus)
unmapped = merged_tq.loc[merged_tq['species_iiasa'].notna() & merged_tq['iiasa_genus'].isna(), 'species_iiasa']
if len(unmapped):
    print('IIASA names without a genus mapping:', sorted(unmapped.unique()))


def match(tq, ref):
    # 1 = match, 0 = no match, NaN = no reference
    return np.where(ref.isna(), np.nan, (tq == ref).astype(float))


merged_tq['match_genus_efi'] = match(merged_tq['tq_genus'], merged_tq['efi_genus'])
merged_tq['match_genus_iiasa'] = match(merged_tq['tq_genus'], merged_tq['iiasa_genus'])
# species level only where EFI gives a species (not 'Quercus sp.')
efiSpecies = merged_tq['species_efi'].where(~merged_tq['species_efi'].str.endswith(' sp.', na=False))
merged_tq['match_species_efi'] = match(merged_tq['tq_species'], efiSpecies)

# %%
# --- agreement rates ---
rates = pd.DataFrame([
    ('Genus vs EFI', merged_tq['match_genus_efi']),
    ('Genus vs IIASA', merged_tq['match_genus_iiasa']),
    ('Species vs EFI', merged_tq['match_species_efi']),
], columns=['comparison', 'values'])
rates['n'] = rates['values'].apply(lambda v: int(v.notna().sum()))
rates['matches'] = rates['values'].apply(lambda v: int(np.nansum(v)))
rates['percent'] = 100 * rates['matches'] / rates['n']
print(rates[['comparison', 'matches', 'n', 'percent']].to_string(index=False))

print(merged_tq[['treeId', 'tq_confidence', 'tq_species', 'species_efi', 'species_iiasa',
                 'match_genus_efi', 'match_genus_iiasa', 'match_species_efi']]
      .sort_values('tq_confidence', ascending=False).to_string(index=False))

# %%
# --- figure: record-by-record match table + agreement rates ---
matchColor = '#257de0'
noMatchColor = '#f47230'
noRefColor = '#eeeeee'

table = merged_tq.sort_values('tq_confidence', ascending=False).reset_index(drop=True)
# cell codes: 0 = no reference, 1 = no match, 2 = match; the TreeQuest column itself is neutral
codes = np.column_stack([
    np.zeros(len(table)),
    np.nan_to_num(table['match_genus_efi'], nan=-1) + 1,
    np.nan_to_num(table['match_genus_iiasa'], nan=-1) + 1,
])
cellText = np.column_stack([
    table['tq_species'],
    table['species_efi'].fillna('–'),
    table['species_iiasa'].fillna('–') + table['iiasa_genus'].map(lambda g: f' ({g})' if isinstance(g, str) else ''),
])

fig, (axT, axR) = plt.subplots(1, 2, figsize=(14, 0.38 * len(table) + 2.2),
                               gridspec_kw={'width_ratios': [3, 1.2]})

axT.imshow(codes, cmap=ListedColormap([noRefColor, noMatchColor, matchColor]), vmin=0, vmax=2, aspect='auto')
for r in range(codes.shape[0]):
    for c in range(codes.shape[1]):
        textColor = 'white' if codes[r, c] in (1, 2) and c > 0 else '#191919'
        axT.text(c, r, cellText[r, c], ha='center', va='center', fontsize=9, color=textColor,
                 style='italic' if c < 2 else 'normal')
# white gaps between cells
axT.set_xticks(np.arange(-0.5, 3), minor=True)
axT.set_yticks(np.arange(-0.5, len(table)), minor=True)
axT.grid(which='minor', color='white', linewidth=2)
axT.tick_params(which='minor', length=0)
axT.set_xticks(range(3), ['TreeQuest (PlantNet)', 'EFI', 'IIASA'])
axT.xaxis.tick_top()
axT.set_yticks(range(len(table)),
               [f'{t}  ({c:.0f}%)' for t, c in zip(table['treeId'], table['tq_confidence'])], fontsize=9)
axT.set_ylabel('treeId  (PlantNet confidence)')
for side in axT.spines.values():
    side.set_visible(False)
axT.set_title('Genus agreement per TreeQuest record (sorted by PlantNet confidence)', loc='left', pad=28)
axT.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=matchColor),
                    plt.Rectangle((0, 0), 1, 1, color=noMatchColor),
                    plt.Rectangle((0, 0), 1, 1, color=noRefColor)],
           labels=['same genus as TreeQuest', 'different genus', 'no reference'],
           loc='upper left', bbox_to_anchor=(0, -0.01), ncol=3, frameon=False)

# agreement rates
y = np.arange(len(rates))
axR.barh(y, rates['percent'], color=matchColor, height=0.5)
axR.barh(y, 100 - rates['percent'], left=rates['percent'], color=noMatchColor, height=0.5)
for yi, (p, m, n) in enumerate(zip(rates['percent'], rates['matches'], rates['n'])):
    axR.text(2, yi, f'{p:.0f}%  ({m}/{n})', va='center', ha='left', color='white', fontsize=10, fontweight='bold')
axR.set_yticks(y, rates['comparison'])
axR.invert_yaxis()
axR.set_xlim(0, 100)
axR.set_xlabel('TreeQuest records (%)')
axR.set_title('TreeQuest agreement', loc='left')
for side in ('top', 'right'):
    axR.spines[side].set_visible(False)

fig.tight_layout()
fig.savefig(dataFolder + 'BruckMur_2026_05_19_species_comparison.png', dpi=150)
plt.show()
