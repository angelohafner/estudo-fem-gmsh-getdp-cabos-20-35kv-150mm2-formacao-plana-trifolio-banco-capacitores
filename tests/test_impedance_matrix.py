import numpy as np
import pytest

from cable_fem.impedance_matrix import (
    matrix_prediction_error_percent,
    symmetry_validation_rows,
)


def test_flat_symmetry_validation_accepts_mirrored_matrix() -> None:
    outer = complex(0.31, 0.42)
    middle = complex(0.35, 0.44)
    adjacent = complex(0.02, 0.11)
    distant = complex(0.01, 0.08)
    matrix = np.asarray(
        [
            [outer, adjacent, distant],
            [adjacent, middle, adjacent],
            [distant, adjacent, outer],
        ],
        dtype=complex,
    )

    rows = symmetry_validation_rows(
        matrix,
        formation="flat",
        tolerance_percent=0.1,
    )

    assert rows
    assert all(row["passed"] for row in rows)
    assert {row["metric"] for row in rows} >= {
        "ZAA_vs_ZCC",
        "ZAB_vs_ZBC",
        "matrix_reciprocity",
    }


def test_trefoil_symmetry_validation_detects_unequal_diagonal() -> None:
    matrix = np.asarray(
        [
            [0.31 + 0.42j, 0.02 + 0.11j, 0.02 + 0.11j],
            [0.02 + 0.11j, 0.35 + 0.42j, 0.02 + 0.11j],
            [0.02 + 0.11j, 0.02 + 0.11j, 0.31 + 0.42j],
        ],
        dtype=complex,
    )

    rows = symmetry_validation_rows(
        matrix,
        formation="trefoil",
        tolerance_percent=0.1,
    )

    diagonal_row = next(
        row for row in rows if row["metric"] == "ZAA_vs_ZBB"
    )
    assert not diagonal_row["passed"]
    assert diagonal_row["error_percent"] > 0.1


def test_matrix_prediction_error_is_zero_for_equal_vectors() -> None:
    expected = {
        "A": complex(0.2, 0.1),
        "B": complex(-0.1, -0.2),
        "C": complex(-0.1, 0.1),
    }

    assert matrix_prediction_error_percent(expected, expected) == pytest.approx(
        0.0
    )
