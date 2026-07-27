from __future__ import annotations

from typing import Mapping, Sequence

import numpy as np

from cable_fem.getdp_study import PHASES


def _as_matrix(
    values: Sequence[Sequence[complex]] | np.ndarray,
) -> np.ndarray:
    matrix = np.asarray(values, dtype=complex)
    if matrix.shape != (3, 3):
        raise ValueError("impedance matrix must have shape (3, 3)")
    return matrix


def complex_relative_error_percent(
    left: complex,
    right: complex,
) -> float:
    denominator = max(abs(left), abs(right), 1.0e-15)
    return float(abs(left - right) / denominator * 100.0)


def matrix_reciprocity_error_percent(
    impedance_matrix: Sequence[Sequence[complex]] | np.ndarray,
) -> float:
    matrix = _as_matrix(impedance_matrix)
    denominator = max(float(np.linalg.norm(matrix)), 1.0e-15)
    return float(
        np.linalg.norm(matrix - matrix.T) / denominator * 100.0
    )


def symmetry_validation_rows(
    impedance_matrix: Sequence[Sequence[complex]] | np.ndarray,
    *,
    formation: str,
    tolerance_percent: float,
) -> list[dict[str, object]]:
    matrix = _as_matrix(impedance_matrix)
    if tolerance_percent <= 0.0:
        raise ValueError("tolerance must be positive")
    if formation not in {"flat", "trefoil"}:
        raise ValueError(f"unsupported formation: {formation}")

    comparisons: list[tuple[str, complex, complex]]
    if formation == "flat":
        comparisons = [
            ("ZAA_vs_ZCC", matrix[0, 0], matrix[2, 2]),
            ("ZAB_vs_ZBC", matrix[0, 1], matrix[1, 2]),
            ("ZAC_vs_ZCA", matrix[0, 2], matrix[2, 0]),
            ("ZAB_vs_ZBA", matrix[0, 1], matrix[1, 0]),
            ("ZBC_vs_ZCB", matrix[1, 2], matrix[2, 1]),
        ]
    else:
        comparisons = [
            ("ZAA_vs_ZBB", matrix[0, 0], matrix[1, 1]),
            ("ZBB_vs_ZCC", matrix[1, 1], matrix[2, 2]),
            ("ZAB_vs_ZBC", matrix[0, 1], matrix[1, 2]),
            ("ZBC_vs_ZCA", matrix[1, 2], matrix[2, 0]),
        ]

    rows = []
    for metric, left, right in comparisons:
        error = complex_relative_error_percent(left, right)
        rows.append(
            {
                "formation": formation,
                "metric": metric,
                "error_percent": error,
                "tolerance_percent": tolerance_percent,
                "passed": error <= tolerance_percent,
            }
        )

    reciprocity_error = matrix_reciprocity_error_percent(matrix)
    rows.append(
        {
            "formation": formation,
            "metric": "matrix_reciprocity",
            "error_percent": reciprocity_error,
            "tolerance_percent": tolerance_percent,
            "passed": reciprocity_error <= tolerance_percent,
        }
    )
    return rows


def matrix_prediction_error_percent(
    predicted: Mapping[str, complex],
    reference: Mapping[str, complex],
) -> float:
    if set(predicted) != set(PHASES) or set(reference) != set(PHASES):
        raise ValueError("voltage vectors must contain exactly A, B, and C")
    predicted_vector = np.asarray(
        [complex(predicted[phase]) for phase in PHASES],
        dtype=complex,
    )
    reference_vector = np.asarray(
        [complex(reference[phase]) for phase in PHASES],
        dtype=complex,
    )
    denominator = max(float(np.linalg.norm(reference_vector)), 1.0e-15)
    return float(
        np.linalg.norm(predicted_vector - reference_vector)
        / denominator
        * 100.0
    )
