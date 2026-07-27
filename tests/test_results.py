import numpy as np
import pytest

from cable_fem.fem import HarmonicSolution, balanced_phase_currents
from cable_fem.results import extract_case_results, positive_sequence


def test_positive_sequence_recovers_balanced_phasor() -> None:
    phase_currents = balanced_phase_currents(1.0)
    impedance = complex(0.00025, 0.00012)
    phase_voltages = {
        phase: impedance * current
        for phase, current in phase_currents.items()
    }

    assert positive_sequence(phase_currents) == pytest.approx(1.0 + 0.0j)
    assert positive_sequence(phase_voltages) == pytest.approx(impedance)


def test_extract_case_results_reports_engineering_units() -> None:
    phase_currents = balanced_phase_currents(1.0)
    impedance = complex(0.00025, 0.00012)
    phase_voltages = {
        phase: impedance * current
        for phase, current in phase_currents.items()
    }
    solution = HarmonicSolution(
        frequency_hz=60.0,
        temperature_deg_c=20.0,
        vector_potential_wb_per_m=np.zeros(3, dtype=np.complex128),
        phase_voltage_gradients_v_per_m=phase_voltages,
        phase_currents_a=phase_currents,
        conductor_currents_a={
            f"conductor_{index}_{phase}": phase_currents[phase]
            for index, phase in enumerate(("A", "B", "C"))
        },
        screen_currents_a={
            "screen_0_A": 0.1j,
            "screen_1_B": 0.2j,
            "screen_2_C": 0.3j,
        },
        conductor_losses_w_per_m={
            "conductor_0_A": 0.25,
            "conductor_1_B": 0.25,
            "conductor_2_C": 0.25,
        },
        screen_losses_w_per_m={
            "screen_0_A": 0.01,
            "screen_1_B": 0.02,
            "screen_2_C": 0.03,
        },
        element_current_density_a_per_m2=np.zeros(1, dtype=np.complex128),
        element_magnetic_flux_density_t=np.zeros(
            (1, 2),
            dtype=np.complex128,
        ),
        element_areas_m2=np.ones(1, dtype=np.float64),
        relative_residual=1.0e-12,
    )

    results = extract_case_results(solution)

    assert results.positive_sequence_impedance_ohm_per_m == pytest.approx(
        impedance
    )
    assert results.resistance_ohm_per_km == pytest.approx(0.25)
    assert results.reactance_ohm_per_km == pytest.approx(0.12)
    assert results.conductor_losses_w_per_m == pytest.approx(0.75)
    assert results.screen_losses_w_per_m == pytest.approx(0.06)
    assert results.maximum_screen_current_ratio == pytest.approx(0.3)
