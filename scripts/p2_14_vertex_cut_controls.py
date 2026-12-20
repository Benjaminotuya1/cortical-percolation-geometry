"""Compare balanced exact vertex cuts with equal-count lesion masks."""

import argparse
import os

import numpy as np
import pandas as pd
from scipy.sparse.csgraph import connected_components

from p2_12_vertex_cut import (
    SEED,
    component_summary,
    knn_graph,
    minimum_vertex_cut,
)


DONORS = (
    "H20.33.001",
    "H20.33.004",
    "H20.33.040",
    "H21.33.023",
    "H21.33.025",
)
RANDOM_REPLICATES = 100


def largest_component_fraction(adj, keep):
    remaining = adj[keep][:, keep]
    count, labels = connected_components(remaining, directed=False)
    sizes = np.bincount(labels, minlength=count)
    return float(sizes.max() / int(keep.sum()))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True, help="SEA-AD coordinate parquet")
    parser.add_argument("--output", required=True, help="Output CSV path")
    parser.add_argument("--sample-size", type=int, default=6000)
    parser.add_argument("--k", type=int, default=6)
    args = parser.parse_args()

    cells = pd.read_parquet(args.data)
    rng = np.random.default_rng(SEED)
    rows = []

    for donor in DONORS:
        donor_cells = cells[cells.donor == donor]
        xy = donor_cells[["x", "y"]].to_numpy(dtype=float)
        xy = xy[rng.choice(len(xy), args.sample_size, replace=False)]
        n = len(xy)
        u, v, adj = knn_graph(xy, args.k)

        centered = xy - xy.mean(axis=0)
        _, vectors = np.linalg.eigh(np.cov(centered.T))
        long_axis = vectors[:, -1]
        short_axis = vectors[:, 0]
        long_projection = centered @ long_axis
        short_projection = centered @ short_axis
        threshold = np.quantile(long_projection, 0.5)
        source = np.flatnonzero(long_projection <= threshold)
        sink = np.flatnonzero(long_projection > threshold)
        cut, flow_value = minimum_vertex_cut(u, v, n, source, sink)
        removed_n = len(cut)

        masks = {
            "minimum_vertex_cut": cut,
            "compact_disc": np.argsort(np.sum(centered**2, axis=1))[:removed_n],
            "spanning_band": np.argsort(
                np.abs(short_projection - np.median(short_projection))
            )[:removed_n],
        }
        half_ids = np.flatnonzero(long_projection >= 0)
        half_order = np.argsort(
            np.abs(short_projection[half_ids] - np.median(short_projection))
        )
        masks["half_length_band"] = half_ids[half_order[:removed_n]]

        for geometry, removed in masks.items():
            keep = np.ones(n, dtype=bool)
            keep[removed] = False
            if geometry == "minimum_vertex_cut":
                cut_summary = component_summary(adj, keep, source, sink)
                largest = cut_summary["largest_component_fraction"]
            else:
                largest = largest_component_fraction(adj, keep)
            rows.append({
                "donor": donor,
                "geometry": geometry,
                "replicate": 0,
                "n_cells": n,
                "removed_cells": len(removed),
                "removed_fraction": len(removed) / n,
                "flow_value": flow_value if geometry == "minimum_vertex_cut" else np.nan,
                "largest_component_fraction": largest,
            })

        for replicate in range(1, RANDOM_REPLICATES + 1):
            removed = rng.choice(n, removed_n, replace=False)
            keep = np.ones(n, dtype=bool)
            keep[removed] = False
            rows.append({
                "donor": donor,
                "geometry": "random",
                "replicate": replicate,
                "n_cells": n,
                "removed_cells": removed_n,
                "removed_fraction": removed_n / n,
                "flow_value": np.nan,
                "largest_component_fraction": largest_component_fraction(adj, keep),
            })

        print(
            f"{donor}: balanced vertex cut={removed_n} "
            f"({100 * removed_n / n:.3f}%), flow={flow_value}",
            flush=True,
        )

    output_path = os.path.abspath(args.output)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    pd.DataFrame(rows).to_csv(output_path, index=False)
    print(f"Saved {len(rows)} rows to {output_path}")


if __name__ == "__main__":
    main()
