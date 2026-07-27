from pathlib import Path

import numpy as np
import pytest

from cable_fem.fem import balanced_phase_currents, solve_harmonic_case
from cable_fem.geometry import build_geometry
from cable_fem.mesh import load_mesh
from cable_fem.models import load_system_spec


CONFIG_PATH = Path("config/cable_system.yaml")


@pytest.fixture(scope="module")
def meshed_system(tmp_path_factory: pytest.TempPathFactory):
    system = load_system_spec(CONFIG_PATH)
    mesh_path = tmp_path_factory.mktemp("fem_mesh") / "flat_cables.msh"
    build_geometry(system, mesh_path, mesh_scale=1.8)
    return system, load_mesh(mesh_path)


def test_dc_phase_resistance_matches_three_catalogued_cables(
    meshed_system,
) -> None:
    system, mesh = meshed_system
    currents = balanced_phase_currents(1.0)

    solution = solve_harmonic_case(
        mesh,
        system,
        frequency_hz=0.0,
        temperature_deg_c=20.0,
        phase_currents_a=currents,
    )

    expected_ohm_per_m = system.cable.dc_resistance_20_ohm_per_m
    for phase in ("A", "B", "C"):
        impedance = solution.phase_voltage_gradients_v_per_m[phase] / currents[phase]
        assert impedance.real == pytest.approx(expected_ohm_per_m, rel=2.0e-3)
        assert impedance.imag == pytest.approx(0.0, abs=1.0e-10)


def test_harmonic_solution_conserves_balanced_phase_currents(
    meshed_system,
) -> None:
    system, mesh = meshed_system
    imposed = balanced_phase_currents(1.0)

    solution = solve_harmonic_case(
        mesh,
        system,
        frequency_hz=60.0,
        temperature_deg_c=20.0,
        phase_currents_a=imposed,
    )

    for phase in ("A", "B", "C"):
        assert solution.phase_currents_a[phase] == pytest.approx(
            imposed[phase],
            rel=1.0e-7,
            abs=1.0e-9,
        )
    assert sum(solution.phase_currents_a.values()) == pytest.approx(
        0.0j,
        abs=1.0e-8,
    )
    assert np.isfinite(solution.vector_potential_wb_per_m.real).all()
    assert np.isfinite(solution.vector_potential_wb_per_m.imag).all()
    assert solution.relative_residual < 1.0e-8
    assert len(solution.conductor_currents_a) == 3
    assert len(solution.screen_currents_a) == 3
