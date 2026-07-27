from __future__ import annotations

from dataclasses import dataclass
from math import pi
from typing import Mapping

import numpy as np

from cable_fem.fem import HarmonicSolution, PHASES


@dataclass(frozen=True)
class CaseResults:
    frequency_hz: float
    temperature_deg_c: float
    positive_sequence_voltage_gradient_v_per_m: complex
    positive_sequence_current_a: complex
    positive_sequence_impedance_ohm_per_m: complex
    phase_impedances_ohm_per_m: dict[str, complex]
    conductor_losses_w_per_m: float
    screen_losses_w_per_m: float
    maximum_screen_current_ratio: float
    maximum_current_density_a_per_m2: float
    maximum_magnetic_flux_density_t: float
    current_balance_error_a: float
    relative_residual: float

    @property
    def resistance_ohm_per_km(self) -> float:
        return self.positive_sequence_impedance_ohm_per_m.real * 1000.0

    @property
    def reactance_ohm_per_km(self) -> float:
        return self.positive_sequence_impedance_ohm_per_m.imag * 1000.0

    @property
    def impedance_magnitude_ohm_per_km(self) -> float:
        return abs(self.positive_sequence_impedance_ohm_per_m) * 1000.0

    @property
    def impedance_angle_deg(self) -> float:
        return float(
            np.angle(self.positive_sequence_impedance_ohm_per_m) * 180.0 / pi
        )


def _ordered_phasors(
    values: Mapping[str, complex],
) -> tuple[complex, complex, complex]:
    if set(values) != set(PHASES):
        raise ValueError("phasors must contain exactly A, B, and C")
    return tuple(complex(values[phase]) for phase in PHASES)


def positive_sequence(values: Mapping[str, complex]) -> complex:
    phase_a, phase_b, phase_c = _ordered_phasors(values)
    operator = np.exp(1j * 2.0 * pi / 3.0)
    return complex(
        (phase_a + operator * phase_b + operator**2 * phase_c) / 3.0
    )


def extract_case_results(solution: HarmonicSolution) -> CaseResults:
    sequence_voltage = positive_sequence(
        solution.phase_voltage_gradients_v_per_m
    )
    sequence_current = positive_sequence(solution.phase_currents_a)
    if abs(sequence_current) <= 1.0e-15:
        raise ValueError("positive-sequence current is zero")

    phase_impedances: dict[str, complex] = {}
    for phase in PHASES:
        current = solution.phase_currents_a[phase]
        if abs(current) <= 1.0e-15:
            raise ValueError(f"phase {phase} current is zero")
        phase_impedances[phase] = (
            solution.phase_voltage_gradients_v_per_m[phase] / current
        )

    screen_ratios: list[float] = []
    for region_name, screen_current in solution.screen_currents_a.items():
        phase = region_name.rsplit("_", maxsplit=1)[-1]
        if phase not in PHASES:
            raise ValueError(f"cannot identify phase from region {region_name}")
        screen_ratios.append(
            abs(screen_current) / abs(solution.phase_currents_a[phase])
        )

    magnetic_flux_density = solution.element_magnetic_flux_density_t
    magnetic_flux_magnitude = np.sqrt(
        np.abs(magnetic_flux_density[:, 0]) ** 2
        + np.abs(magnetic_flux_density[:, 1]) ** 2
    )

    return CaseResults(
        frequency_hz=solution.frequency_hz,
        temperature_deg_c=solution.temperature_deg_c,
        positive_sequence_voltage_gradient_v_per_m=sequence_voltage,
        positive_sequence_current_a=sequence_current,
        positive_sequence_impedance_ohm_per_m=(
            sequence_voltage / sequence_current
        ),
        phase_impedances_ohm_per_m=phase_impedances,
        conductor_losses_w_per_m=float(
            sum(solution.conductor_losses_w_per_m.values())
        ),
        screen_losses_w_per_m=float(
            sum(solution.screen_losses_w_per_m.values())
        ),
        maximum_screen_current_ratio=max(screen_ratios, default=0.0),
        maximum_current_density_a_per_m2=float(
            np.max(np.abs(solution.element_current_density_a_per_m2))
        ),
        maximum_magnetic_flux_density_t=float(
            np.max(magnetic_flux_magnitude)
        ),
        current_balance_error_a=float(
            abs(sum(solution.phase_currents_a.values()))
        ),
        relative_residual=solution.relative_residual,
    )
