# %%
import numpy as np
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats

# path to the data:
dataFolder = '/home/milenkovic/hdrive/Data/C4C/BruckMur/'
merged_tq = gpd.read_parquet(dataFolder + 'BruckMur_2026_05_19_merged_iiasa_efi_TQ_UTM33N.parquet')
merged_inv = gpd.read_parquet(dataFolder + 'BruckMur_2026_05_19_merged_iiasa_efi_UTM33N.parquet')

# TreeQuest diameter is in m, inventory dbh is in cm -> convert TreeQuest to cm
merged_tq['dbh_tq'] = merged_tq['DiameterMean'] * 100


# IIASA height is stored as text (one value is 'unclear') -> convert to numbers, non-numbers become NaN
for df in (merged_tq, merged_inv):
    df['h_iiasa'] = pd.to_numeric(df['h_iiasa'].str.replace(',', '.'), errors='coerce')

pointColor = '#257de0'
lineColor = '#666666'


def plot_comparison(panels, unit, outFile):
    # panels: list of (data, x column, y column, x label, y label, title)
    fig, axes = plt.subplots(1, len(panels), figsize=(5 * len(panels), 5))
    for ax, (df, xCol, yCol, xLabel, yLabel, title) in zip(axes, panels):
        d = df[[xCol, yCol]].dropna()
        x, y = d[xCol], d[yCol]

        # regression line with 95% confidence band
        sns.regplot(data=d, x=xCol, y=yCol, ax=ax, ci=95, scatter=False,
                    color=pointColor, line_kws={'linewidth': 2})
        ax.scatter(x, y, s=40, color=pointColor, edgecolor='white', linewidth=1, zorder=3)

        # 1:1 line over the common range of both axes
        lo = min(x.min(), y.min()) * 0.9
        hi = max(x.max(), y.max()) * 1.1
        ax.plot([lo, hi], [lo, hi], color=lineColor, linestyle='--', linewidth=1)
        ax.set_xlim(lo, hi)
        ax.set_ylim(lo, hi)
        ax.set_aspect('equal')

        # statistics: R2 and equation of the linear regression, RMSE and MAE of y vs x
        fit = stats.linregress(x, y)
        r2 = fit.rvalue ** 2
        sign = '+' if fit.intercept >= 0 else '−'
        equation = f'y = {fit.slope:.2f}x {sign} {abs(fit.intercept):.2f}'
        rmse = np.sqrt(np.mean((y - x) ** 2))
        mae = np.mean(np.abs(y - x))
        ax.text(0.04, 0.96, f'R² = {r2:.2f}\n{equation}\nRMSE = {rmse:.1f} {unit}\nMAE = {mae:.1f} {unit}\nn = {len(d)}',
                transform=ax.transAxes, va='top', ha='left', fontsize=11,
                bbox={'facecolor': 'white', 'edgecolor': '#cccccc', 'boxstyle': 'round'})

        ax.set_xlabel(xLabel)
        ax.set_ylabel(yLabel)
        ax.set_title(title, loc='left')
        ax.grid(color='#e6e6e6', linewidth=0.8)
        ax.set_axisbelow(True)
        legendHandles = [
            (plt.Line2D([], [], color=pointColor, linewidth=2),
             plt.Rectangle((0, 0), 1, 1, color=pointColor, alpha=0.2, linewidth=0)),
            plt.Line2D([], [], color=lineColor, linestyle='--', linewidth=1),
        ]
        ax.legend(legendHandles, ['regression (95% CI)', '1:1 line'], loc='lower right', frameon=False)

    fig.tight_layout()
    fig.savefig(outFile, dpi=150)
    plt.show()


# %%
# --- diameter comparison ---
plot_comparison([
    (merged_tq, 'dbh_iiasa', 'dbh_tq', 'IIASA DBH (cm)', 'TreeQuest DBH (cm)', '(a) TreeQuest vs IIASA'),
    (merged_tq, 'dbh_efi', 'dbh_tq', 'EFI DBH (cm)', 'TreeQuest DBH (cm)', '(b) TreeQuest vs EFI'),
    (merged_inv, 'dbh_iiasa', 'dbh_efi', 'IIASA DBH (cm)', 'EFI DBH (cm)', '(c) EFI vs IIASA'),
], 'cm', dataFolder + 'BruckMur_2026_05_19_diameter_comparison.png')

# %%
# --- height comparison (all heights in m) ---
plot_comparison([
    (merged_tq, 'h_iiasa', 'TreeHeight', 'IIASA height (m)', 'TreeQuest height (m)', '(a) TreeQuest vs IIASA'),
    (merged_tq, 'h_efi', 'TreeHeight', 'EFI height (m)', 'TreeQuest height (m)', '(b) TreeQuest vs EFI'),
    (merged_inv, 'h_iiasa', 'h_efi', 'IIASA height (m)', 'EFI height (m)', '(c) EFI vs IIASA'),
], 'm', dataFolder + 'BruckMur_2026_05_19_height_comparison.png')

# %%
# --- spatial plot: EFI tree positions and TreeQuest record positions (UTM33N) ---
tq_points = gpd.GeoSeries.from_wkt(merged_tq['geometry_tq'], crs=merged_tq.crs)
tqColor = '#f47230'

fig, ax = plt.subplots(figsize=(8, 8))

# thin line from each TreeQuest record to the EFI position of the same treeId
for tqPoint, efiPoint in zip(tq_points, merged_tq.geometry):
    if efiPoint is not None and not efiPoint.is_empty:
        ax.plot([tqPoint.x, efiPoint.x], [tqPoint.y, efiPoint.y], color='#bbbbbb', linewidth=0.8, zorder=1)

ax.scatter(merged_inv.geometry.x, merged_inv.geometry.y, s=40, color=pointColor,
           edgecolor='white', linewidth=1, zorder=2, label=f'EFI inventory trees (n = {len(merged_inv)})')
ax.scatter(tq_points.x, tq_points.y, s=40, color=tqColor, marker='^',
           edgecolor='white', linewidth=1, zorder=3, label=f'TreeQuest records (n = {len(tq_points)})')
ax.plot([], [], color='#bbbbbb', linewidth=0.8, label='TreeQuest record → EFI tree (same treeId)')

ax.set_aspect('equal')
ax.set_xlabel('Easting (m, UTM33N)')
ax.set_ylabel('Northing (m, UTM33N)')
ax.ticklabel_format(useOffset=False, style='plain')
ax.set_title('Tree positions: EFI inventory and TreeQuest', loc='left')
ax.grid(color='#e6e6e6', linewidth=0.8)
ax.set_axisbelow(True)
ax.legend(loc='upper left', bbox_to_anchor=(0, -0.1), frameon=False)

fig.tight_layout()
fig.savefig(dataFolder + 'BruckMur_2026_05_19_tree_positions.png', dpi=150)
plt.show()
