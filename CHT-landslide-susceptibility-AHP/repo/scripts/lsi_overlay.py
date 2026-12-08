#!/usr/bin/env python3
"""Reclassify nine factor rasters to scores and compute the landslide susceptibility
index (LSI) by weighted linear combination.

Usage:
    python scripts/lsi_overlay.py --config config.json --out outputs/

config.json maps each factor to a raster path, e.g.
    {"slope": "rasters/slope.tif", "rainfall": "rasters/rainfall.tif", "lulc": "rasters/lulc.tif",
     "geology": "rasters/geology.tif", "road": "rasters/dist_road.tif", "elevation": "rasters/dem.tif",
     "river": "rasters/dist_river.tif", "fault": "rasters/dist_fault.tif", "aspect": "rasters/aspect.tif"}

All rasters must share the same grid (CRS, extent, cell size). Distance rasters must be in
metres (use a projected CRS such as EPSG:32646). LULC and geology rasters must contain
integer codes that match the `code` column in data/scoring_criteria.csv.

Outputs: LSI.tif (float32), LSI_class.tif (1-5), class_statistics.csv.
"""
import argparse
import json
import os
import sys

import numpy as np
import pandas as pd
import rasterio

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ahp_weights import ahp, load_matrix  # noqa: E402

FACTORS = ["slope", "rainfall", "lulc", "geology", "road", "elevation", "river", "fault", "aspect"]
CATEGORICAL = {"lulc", "geology"}
CLASS_NAMES = ["Very low", "Low", "Moderate", "High", "Very high"]
DEFAULT_BREAKS = [1.92, 2.28, 2.61, 2.98]  # natural breaks used in the paper
NODATA = -9999.0


def score_continuous(arr, rows, factor):
    rows = rows.sort_values("class_no")
    inner = rows["upper"].astype(float).to_numpy()[:-1]
    scores = rows["score"].astype(float).to_numpy()
    out = scores[np.digitize(arr, inner, right=True)]
    if factor == "aspect":
        out = np.where(arr < 0, 1.0, out)  # flat cells (aspect = -1) score 1
    return out


def score_categorical(arr, rows):
    out = np.full(arr.shape, np.nan)
    for _, r in rows.iterrows():
        out[arr == int(r["code"])] = float(r["score"])
    return out


def read_factor(path):
    with rasterio.open(path) as src:
        data = src.read(1, masked=True)
        prof = src.profile
    return data.astype("float64").filled(np.nan), prof


def compute_lsi(config, criteria, weights):
    lsi = None
    profile = None
    for fac in FACTORS:
        arr, prof = read_factor(config[fac])
        if profile is None:
            profile = prof
        elif (prof["width"], prof["height"], prof["transform"], prof["crs"]) != \
             (profile["width"], profile["height"], profile["transform"], profile["crs"]):
            raise ValueError(f"{fac} raster is not on the same grid as the others")
        rows = criteria[criteria["factor"] == fac]
        valid = ~np.isnan(arr)
        filled = np.where(valid, arr, 0.0)
        sc = score_categorical(filled, rows) if fac in CATEGORICAL else score_continuous(filled, rows, fac)
        sc = np.where(valid, sc, np.nan)
        part = weights[fac] * sc
        lsi = part if lsi is None else lsi + part
    return lsi, profile


def classify(lsi, breaks):
    cls = np.digitize(np.nan_to_num(lsi, nan=0.0), breaks, right=True) + 1
    return np.where(np.isnan(lsi), 0, cls).astype("uint8")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--matrix", default="data/ahp_matrix.csv")
    ap.add_argument("--criteria", default="data/scoring_criteria.csv")
    ap.add_argument("--breaks", help="four comma-separated upper limits (default: the paper's natural breaks)")
    ap.add_argument("--jenks", action="store_true", help="compute new natural breaks from the LSI (needs jenkspy)")
    args = ap.parse_args()

    with open(args.config) as f:
        config = json.load(f)
    names, A = load_matrix(args.matrix)
    w, lam, ci, cr = ahp(A)
    weights = dict(zip(names, w))
    print(f"AHP: lambda_max={lam:.4f} CI={ci:.4f} CR={cr:.4f}")
    criteria = pd.read_csv(args.criteria)

    lsi, profile = compute_lsi(config, criteria, weights)
    os.makedirs(args.out, exist_ok=True)

    p = profile.copy()
    p.update(dtype="float32", count=1, nodata=NODATA, compress="lzw")
    with rasterio.open(os.path.join(args.out, "LSI.tif"), "w", **p) as dst:
        dst.write(np.where(np.isnan(lsi), NODATA, lsi).astype("float32"), 1)

    vals = lsi[~np.isnan(lsi)]
    print(f"LSI min={vals.min():.4f} max={vals.max():.4f} mean={vals.mean():.4f} sd={vals.std():.4f}")
    if args.jenks:
        import jenkspy
        sample = vals if vals.size < 200000 else np.random.default_rng(0).choice(vals, 200000, replace=False)
        breaks = jenkspy.jenks_breaks(sample, n_classes=5)[1:-1]
    elif args.breaks:
        breaks = [float(b) for b in args.breaks.split(",")]
    else:
        breaks = DEFAULT_BREAKS
    print("class breaks (upper limits):", [round(float(b), 4) for b in breaks])

    cls = classify(lsi, breaks)
    p = profile.copy()
    p.update(dtype="uint8", count=1, nodata=0, compress="lzw")
    with rasterio.open(os.path.join(args.out, "LSI_class.tif"), "w", **p) as dst:
        dst.write(cls, 1)

    cell_km2 = abs(profile["transform"].a * profile["transform"].e) / 1e6
    counts = np.bincount(cls.ravel(), minlength=6)[1:6]
    total = counts.sum()
    stats = pd.DataFrame({"class": CLASS_NAMES, "cells": counts, "area_km2": counts * cell_km2,
                          "area_pct": counts / total * 100})
    stats.to_csv(os.path.join(args.out, "class_statistics.csv"), index=False)
    print(stats.to_string(index=False, float_format=lambda x: f"{x:.2f}"))


if __name__ == "__main__":
    main()
