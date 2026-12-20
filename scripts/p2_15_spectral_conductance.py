"""Compute balanced Fiedler-sweep conductance for SEA-AD spatial graphs."""

import argparse
import os

import numpy as np
import pandas as pd
from scipy.sparse.csgraph import connected_components, laplacian
from scipy.sparse.linalg import eigsh

from p2_12_vertex_cut import K, SEED, knn_graph


BALANCE = (0.40, 0.60)


def spectral_conductance(xy, donor, sample_n, k=K):
    n = len(xy)
    u, v, adj = knn_graph(xy, k)
    component_count, _ = connected_components(adj, directed=False)
    if component_count != 1:
        return {
            "donor": donor,
            "n_cells": n,
            "sample_n": sample_n,
            "k": k,
            "component_count": int(component_count),
            "fiedler_lambda2": float("nan"),
            "spectral_conductance": float("nan"),
            "crossing_edges": float("nan"),
            "split_fraction": float("nan"),
            "balanced_median_conductance": float("nan"),
        }

    normalized_laplacian = laplacian(adj, normed=True).tocsr()
    eigenvalues, eigenvectors = eigsh(
        normalized_laplacian, k=2, which="SM", tol=1e-6, maxiter=20000
    )
    order = np.argsort(eigenvectors[:, 1])
    rank = np.empty(n, dtype=np.int64)
    rank[order] = np.arange(n)

    lower_rank = np.minimum(rank[u], rank[v])
    upper_rank = np.maximum(rank[u], rank[v])
    edge_delta = np.zeros(n + 1, dtype=np.int64)
    np.add.at(edge_delta, lower_rank + 1, 1)
    np.add.at(edge_delta, upper_rank + 1, -1)
    crossing_edges = np.cumsum(edge_delta)[:n]

    degree = np.asarray(adj.sum(axis=1)).ravel()
    prefix_volume = np.cumsum(degree[order])
    total_volume = int(degree.sum())
    side_volume = np.minimum(prefix_volume, total_volume - prefix_volume)
    valid = np.arange(
        max(1, int(np.ceil(BALANCE[0] * n))),
        min(n, int(np.floor(BALANCE[1] * n)) + 1),
    )
    if not len(valid):
        raise ValueError(f"No sweep partition satisfies balance range {BALANCE}.")
    conductance = crossing_edges[valid] / side_volume[valid]
    best = int(valid[np.argmin(conductance)])

    median = n // 2
    return {
        "donor": donor,
        "n_cells": n,
        "sample_n": sample_n,
        "k": k,
        "component_count": int(component_count),
        "fiedler_lambda2": float(eigenvalues[1]),
        "spectral_conductance": float(crossing_edges[best] / side_volume[best]),
        "crossing_edges": int(crossing_edges[best]),
        "split_fraction": float(best / n),
        "balanced_median_conductance": float(
            crossing_edges[median] / side_volume[median]
        ),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True, help="SEA-AD cell-coordinate parquet")
    parser.add_argument("--output", required=True, help="Output CSV path")
    parser.add_argument("--sample-size", type=int, default=6000)
    parser.add_argument("--k", type=int, default=K)
    parser.add_argument("--full-resolution", action="store_true")
    parser.add_argument("--donors", nargs="*", default=None)
    args = parser.parse_args()

    cells = pd.read_parquet(args.data)
    if not {"donor", "x", "y"}.issubset(cells.columns):
        raise ValueError("The parquet file must contain donor, x, and y columns.")
    rng = np.random.default_rng(SEED)
    output = []

    for donor, donor_cells in cells.groupby("donor", observed=True):
        if args.donors and donor not in args.donors:
            continue
        xy = donor_cells[["x", "y"]].to_numpy(dtype=float)
        if not args.full_resolution:
            if len(xy) < args.sample_size:
                raise ValueError(
                    f"{donor} has {len(xy)} cells, fewer than "
                    f"sample size {args.sample_size}."
                )
            xy = xy[rng.choice(len(xy), args.sample_size, replace=False)]
        row = spectral_conductance(
            xy, donor, "full" if args.full_resolution else args.sample_size, args.k
        )
        output.append(row)
        if row["component_count"] != 1:
            message = (
                f"{donor}: {row['component_count']} components; "
                "spectral comparison omitted"
            )
        else:
            message = (
                f"{donor}: balanced spectral conductance="
                f"{row['spectral_conductance']:.6f}, "
                f"split={row['split_fraction']:.3f}, "
                f"lambda2={row['fiedler_lambda2']:.6g}"
            )
        print(message, flush=True)

    if not output:
        raise ValueError("No matching donors were analyzed.")
    output_path = os.path.abspath(args.output)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    pd.DataFrame(output).to_csv(output_path, index=False)
    print(f"Saved {len(output)} donor-level rows to {output_path}")


if __name__ == "__main__":
    main()
