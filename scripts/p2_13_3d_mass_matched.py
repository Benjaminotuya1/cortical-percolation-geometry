"""Compare equal-cell-count lesion masks in synthetic extruded cortical graphs."""

import argparse
import os

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from scipy.sparse.csgraph import connected_components

from p2_12_vertex_cut import knn_graph


DONORS = (
    "H20.33.001",
    "H20.33.004",
    "H20.33.040",
    "H21.33.023",
    "H21.33.025",
)
MASS_FRACTIONS = (0.05, 0.075, 0.10)
LAYERS = 40
HALF_WINDOW_UM = 600.0
MAX_CELLS_PER_LAYER = 5000


def largest_component(adj, keep):
    remaining = adj[keep][:, keep]
    count, labels = connected_components(remaining, directed=False)
    sizes = np.bincount(labels, minlength=count)
    total = int(keep.sum())
    return float(sizes.max() / total), float(
        np.sort(sizes)[-2] / total
    ) if count > 1 else 0.0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    cells = pd.read_parquet(args.data)
    rng = np.random.default_rng(11)
    rows = []

    for donor in DONORS:
        donor_cells = cells[cells.donor == donor]
        xy_all = donor_cells[["x", "y"]].to_numpy(dtype=float)
        histogram, x_edges, y_edges = np.histogram2d(
            xy_all[:, 0], xy_all[:, 1], bins=24
        )
        i, j = np.unravel_index(np.argmax(histogram), histogram.shape)
        center_x = 0.5 * (x_edges[i] + x_edges[i + 1])
        center_y = 0.5 * (y_edges[j] + y_edges[j + 1])

        window = (
            (np.abs(xy_all[:, 0] - center_x) < HALF_WINDOW_UM)
            & (np.abs(xy_all[:, 1] - center_y) < HALF_WINDOW_UM)
        )
        xy = xy_all[window]
        if len(xy) > MAX_CELLS_PER_LAYER:
            xy = xy[rng.choice(len(xy), MAX_CELLS_PER_LAYER, replace=False)]

        spacing = float(np.median(cKDTree(xy).query(xy, k=2)[0][:, 1]))
        z_values = np.arange(LAYERS, dtype=float) * spacing
        depth = float(z_values[-1])
        points = []
        for z in z_values:
            jittered = xy + rng.normal(0, 0.25 * spacing, xy.shape)
            points.append(np.column_stack((
                jittered,
                np.full(len(jittered), z),
            )))
        points = np.vstack(points)
        n = len(points)
        u, v, adj = knn_graph(points, k=6)
        center_z = 0.5 * depth

        shape_scores = {
            "cylinder_z": np.hypot(
                points[:, 0] - center_x, points[:, 1] - center_y
            ),
            "sheet_x": np.abs(points[:, 0] - center_x),
            "sheet_y": np.abs(points[:, 1] - center_y),
            "sphere": np.sqrt(
                (points[:, 0] - center_x) ** 2
                + (points[:, 1] - center_y) ** 2
                + (points[:, 2] - center_z) ** 2
            ),
        }

        for fraction in MASS_FRACTIONS:
            removed_n = int(round(fraction * n))
            shape_results = {}
            for shape, score in shape_scores.items():
                removed = np.argpartition(score, removed_n - 1)[:removed_n]
                keep = np.ones(n, dtype=bool)
                keep[removed] = False
                largest, second = largest_component(adj, keep)
                shape_results[shape] = largest
                rows.append({
                    "donor": donor,
                    "lesion": shape,
                    "target_mass_fraction": fraction,
                    "removed_cells": removed_n,
                    "actual_mass_fraction": removed_n / n,
                    "largest_component_fraction": largest,
                    "second_component_fraction": second,
                    "nodes": n,
                    "spacing_um": spacing,
                    "depth_um": depth,
                })

            for replicate in range(10):
                removed = rng.choice(n, removed_n, replace=False)
                keep = np.ones(n, dtype=bool)
                keep[removed] = False
                largest, second = largest_component(adj, keep)
                rows.append({
                    "donor": donor,
                    "lesion": f"random_{replicate + 1}",
                    "target_mass_fraction": fraction,
                    "removed_cells": removed_n,
                    "actual_mass_fraction": removed_n / n,
                    "largest_component_fraction": largest,
                    "second_component_fraction": second,
                    "nodes": n,
                    "spacing_um": spacing,
                    "depth_um": depth,
                })
            print(
                f"{donor} mass={fraction:.3f}: "
                + ", ".join(
                    f"{shape}={value:.3f}"
                    for shape, value in shape_results.items()
                ),
                flush=True,
            )

    output_path = os.path.abspath(args.output)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    pd.DataFrame(rows).to_csv(output_path, index=False)
    print(f"Saved {len(rows)} rows to {output_path}")


if __name__ == "__main__":
    main()
