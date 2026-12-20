"""Recompute the cortical separator as an exact minimum vertex cut."""

import argparse
import os

import numpy as np
import pandas as pd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import breadth_first_order, connected_components, maximum_flow
from scipy.spatial import cKDTree


K = 6
QUANTILES = (0.20, 0.35, 0.50, 0.65, 0.80)
SEED = 21


def knn_graph(xy, k=K):
    n = len(xy)
    _, neighbors = cKDTree(xy).query(xy, k=k + 1)
    self_index = np.broadcast_to(np.arange(n)[:, None], neighbors.shape)
    order = np.argsort(neighbors == self_index, axis=1, kind="stable")
    neighbors = np.take_along_axis(neighbors, order[:, :k], axis=1)
    src = np.repeat(np.arange(n), k)
    dst = neighbors.ravel()
    edges = np.unique(np.sort(np.column_stack((src, dst)), axis=1), axis=0)
    u, v = edges[:, 0], edges[:, 1]
    rows = np.concatenate((u, v))
    cols = np.concatenate((v, u))
    adj = coo_matrix((np.ones(len(rows), dtype=np.int32), (rows, cols)),
                     shape=(n, n)).tocsr()
    return u, v, adj


def minimum_vertex_cut(u, v, n, source_cells, sink_cells):
    """Return a minimum set of cell vertices separating the two terminal groups."""
    source = 2 * n
    sink = source + 1
    big = n + 1
    node_in = 2 * np.arange(n)
    node_out = node_in + 1

    rows = np.concatenate((
        node_in,
        node_out[u],
        node_out[v],
        np.full(len(source_cells), source),
        node_out[sink_cells],
    ))
    cols = np.concatenate((
        node_out,
        node_in[v],
        node_in[u],
        node_in[source_cells],
        np.full(len(sink_cells), sink),
    ))
    capacities = np.concatenate((
        np.ones(n, dtype=np.int32),
        np.full(2 * len(u) + len(source_cells) + len(sink_cells),
                big, dtype=np.int32),
    ))
    graph = coo_matrix((capacities, (rows, cols)),
                       shape=(2 * n + 2, 2 * n + 2)).tocsr()
    flow = maximum_flow(graph, source, sink, method="dinic")

    residual = (graph - flow.flow).tocsr()
    residual.data = np.maximum(residual.data, 0)
    residual.eliminate_zeros()
    reachable_nodes = breadth_first_order(
        residual, source, directed=True, return_predecessors=False
    )
    reachable = np.zeros(2 * n + 2, dtype=bool)
    reachable[reachable_nodes] = True
    cut = np.flatnonzero(reachable[node_in] & ~reachable[node_out])

    if len(cut) != int(flow.flow_value):
        raise RuntimeError(
            "The cut crossed a non-cell arc or the vertex-cut reconstruction failed."
        )
    return cut, int(flow.flow_value)


def component_summary(adj, keep, source_cells, sink_cells):
    survivor_ids = np.flatnonzero(keep)
    if not len(survivor_ids):
        raise RuntimeError("The vertex cut removed every cell.")
    source_cells = source_cells[keep[source_cells]]
    sink_cells = sink_cells[keep[sink_cells]]
    if not len(source_cells) or not len(sink_cells):
        raise RuntimeError("The vertex cut removed an entire terminal group.")
    reduced = adj[keep][:, keep]
    count, labels = connected_components(reduced, directed=False)
    sizes = np.bincount(labels, minlength=count)
    original_to_reduced = np.full(len(keep), -1, dtype=np.int64)
    original_to_reduced[survivor_ids] = np.arange(len(survivor_ids))
    source_labels = np.unique(labels[original_to_reduced[source_cells]])
    sink_labels = np.unique(labels[original_to_reduced[sink_cells]])
    if np.intersect1d(source_labels, sink_labels).size:
        raise RuntimeError("The reported vertex cut did not separate the terminals.")
    return {
        "largest_component_fraction": float(sizes.max() / len(survivor_ids)),
        "second_component_fraction": float(
            np.sort(sizes)[-2] / len(survivor_ids)
        ) if count > 1 else 0.0,
        "source_component_fraction": float(sizes[source_labels].max() / len(survivor_ids)),
        "sink_component_fraction": float(sizes[sink_labels].max() / len(survivor_ids)),
        "component_count": int(count),
    }


def analyze_graph(xy, donor, sample_n, k=K):
    n = len(xy)
    u, v, adj = knn_graph(xy, k)
    centered = xy - xy.mean(axis=0)
    _, vectors = np.linalg.eigh(np.cov(centered.T))
    projection = centered @ vectors[:, -1]
    rows = []

    for q in QUANTILES:
        threshold = np.quantile(projection, q)
        source_cells = np.flatnonzero(projection <= threshold)
        sink_cells = np.flatnonzero(projection > threshold)
        cut, flow_value = minimum_vertex_cut(
            u, v, n, source_cells, sink_cells
        )
        centered_cut = xy[cut] - xy[cut].mean(axis=0)
        if len(cut) > 2:
            eigenvalues = np.sort(np.linalg.eigvalsh(np.cov(centered_cut.T)))[::-1]
            elongation = float(np.sqrt(eigenvalues[0] / max(eigenvalues[1], 1e-9)))
            thickness = float(2 * np.sqrt(eigenvalues[1]))
        else:
            elongation = float("nan")
            thickness = float("nan")
        unique_xy = np.unique(xy, axis=0)
        cut_xy = np.unique(xy[cut], axis=0)
        spacing = cKDTree(unique_xy).query(unique_xy, k=2)[0][:, 1]
        cut_spacing = cKDTree(unique_xy).query(cut_xy, k=2)[0][:, 1]
        incident_edges = np.isin(u, cut) | np.isin(v, cut)
        keep = np.ones(n, dtype=bool)
        keep[cut] = False
        summary = component_summary(adj, keep, source_cells, sink_cells)
        rows.append({
            "donor": donor,
            "n_cells": n,
            "sample_n": sample_n,
            "k": k,
            "quantile": q,
            "cut_cells": int(len(cut)),
            "cut_fraction": float(len(cut) / n),
            "flow_value": flow_value,
            "cut_incident_edges": int(incident_edges.sum()),
            "elongation": elongation,
            "thickness_um": thickness,
            "spacing_ratio": float(np.median(cut_spacing) / np.median(spacing)),
            "duplicate_coordinate_fraction": float(1 - len(unique_xy) / n),
            "source_terminal_cells": int(len(source_cells)),
            "sink_terminal_cells": int(len(sink_cells)),
            **summary,
        })

    best_idx = min(range(len(rows)), key=lambda i: rows[i]["cut_cells"])
    for i, row in enumerate(rows):
        row["is_lowest_of_tested_positions"] = (i == best_idx)
    return rows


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
        donor_rows = analyze_graph(
            xy, donor, "full" if args.full_resolution else args.sample_size,
            args.k
        )
        output.extend(donor_rows)
        best = next(row for row in donor_rows
                    if row["is_lowest_of_tested_positions"])
        print(
            f"{donor}: n={len(xy)}, node cut={best['cut_cells']} "
            f"({100 * best['cut_fraction']:.3f}%), "
            f"q={best['quantile']}, "
            f"largest={best['largest_component_fraction']:.3f}",
            flush=True,
        )

    if not output:
        raise ValueError("No matching donors were analyzed.")
    output_path = os.path.abspath(args.output)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    pd.DataFrame(output).to_csv(output_path, index=False)
    print(f"Saved {len(output)} position-level rows to {output_path}")


if __name__ == "__main__":
    main()
