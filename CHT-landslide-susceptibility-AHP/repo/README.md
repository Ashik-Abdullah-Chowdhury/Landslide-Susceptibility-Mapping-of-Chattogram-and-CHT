# Landslide susceptibility mapping of Chattogram and the Chittagong Hill Tracts, Bangladesh

GIS-based landslide susceptibility map for Chattogram district and the three Chittagong Hill Tracts (CHT) districts
(Rangamati, Khagrachhari, Bandarban), made with nine conditioning factors, the Analytic Hierarchy Process (AHP)
for the weights, and a weighted linear combination at 30 m resolution.

![Landslide susceptibility map](figures/fig4_susceptibility_map.png)

## Summary

- **Study area:** 17,622 km², roughly 21.2° to 23.7° N and 91.3° to 92.7° E.
- **Factors (AHP weight):** slope (29.3%), rainfall (20.0%), LULC (13.9%), geology (9.9%), distance from roads (8.5%),
  elevation (6.7%), distance from streams (5.6%), distance from faults (3.6%), aspect (2.5%).
- **AHP consistency:** lambda_max = 9.198, CI = 0.0247, CR = 0.017 (RI = 1.45 for n = 9).
- **LSI:** minimum 1.06, maximum 4.60, mean 2.39, standard deviation 0.42. Classified with natural breaks (Jenks).

| Class | LSI range | Area (km²) | Area (%) |
|---|---|---|---|
| Very low | 1.06–1.92 | 2,447.29 | 13.9 |
| Low | 1.92–2.28 | 4,758.36 | 27.0 |
| Moderate | 2.28–2.61 | 5,202.17 | 29.5 |
| High | 2.61–2.98 | 3,868.25 | 22.0 |
| Very high | 2.98–4.60 | 1,345.82 | 7.6 |

- **LULC accuracy:** overall 91.3%, kappa 0.89 (46 validation points).

> **Important limitation:** no landslide inventory was available, so the map has **not been validated** (no ROC/AUC or
> frequency-ratio test). The AHP judgements come from the literature only. Treat the map as a regional screening
> product, not a predictive model or a basis for site-specific decisions.

## Repository structure

```
data/         AHP matrix and scoring criteria (CSV), data sources and processing rules
scripts/      ahp_weights.py (AHP weights and CR), lsi_overlay.py (reclassify + weighted sum + classes)
tests/        smoke tests (run on synthetic rasters)
workbook/     Excel workbook with live AHP calculations, scoring criteria, calculator and results
figures/      Figures 1 to 4 and the nine factor maps
docs/         Manuscript (add your Word/PDF file here)
```

## Quick start

```bash
pip install -r requirements.txt

# 1. AHP weights and consistency ratio
python scripts/ahp_weights.py data/ahp_matrix.csv

# 2. Reclassify the nine rasters and compute the LSI
#    (rasters must share one 30 m UTM grid; see data/README.md)
python scripts/lsi_overlay.py --config config.json --out outputs/

# 3. Smoke tests
python tests/test_pipeline.py
```

`config.json` maps each factor name (`slope`, `rainfall`, `lulc`, `geology`, `road`, `elevation`, `river`, `fault`, `aspect`)
to its raster file. By default the script uses the natural-break class limits from the paper (1.92, 2.28, 2.61, 2.98);
use `--breaks a,b,c,d` for your own limits or `--jenks` to compute new natural breaks.

The original analysis was run in Google Earth Engine (data preparation) and ArcMap 10.8 (Euclidean distance,
Reclassify and Weighted Sum). The Python scripts reproduce the weighting and overlay steps in open-source tools.

## Workbook

`workbook/AHP_Landslide_Susceptibility_Chattogram_CHT.xlsx` has the pairwise matrix with live weight and CR formulas,
the scoring criteria with relation and significance for each factor, an LSI calculator for a single location, and the
final results (class areas, LULC confusion matrix).

## Data

Input data are not included. See [`data/README.md`](data/README.md) for sources and processing rules.

## Licence

Code and documentation: MIT licence (see `LICENSE`). Input datasets keep their original licences
(SRTM, Landsat, CHIRPS, USGS, OpenStreetMap).

## Citation

[Add the citation once the paper is published.]
