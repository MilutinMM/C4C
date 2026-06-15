import pandas as pd
import json
import numpy as np
import geopandas as gpd
import shapely.wkt

# path to the table:
dataFolder = r'c:\Users\milenkovic\OneDrive - IIASA\Projects\C4C\data\TreeQuestCampaing\October2025'
tableName = r'\TreeQuest_2025_10_15_sub.csv'
tablePath = dataFolder + tableName

# read the data
rawTable = pd.read_csv(tablePath)

# define the json to seres function:
def json_to_series(text):
    keys, values = zip(*[item for item in json.loads(text).items()])
    return pd.Series(values, index=keys)

# expand the data
dataExpanded = pd.concat([rawTable, rawTable['SubmissionData'].apply(json_to_series)], axis=1)

#submSel = dataExpanded[dataExpanded.QuestSurveySubmissionId == '3a136193-ca70-31c2-bdf4-86fdca8743be']

# define the dic to seres function to extract multiple DBH measurements and other predefined attributes:
# (they are stored inside another dictionary)
def dict_to_series_selAttributes(myList):
    # set the exspected output but with no data case:
    keys_full = ['Diameter_dbh0', 'CircleHeight_dbh0', 'DiameterMethod_dbh0', 'PhonePositionCircleFit_dbh0', 
                 'Diameter_dbh1', 'CircleHeight_dbh1', 'DiameterMethod_dbh1', 'PhonePositionCircleFit_dbh1', 
                 'Diameter_dbh2', 'CircleHeight_dbh2', 'DiameterMethod_dbh2', 'PhonePositionCircleFit_dbh2', 
                 'Diameter_dbh3', 'CircleHeight_dbh3', 'DiameterMethod_dbh3', 'PhonePositionCircleFit_dbh3',
                 'NumDBHMeasurments']
    values_full = [np.nan, np.nan, 'NA', {}, 
                   np.nan, np.nan, 'NA', {}, 
                   np.nan, np.nan, 'NA', {}, 
                   np.nan, np.nan, 'NA', {},
                   0]
    # make initatl output:
    outSeries = pd.Series(values_full, index=keys_full)
    # deal with nan/empty submissions
    if isinstance(myList, float):
        return outSeries
    else:
        # set how many DBH Measurments were done:
        outSeries['NumDBHMeasurments'] = len(myList)
        # populate the rest of the values in the output:
        for myIndex, myDict in enumerate(myList):
            keys, values = zip(*[item for item in myDict.items()])
            attIndices = [keys.index(i) for i in ['Diameter', 'CircleHeight', 'DiameterMethod']]
            values_new = [values[ind] for ind in attIndices]
            # deal with additional attribute that was not from beginning reported by the app:
            if 'PhonePositionCircleFit' in keys:
                values_new.append(values[keys.index('PhonePositionCircleFit')])
            else:
                values_new.append({})
            # update values in the outSeries:
            startInd = myIndex*4
            endInd = startInd + 4
            outSeries[startInd : endInd] = values_new

        return outSeries
    

auxSeries = dataExpanded['Diameters'].apply(dict_to_series_selAttributes)

#df_newCols = pd.concat(auxSeries.reset_index(drop=True).to_list(), axis=0, join='inner')

dataFinal_selAtt = pd.concat([dataExpanded, auxSeries], axis=1)

dataFinal_selAtt.columns[-12:]


dataFinal_selAtt['treespecies'].unique()

dataFinal_selAtt['treespecies'].unique()

dataFinal_selAtt['plantNetCombo'].unique()

dataFinal_selAtt.iloc[1000]['plantNetCombo']

dataFinal_selAtt['plantNetCombo'].isna()

#-----------------------------------------------------------------------------------------
# remove entries (rows) with not identified tree species, i.e. with a value '' or nan:
#-----------------------------------------------------------------------------------------
rowIndList = dataFinal_selAtt[dataFinal_selAtt['treespecies'] == ''].index.tolist()
# drop the above rows
dataFinal_selAtt.drop(rowIndList, inplace=True)
# drop entry with None values:
dataFinal_selAtt = dataFinal_selAtt.dropna(subset=['treespecies', 'plantNetCombo'])

# drop empty fields:
dataFinal_selAtt.drop(columns=['PhonePositionCircleFit_dbh1'], inplace=True)
dataFinal_selAtt.drop(columns=['PhonePositionCircleFit_dbh2'], inplace=True)
dataFinal_selAtt.drop(columns=['PhonePositionCircleFit_dbh3'], inplace=True)

# ---------------------------
# export to parquest and json
# ----------------------------
dataFinal_selAtt.to_parquet(dataFolder + tableName.split('.')[0] + r'.parquet', compression=None)
dataFinal_selAtt.to_json(dataFolder + tableName.split('.')[0] + r'.json', compression=None)

# ---------------------------
# convert to geo-DataFrame:
# ---------------------------
# get the geometry
myGeometry = dataFinal_selAtt['LocationWKT'].map(shapely.wkt.loads)
# drop some unnecessary columns:
dataFinal_selAtt = dataFinal_selAtt.drop('LocationWKT', axis=1)

# make a geo-DataFrame:
gdf = gpd.GeoDataFrame(dataFinal_selAtt, crs="EPSG:4326", geometry=myGeometry)

# ---------------------------
# export to geojson
# ----------------------------
gdf.to_file(dataFolder + tableName.split('.')[0] + r'.geojson', driver='GeoJSON')

