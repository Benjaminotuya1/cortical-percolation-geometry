"""Reproduce the two-dimensional lesion-mask and compact-disc sweeps."""

import argparse
import os

import numpy as np
import pandas as pd
from scipy.sparse.csgraph import connected_components

from p2_12_vertex_cut import knn_graph


DONORS = ("H20.33.001", "H20.33.004", "H21.33.023", "H21.33.025", "H20.33.040")
WIDTHS = (20, 40, 70, 100, 200, 400, 800)
DISC_MASSES = (1, 5, 10, 15, 20, 25, 30, 35, 40, 43, 46)


def largest_component_fraction(adj, keep):
    remaining = adj[keep][:, keep]
    count, labels = connected_components(remaining, directed=False)
    sizes = np.bincount(labels, minlength=count)
    return float(sizes.max() / int(keep.sum()))


def geometry_sweep(cells):
    rng = np.random.default_rng(7)
    rows = []
    for donor in DONORS:
        donor_cells = cells[cells.donor == donor]
        sample = donor_cells.sample(n=20000, random_state=1)
        xy = sample[["x", "y"]].to_numpy(dtype=float)
        n = len(xy)
        _, _, adj = knn_graph(xy, k=6)
        centered = xy - xy.mean(axis=0)
        _, vectors = np.linalg.eigh(np.cov(centered.T))
        long_projection = centered @ vectors[:, -1]
        short_projection = centered @ vectors[:, 0]
        length = float(np.ptp(long_projection))

        for width in WIDTHS:
            masks = {
                "line": np.abs(short_projection - np.median(short_projection)) <= width / 2,
                "half": (
                    (np.abs(short_projection - np.median(short_projection)) <= width / 2)
                    & (long_projection >= 0)
                ),
            }
            area = length * float(np.ptp(short_projection))
            radius = np.sqrt((width * length / 2) / np.pi)
            masks["disc"] = np.hypot(long_projection, short_projection) <= radius
            for geometry, removed_mask in masks.items():
                removed_n = int(removed_mask.sum())
                if removed_n == 0 or removed_n > 0.95 * n:
                    continue
                keep = ~removed_mask
                rows.append({
                    "donor": donor,
                    "n": n,
                    "geometry": geometry,
                    "width_um": width,
                    "mass": removed_n / n,
                    "giant": largest_component_fraction(adj, keep),
                })

            line_mask = masks["line"]
            removed_n = int(line_mask.sum())
            if 0 < removed_n < 0.95 * n:
                values = []
                for _ in range(5):
                    removed = rng.choice(n, removed_n, replace=False)
                    keep = np.ones(n, dtype=bool)
                    keep[removed] = False
                    values.append(largest_component_fraction(adj, keep))
                rows.append({
                    "donor": donor,
                    "n": n,
                    "geometry": "random",
                    "width_um": width,
                    "mass": removed_n / n,
                    "giant": float(np.median(values)),
                })
        print(f"{donor}: geometry sweep complete", flush=True)
    return pd.DataFrame(rows)


def compact_disc_sweep(cells):
    rng = np.random.default_rng(7)
    rows = []
    for donor in DONORS:
        donor_cells = cells[cells.donor == donor]
        sample = donor_cells.iloc[rng.choice(len(donor_cells), 20000, replace=False)]
        xy = sample[["x", "y"]].to_numpy(dtype=float)
        _, _, adj = knn_graph(xy, k=6)
        center = xy.mean(axis=0)
        distance = np.linalg.norm(xy - center, axis=1)
        order = np.argsort(distance)
        for mass in DISC_MASSES:
            removed_n = int(round(len(xy) * mass / 100))
            keep = np.ones(len(xy), dtype=bool)
            keep[order[:removed_n]] = False
            rows.append({
                "donor": donor,
                "mass": mass,
                "giant": largest_component_fraction(adj, keep),
            })
        print(f"{donor}: compact-disc sweep complete", flush=True)
    return pd.DataFrame(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True, help="SEA-AD coordinate parquet")
    parser.add_argument("--sweep-output", required=True)
    parser.add_argument("--disc-output", required=True)
    args = parser.parse_args()

    cells = pd.read_parquet(args.data)
    if not {"donor", "x", "y"}.issubset(cells.columns):
        raise ValueError("The parquet file must contain donor, x and y columns.")
    sweep = geometry_sweep(cells)
    disc = compact_disc_sweep(cells)
    os.makedirs(os.path.dirname(os.path.abspath(args.sweep_output)), exist_ok=True)
    os.makedirs(os.path.dirname(os.path.abspath(args.disc_output)), exist_ok=True)
    sweep.to_csv(args.sweep_output, index=False)
    disc.to_csv(args.disc_output, index=False)
    print(f"Saved geometry sweep: {args.sweep_output}")
    print(f"Saved compact-disc sweep: {args.disc_output}")


if __name__ == "__main__":
    main()
