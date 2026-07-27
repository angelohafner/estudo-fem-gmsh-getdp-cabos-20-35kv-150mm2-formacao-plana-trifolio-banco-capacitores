import numpy as np
import pytest

from cable_fem.single_point_bonding import (
    calculate_screen_voltage_profile,
    screen_voltage_profile_rows,
)


def test_screen_voltage_profile_ramps_from_grounded_end() -> None:
    gradients = {
        "A": 0.1 + 0.2j,
        "B": -0.05 + 0.1j,
        "C": 0.02 - 0.03j,
    }

    profile = calculate_screen_voltage_profile(
        gradients,
        length_m=150.0,
        current_a=300.0,
        power_factor=0.0,
        power_factor_mode="leading",
        point_count=4,
    )

    assert profile.distances_m.tolist() == pytest.approx([0.0, 50.0, 100.0, 150.0])
    assert profile.voltages_v["A"][0] == pytest.approx(0.0j)
    assert profile.voltages_v["A"][-1] == pytest.approx(
        (0.1 + 0.2j) * 300.0j * 150.0
    )
    assert profile.open_end_magnitudes_v["A"] == pytest.approx(
        abs((0.1 + 0.2j) * 300.0j * 150.0)
    )


def test_screen_voltage_profile_rows_include_all_phases() -> None:
    profile = calculate_screen_voltage_profile(
        {"A": 1.0 + 0.0j, "B": 2.0 + 0.0j, "C": 3.0 + 0.0j},
        length_m=2.0,
        current_a=1.0,
        power_factor=1.0,
        point_count=3,
    )

    rows = screen_voltage_profile_rows(profile, formation="flat", source="FEM")

    assert len(rows) == 9
    assert rows[0]["formation"] == "flat"
    assert rows[0]["source"] == "FEM"
    assert rows[-1]["screen"] == "C"
    assert rows[-1]["distance_m"] == pytest.approx(2.0)
    assert rows[-1]["voltage_magnitude_v"] == pytest.approx(6.0)


def test_screen_voltage_profile_rejects_missing_phase() -> None:
    with pytest.raises(ValueError, match="A, B, and C"):
        calculate_screen_voltage_profile(
            {"A": 1.0 + 0.0j, "B": 1.0 + 0.0j},
            length_m=1.0,
            current_a=1.0,
            power_factor=1.0,
        )
