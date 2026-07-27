from math import sqrt

import pytest

from cable_fem.analytical_validation import (
    balanced_external_field_t,
    balanced_phase_currents,
    formation_positions_m,
    geometric_mean_distance_mm,
    nexans_inductance_mh_per_km,
    reactance_ohm_per_km,
)


def test_geometric_mean_distance_matches_cable_formations() -> None:
    assert geometric_mean_distance_mm("trefoil", 40.0) == pytest.approx(
        40.0
    )
    assert geometric_mean_distance_mm("flat", 40.0) == pytest.approx(
        40.0 * 2.0 ** (1.0 / 3.0)
    )


def test_nexans_formula_reproduces_expected_60_hz_reactances() -> None:
    flat_inductance = nexans_inductance_mh_per_km(
        conductor_radius_mm=7.0,
        geometric_mean_distance_mm=geometric_mean_distance_mm(
            "flat",
            40.0,
        ),
    )
    trefoil_inductance = nexans_inductance_mh_per_km(
        conductor_radius_mm=7.0,
        geometric_mean_distance_mm=geometric_mean_distance_mm(
            "trefoil",
            40.0,
        ),
    )

    assert reactance_ohm_per_km(flat_inductance, 60.0) == pytest.approx(
        0.1675,
        rel=0.002,
    )
    assert reactance_ohm_per_km(trefoil_inductance, 60.0) == pytest.approx(
        0.1501,
        rel=0.002,
    )


def test_balanced_triplet_field_decays_faster_than_single_conductor() -> None:
    currents = balanced_phase_currents(300.0)
    positions = formation_positions_m("flat", 0.04)
    near_field = balanced_external_field_t(
        positions,
        currents,
        point_m=(0.5, 0.0),
    )
    far_field = balanced_external_field_t(
        positions,
        currents,
        point_m=(1.0, 0.0),
    )

    assert sum(currents) == pytest.approx(0.0j, abs=1.0e-12)
    assert far_field < near_field / sqrt(2.0)


def test_analytical_validation_rejects_invalid_inputs() -> None:
    with pytest.raises(ValueError, match="formation"):
        geometric_mean_distance_mm("vertical", 40.0)
    with pytest.raises(ValueError, match="radius"):
        nexans_inductance_mh_per_km(
            conductor_radius_mm=0.0,
            geometric_mean_distance_mm=40.0,
        )
