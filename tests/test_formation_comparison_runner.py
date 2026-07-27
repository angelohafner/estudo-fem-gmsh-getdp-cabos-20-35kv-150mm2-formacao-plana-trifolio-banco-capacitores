from __future__ import annotations

import numpy as np
import pytest

from cable_fem.formation_comparison import calculate_formation_metrics
from scripts.run_getdp_formation_comparison import (
    matrix_comparison_rows,
    practical_comparison_rows,
)


def test_matrix_comparison_rows_include_all_elements_and_section_scaling() -> None:
    flat = np.eye(3, dtype=complex) * complex(0.22, 0.12)
    trefoil = np.eye(3, dtype=complex) * complex(0.20, 0.10)

    rows = matrix_comparison_rows(flat, trefoil, length_m=150.0)

    assert len(rows) == 9
    zaa = next(row for row in rows if row["element"] == "ZAA")
    assert zaa["flat_resistance_ohm_per_km"] == 0.22
    assert zaa["flat_resistance_ohm_150m"] == 0.033
    assert zaa["trefoil_reactance_ohm_150m"] == 0.015
    assert zaa[
        "resistance_difference_percent_vs_trefoil"
    ] == pytest.approx(10.0)
    assert zaa[
        "reactance_difference_percent_vs_trefoil"
    ] == pytest.approx(20.0)


def test_practical_rows_use_trefoil_as_percentage_reference() -> None:
    flat = calculate_formation_metrics(
        np.eye(3, dtype=complex) * complex(0.22, 0.12),
        length_m=150.0,
        current_a=300.0,
        power_factor=0.9,
        nominal_line_voltage_v=35_000.0,
    )
    trefoil = calculate_formation_metrics(
        np.eye(3, dtype=complex) * complex(0.20, 0.10),
        length_m=150.0,
        current_a=300.0,
        power_factor=0.9,
        nominal_line_voltage_v=35_000.0,
    )

    rows = practical_comparison_rows(
        flat,
        trefoil,
        flat_screen_current_ratio=0.04,
        trefoil_screen_current_ratio=0.02,
    )

    by_metric = {row["metric"]: row for row in rows}
    assert by_metric["R1"][
        "difference_percent_vs_trefoil"
    ] == pytest.approx(10.0)
    assert (
        by_metric["maximum_screen_current_ratio"][
            "difference_percent_vs_trefoil"
        ]
        == pytest.approx(100.0)
    )
    assert by_metric["total_joule_losses"][
        "difference_value"
    ] == pytest.approx(810.0)
