import numpy as np
import pytest

from cable_fem.formation_comparison import (
    calculate_formation_metrics,
    compare_formation_metrics,
    percent_difference,
)


def _diagonal_matrix(value: complex) -> np.ndarray:
    return np.diag([value, value, value]).astype(complex)


def test_formation_metrics_scale_matrix_and_balanced_losses() -> None:
    metrics = calculate_formation_metrics(
        _diagonal_matrix(complex(0.2, 0.1)),
        length_m=150.0,
        current_a=300.0,
        power_factor=0.9,
        nominal_line_voltage_v=35_000.0,
    )

    assert metrics.phase_matrix_ohm[0, 0] == pytest.approx(
        complex(0.03, 0.015)
    )
    assert metrics.positive_sequence_impedance_ohm_per_km == pytest.approx(
        complex(0.2, 0.1)
    )
    assert metrics.total_balanced_losses_w == pytest.approx(8_100.0)
    assert metrics.average_line_drop_v > 0.0


def test_percent_difference_uses_second_value_as_reference() -> None:
    assert percent_difference(10.0, 8.0) == pytest.approx(25.0)

    with pytest.raises(ValueError, match="reference"):
        percent_difference(1.0, 0.0)


def test_compare_formation_metrics_reports_practical_differences() -> None:
    flat = calculate_formation_metrics(
        _diagonal_matrix(complex(0.22, 0.12)),
        length_m=150.0,
        current_a=300.0,
        power_factor=0.9,
        nominal_line_voltage_v=35_000.0,
    )
    trefoil = calculate_formation_metrics(
        _diagonal_matrix(complex(0.2, 0.1)),
        length_m=150.0,
        current_a=300.0,
        power_factor=0.9,
        nominal_line_voltage_v=35_000.0,
    )

    comparison = compare_formation_metrics(flat, trefoil)

    assert comparison["r1_difference_percent"] == pytest.approx(10.0)
    assert comparison["x1_difference_percent"] == pytest.approx(20.0)
    assert comparison["loss_difference_w"] == pytest.approx(810.0)
    assert comparison["loss_difference_percent"] == pytest.approx(10.0)
    assert comparison["line_drop_difference_v"] > 0.0
    assert comparison["line_drop_vs_nominal_percent"] > 0.0


def test_formation_metrics_reject_non_positive_length() -> None:
    with pytest.raises(ValueError, match="length"):
        calculate_formation_metrics(
            _diagonal_matrix(complex(0.2, 0.1)),
            length_m=0.0,
            current_a=300.0,
            power_factor=0.9,
            nominal_line_voltage_v=35_000.0,
        )


def test_formation_metrics_support_pure_capacitive_operation() -> None:
    metrics = calculate_formation_metrics(
        _diagonal_matrix(complex(0.2, 0.1)),
        length_m=150.0,
        current_a=300.0,
        power_factor=0.0,
        power_factor_mode="leading",
        nominal_line_voltage_v=35_000.0,
    )

    assert metrics.power_factor == 0.0
    assert metrics.power_factor_mode == "leading"
    assert metrics.average_line_drop_v < 0.0
