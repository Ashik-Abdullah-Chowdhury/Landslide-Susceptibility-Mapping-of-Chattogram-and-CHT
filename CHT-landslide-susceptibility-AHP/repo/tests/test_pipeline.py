"""Smoke tests: AHP weights reproduce the paper, and the overlay runs on synthetic rasters.
Run with:  python tests/test_pipeline.py   (or pytest)
"""
import json
import os
import subprocess
import sys
import tempfile

import numpy as np
import rasterio
from rasterio.transform import from_origin

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from ahp_weights import ahp, load_matrix  # noqa: E402


def test_ahp_weights_and_cr():
    names, A = load_matrix(os.path.join(ROOT, "data", "ahp_matrix.csv"))
    w, lam, ci, cr = ahp(A)
    got = dict(zip(names, np.round(w * 100, 1)))
    assert abs(w.sum() - 1) < 1e-9
    assert got["slope"] == 29.3 and got["rainfall"] == 20.0 and got["lulc"] == 13.9
    assert got["geology"] == 9.9 and got["road"] == 8.5 and got["aspect"] == 2.5
    assert abs(lam - 9.198) < 0.001 and abs(cr - 0.017) < 0.001


def test_overlay_on_synthetic_rasters():
    rng = np.random.default_rng(1)
    h = w_ = 40
    tr = from_origin(400000, 2500000, 30, 30)
    layers = {
        "slope": rng.uniform(0, 70, (h, w_)), "rainfall": rng.uniform(2800, 3900, (h, w_)),
        "lulc": rng.integers(0, 5, (h, w_)), "geology": rng.integers(1, 6, (h, w_)),
        "road": rng.uniform(0, 20000, (h, w_)), "elevation": rng.uniform(-30, 1000, (h, w_)),
        "river": rng.uniform(0, 10000, (h, w_)), "fault": rng.uniform(0, 50000, (h, w_)),
        "aspect": rng.uniform(-1, 360, (h, w_)),
    }
    with tempfile.TemporaryDirectory() as d:
        cfg = {}
        for k, v in layers.items():
            p = os.path.join(d, f"{k}.tif")
            with rasterio.open(p, "w", driver="GTiff", height=h, width=w_, count=1, dtype="float32",
                               crs="EPSG:32646", transform=tr, nodata=-9999) as dst:
                dst.write(v.astype("float32"), 1)
            cfg[k] = p
        cpath = os.path.join(d, "config.json")
        with open(cpath, "w") as fh:
            json.dump(cfg, fh)
        out = os.path.join(d, "out")
        subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "lsi_overlay.py"), "--config", cpath, "--out", out,
                        "--matrix", os.path.join(ROOT, "data", "ahp_matrix.csv"),
                        "--criteria", os.path.join(ROOT, "data", "scoring_criteria.csv")], check=True)
        with rasterio.open(os.path.join(out, "LSI.tif")) as src:
            lsi = src.read(1, masked=True)
        assert lsi.min() >= 1 and lsi.max() <= 5 and lsi.count() == h * w_
        with rasterio.open(os.path.join(out, "LSI_class.tif")) as src:
            c = src.read(1)
        assert c.min() >= 1 and c.max() <= 5


if __name__ == "__main__":
    test_ahp_weights_and_cr()
    test_overlay_on_synthetic_rasters()
    print("all tests passed")
