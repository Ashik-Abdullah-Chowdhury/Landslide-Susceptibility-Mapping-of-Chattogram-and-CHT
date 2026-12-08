# Data

The input rasters and vector layers are **not stored in this repository** (size and source licences).
Download them from the original sources below, then process them as described in the main README.

| Layer | Source | Dataset / ID | Notes |
|---|---|---|---|
| Elevation, slope, aspect, streams | USGS SRTM v3 via Google Earth Engine | `USGS/SRTMGL1_003` | 1 arc-second (about 30 m). Streams derived from the DEM, Strahler orders 3 to 6 |
| Rainfall | CHIRPS Daily via Google Earth Engine | `UCSB-CHG/CHIRPS/DAILY` | 2015-01-01 to 2026-01-01 (end date exclusive); mean of the annual totals, resampled to 30 m |
| LULC | Landsat 8 OLI Collection 2 Level 2 via Google Earth Engine | `LANDSAT/LC08/C02/T1_L2` | 2025 median composite; Random Forest (`ee.Classifier.smileRandomForest`); five classes |
| Geology | USGS geological data | n/a | Grouped into: unconsolidated sediments (`U`), sediments (`sed`), bedrock (`bed`), water body (`water`), lake (`lake`) |
| Roads | OpenStreetMap (2025) | n/a | Major roads only; pedestrian and cycle roads excluded |
| Faults | USGS fault lines | n/a | No faults are mapped in the far south of the study area |

## Files in this folder

- `ahp_matrix.csv`: the 9 x 9 pairwise comparison matrix (fractions allowed).
- `scoring_criteria.csv`: class limits (`lower`, `upper`) and scores (1 to 5) for each factor. For the two categorical factors (`lulc`, `geology`), the `code` column holds the integer raster code. The LULC codes follow the order used in the Google Earth Engine classification (0 water, 1 vegetation, 2 agriculture, 3 built-up, 4 bare land). The geology codes (1 to 5) are placeholders: edit them to match your geology raster.

## Processing rules

- All layers: WGS 1984 UTM Zone 46N (EPSG:32646), 30 m cells, snapped to the DEM, clipped to the study-area boundary.
- Distance layers: Euclidean distance in metres, calculated from the vector layers after projecting them to EPSG:32646.
