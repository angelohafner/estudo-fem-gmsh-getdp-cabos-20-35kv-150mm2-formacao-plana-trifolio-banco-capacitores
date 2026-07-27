from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Mapping

import gmsh
import numpy as np

from cable_fem.getdp_study import PHASES


@dataclass(frozen=True)
class ElectricFieldSummary:
    average_ez_v_per_m: complex
    area_weighted_magnitude_v_per_m: float
    minimum_magnitude_v_per_m: float
    maximum_magnitude_v_per_m: float
    conductor_area_m2: float
    element_count: int


def load_getdp_vector_view_complex(
    path: Path,
) -> tuple[np.ndarray, np.ndarray]:
    path = Path(path)
    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.merge(str(path))
        tags = gmsh.view.getTags()
        if len(tags) != 1:
            raise ValueError(f"expected one view in {path}")
        data_types, element_counts, blocks = gmsh.view.getListData(tags[0])
        if data_types != ["VT"] or len(blocks) != 1:
            raise ValueError(f"unsupported GetDP view layout in {path}")
        element_count = int(element_counts[0])
        raw = np.asarray(blocks[0], dtype=np.float64).reshape(
            element_count,
            27,
        )
        coordinates = np.stack(
            [raw[:, 0:3], raw[:, 3:6]],
            axis=2,
        )
        real_values = raw[:, 9:18].reshape(element_count, 3, 3)
        imaginary_values = raw[:, 18:27].reshape(element_count, 3, 3)
        return coordinates, real_values + 1j * imaginary_values
    finally:
        gmsh.finalize()


def phase_element_masks(
    coordinates_m: np.ndarray,
    phase_centres_m: Mapping[str, tuple[float, float]],
    *,
    conductor_radius_m: float,
) -> dict[str, np.ndarray]:
    coordinates = np.asarray(coordinates_m, dtype=float)
    if coordinates.ndim != 3 or coordinates.shape[1:] != (3, 2):
        raise ValueError("coordinates must have shape (elements, 3, 2)")
    if set(phase_centres_m) != set(PHASES):
        raise ValueError("phase centres must contain exactly A, B, and C")
    if conductor_radius_m <= 0.0:
        raise ValueError("conductor radius must be positive")

    centroids = np.mean(coordinates, axis=1)
    masks = {}
    for phase in PHASES:
        centre = np.asarray(phase_centres_m[phase], dtype=float)
        distances = np.linalg.norm(centroids - centre, axis=1)
        masks[phase] = distances <= conductor_radius_m
    return masks


def summarize_phase_electric_field(
    coordinates_m: np.ndarray,
    vector_values: np.ndarray,
    phase_centres_m: Mapping[str, tuple[float, float]],
    *,
    conductor_radius_m: float,
) -> dict[str, ElectricFieldSummary]:
    coordinates = np.asarray(coordinates_m, dtype=float)
    values = np.asarray(vector_values, dtype=complex)
    if values.shape != (coordinates.shape[0], 3, 3):
        raise ValueError(
            "vector values must have shape (elements, 3, 3)"
        )

    masks = phase_element_masks(
        coordinates,
        phase_centres_m,
        conductor_radius_m=conductor_radius_m,
    )
    edge_1 = coordinates[:, 1] - coordinates[:, 0]
    edge_2 = coordinates[:, 2] - coordinates[:, 0]
    areas = 0.5 * np.abs(
        edge_1[:, 0] * edge_2[:, 1]
        - edge_1[:, 1] * edge_2[:, 0]
    )
    triangle_ez = np.mean(values[:, :, 2], axis=1)

    summaries = {}
    for phase in PHASES:
        mask = masks[phase]
        if not np.any(mask):
            raise ValueError(f"no electric-field elements found for phase {phase}")
        selected_areas = areas[mask]
        selected_ez = triangle_ez[mask]
        total_area = float(np.sum(selected_areas))
        average = complex(
            np.sum(selected_ez * selected_areas) / total_area
        )
        magnitudes = np.abs(selected_ez)
        summaries[phase] = ElectricFieldSummary(
            average_ez_v_per_m=average,
            area_weighted_magnitude_v_per_m=float(
                np.sum(magnitudes * selected_areas) / total_area
            ),
            minimum_magnitude_v_per_m=float(np.min(magnitudes)),
            maximum_magnitude_v_per_m=float(np.max(magnitudes)),
            conductor_area_m2=total_area,
            element_count=int(np.count_nonzero(mask)),
        )
    return summaries
