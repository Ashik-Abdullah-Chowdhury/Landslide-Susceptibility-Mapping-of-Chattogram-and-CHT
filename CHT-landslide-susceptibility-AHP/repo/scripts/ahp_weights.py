#!/usr/bin/env python3
"""AHP priority weights and consistency ratio from a pairwise comparison matrix.

Usage:
    python scripts/ahp_weights.py data/ahp_matrix.csv [--out weights.csv]

The matrix CSV has factor names in the first column and header row. Cells may be
numbers or fractions such as 1/3.
"""
import argparse
from fractions import Fraction

import numpy as np
import pandas as pd

# Saaty random index by matrix order n (Saaty, 2008)
RI = {1: 0.0, 2: 0.0, 3: 0.52, 4: 0.89, 5: 1.11, 6: 1.25, 7: 1.35, 8: 1.40,
      9: 1.45, 10: 1.49, 11: 1.52, 12: 1.54, 13: 1.56, 14: 1.58, 15: 1.59}


def load_matrix(path):
    """Read the matrix CSV; returns (factor names, numpy array)."""
    df = pd.read_csv(path, index_col=0, dtype=str)
    A = np.array([[float(Fraction(str(v).strip())) for v in row] for row in df.to_numpy()])
    return list(df.index), A


def ahp(A, iters=500, tol=1e-12):
    """Principal-eigenvector weights by power iteration, plus lambda_max, CI and CR."""
    n = A.shape[0]
    w = np.ones(n) / n
    for _ in range(iters):
        w_new = A @ w
        w_new /= w_new.sum()
        if np.abs(w_new - w).max() < tol:
            w = w_new
            break
        w = w_new
    lam = float(((A @ w) / w).mean())
    ci = (lam - n) / (n - 1)
    cr = ci / RI[n] if RI.get(n, 0) > 0 else 0.0
    return w, lam, ci, cr


def geometric_mean_weights(A):
    g = np.prod(A, axis=1) ** (1.0 / A.shape[0])
    return g / g.sum()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("matrix", help="CSV with the pairwise comparison matrix")
    ap.add_argument("--out", help="optional CSV to write the weights to")
    args = ap.parse_args()

    names, A = load_matrix(args.matrix)
    w, lam, ci, cr = ahp(A)
    g = geometric_mean_weights(A)
    out = pd.DataFrame({"factor": names, "weight": w, "weight_pct": w * 100,
                        "geometric_mean_pct": g * 100}).sort_values("weight", ascending=False)
    print(out.to_string(index=False, float_format=lambda x: f"{x:.4f}"))
    print(f"\nlambda_max = {lam:.4f}   CI = {ci:.4f}   CR = {cr:.4f}   "
          f"({'consistent' if cr < 0.10 else 'INCONSISTENT: revise judgements'})")
    if args.out:
        out.to_csv(args.out, index=False)
        print(f"weights written to {args.out}")


if __name__ == "__main__":
    main()
