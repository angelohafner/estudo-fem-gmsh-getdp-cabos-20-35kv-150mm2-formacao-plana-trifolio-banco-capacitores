import numpy as np
import pytest

from cable_fem.getdp_fields import summarize_phase_electric_field


def test_electric_field_summary_uses_area_weighted_complex_average() -> None:
    coordinates = np.asarray(
        [
            [[-0.041, 0.000], [-0.039, 0.000], [-0.040, 0.002]],
            [[-0.002, 0.000], [0.002, 0.000], [0.000, 0.002]],
            [[0.039, 0.000], [0.041, 0.000], [0.040, 0.002]],
        ],
        dtype=float,
    )
    values = np.zeros((3, 3, 3), dtype=complex)
    values[0, :, 2] = 1.0 + 2.0j
    values[1, :, 2] = 3.0 + 4.0j
    values[2, :, 2] = 5.0 + 6.0j
    centres = {
        "A": (-0.040, 0.0),
        "B": (0.0, 0.0),
        "C": (0.040, 0.0),
    }

    summaries = summarize_phase_electric_field(
        coordinates,
        values,
        centres,
        conductor_radius_m=0.007,
    )

    assert summaries["A"].average_ez_v_per_m == pytest.approx(1.0 + 2.0j)
    assert summaries["B"].average_ez_v_per_m == pytest.approx(3.0 + 4.0j)
    assert summaries["C"].average_ez_v_per_m == pytest.approx(5.0 + 6.0j)
    assert all(summary.element_count == 1 for summary in summaries.values())


def test_electric_field_summary_rejects_missing_phase_elements() -> None:
    coordinates = np.asarray(
        [[[-0.041, 0.000], [-0.039, 0.000], [-0.040, 0.002]]],
        dtype=float,
    )
    values = np.zeros((1, 3, 3), dtype=complex)
    centres = {
        "A": (-0.040, 0.0),
        "B": (0.0, 0.0),
        "C": (0.040, 0.0),
    }

    with pytest.raises(ValueError, match="phase B"):
        summarize_phase_electric_field(
            coordinates,
            values,
            centres,
            conductor_radius_m=0.007,
        )
