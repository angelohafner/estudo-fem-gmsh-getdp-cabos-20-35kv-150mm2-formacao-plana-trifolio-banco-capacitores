from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from cable_fem.mesh import MeshData
from cable_fem.models import SystemSpec


ALUMINIUM_TEMPERATURE_COEFFICIENT_PER_DEG_C = 0.00403
PHASES = ("A", "B", "C")


@dataclass(frozen=True)
class HarmonicSolution:
    frequency_hz: float
    temperature_deg_c: float
    vector_potential_wb_per_m: NDArray[np.complex128]
    phase_voltage_gradients_v_per_m: dict[str, complex]
    phase_currents_a: dict[str, complex]
    conductor_currents_a: dict[str, complex]
    screen_currents_a: dict[str, complex]
    conductor_losses_w_per_m: dict[str, float]
    screen_losses_w_per_m: dict[str, float]
    element_current_density_a_per_m2: NDArray[np.complex128]
    element_magnetic_flux_density_t: NDArray[np.complex128]
    element_areas_m2: NDArray[np.float64]
    relative_residual: float


def balanced_phase_currents(magnitude_a: float) -> dict[str, complex]:
    angle = 2.0 * math.pi / 3.0
    positive_operator = complex(math.cos(angle), math.sin(angle))
    return {
        "A": complex(magnitude_a, 0.0),
        "B": magnitude_a * positive_operator * positive_operator,
        "C": magnitude_a * positive_operator,
    }


def _temperature_corrected_resistance(
    system: SystemSpec,
    temperature_deg_c: float,
) -> float:
    delta_temperature = temperature_deg_c - 20.0
    multiplier = 1.0 + ALUMINIUM_TEMPERATURE_COEFFICIENT_PER_DEG_C * delta_temperature
    return system.cable.dc_resistance_20_ohm_per_m * multiplier


def solve_harmonic_case(
    mesh: MeshData,
    system: SystemSpec,
    *,
    frequency_hz: float,
    temperature_deg_c: float,
    phase_currents_a: dict[str, complex],
) -> HarmonicSolution:
    from cable_fem.magnetodynamic import solve_magnetodynamic_case

    return solve_magnetodynamic_case(
        mesh,
        system,
        frequency_hz=frequency_hz,
        temperature_deg_c=temperature_deg_c,
        phase_currents_a=phase_currents_a,
    )
