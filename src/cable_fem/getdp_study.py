from __future__ import annotations

from dataclasses import dataclass
from math import acos, pi, sqrt
from pathlib import Path
from typing import Mapping, Sequence

import numpy as np


PHASES = ("A", "B", "C")


@dataclass(frozen=True)
class VoltageDropResult:
    average_line_drop_v: float
    maximum_line_drop_v: float
    minimum_line_drop_v: float
    approximate_line_drop_v: float
    line_drops_v: dict[str, float]
    phase_series_drop_magnitudes_v: dict[str, float]


@dataclass(frozen=True)
class GetdpCasePhasors:
    phase_voltage_gradients_v_per_m: dict[str, complex]
    screen_voltage_gradients_v_per_m: dict[str, complex]
    phase_currents_a: dict[str, complex]
    screen_currents_a: dict[str, complex]
    conductor_losses_w_per_m: float
    screen_losses_w_per_m: float

    @property
    def positive_sequence_impedance_ohm_per_m(self) -> complex:
        current = positive_sequence(self.phase_currents_a)
        if abs(current) <= 1.0e-15:
            raise ValueError("positive-sequence current is zero")
        return positive_sequence(
            self.phase_voltage_gradients_v_per_m
        ) / current

    @property
    def phase_operational_impedances_ohm_per_m(
        self,
    ) -> dict[str, complex]:
        values: dict[str, complex] = {}
        for phase in PHASES:
            current = self.phase_currents_a[phase]
            if abs(current) <= 1.0e-15:
                raise ValueError(f"phase {phase} current is zero")
            values[phase] = (
                self.phase_voltage_gradients_v_per_m[phase] / current
            )
        return values


@dataclass(frozen=True)
class VoltageDrivenStarResult:
    phase_currents_a: dict[str, complex]
    receiver_star_voltage_v: complex
    cable_voltage_drops_v: dict[str, complex]


def balanced_phase_currents(
    magnitude_a: float = 1.0,
) -> dict[str, complex]:
    if magnitude_a <= 0.0:
        raise ValueError("current magnitude must be positive")
    operator = np.exp(1j * 2.0 * pi / 3.0)
    return {
        "A": complex(magnitude_a, 0.0),
        "B": magnitude_a * operator**2,
        "C": magnitude_a * operator,
    }


def balanced_phase_voltages(
    magnitude_v: float = 1.0,
) -> dict[str, complex]:
    if magnitude_v <= 0.0:
        raise ValueError("voltage magnitude must be positive")
    operator = np.exp(1j * 2.0 * pi / 3.0)
    return {
        "A": complex(magnitude_v, 0.0),
        "B": magnitude_v * operator**2,
        "C": magnitude_v * operator,
    }


def _ordered(values: Mapping[str, complex]) -> tuple[complex, ...]:
    if set(values) != set(PHASES):
        raise ValueError("phasors must contain exactly A, B, and C")
    return tuple(complex(values[phase]) for phase in PHASES)


def positive_sequence(values: Mapping[str, complex]) -> complex:
    phase_a, phase_b, phase_c = _ordered(values)
    operator = np.exp(1j * 2.0 * pi / 3.0)
    return complex(
        (phase_a + operator * phase_b + operator**2 * phase_c) / 3.0
    )


def floating_star_expected_current(
    current_a: complex,
    current_b: complex,
) -> complex:
    return complex(-(complex(current_a) + complex(current_b)))


def sequence_components(
    phase_values: Mapping[str, complex],
) -> dict[str, complex]:
    phase_vector = np.asarray(_ordered(phase_values), dtype=complex)
    sequence_vector = (
        np.linalg.inv(symmetrical_component_transform()) @ phase_vector
    )
    return {
        str(index): complex(sequence_vector[index])
        for index in range(3)
    }


def operational_impedances(
    voltage_gradients_v_per_m: Mapping[str, complex],
    phase_currents_a: Mapping[str, complex],
) -> dict[str, complex]:
    gradients = _ordered(voltage_gradients_v_per_m)
    currents = _ordered(phase_currents_a)
    values = {}
    for index, phase in enumerate(PHASES):
        if abs(currents[index]) <= 1.0e-15:
            raise ValueError(f"phase {phase} current is zero")
        values[phase] = complex(gradients[index] / currents[index])
    return values


def assemble_phase_impedance_matrix(
    basis_cases: Mapping[str, GetdpCasePhasors],
    *,
    inactive_current_tolerance: float = 1.0e-8,
) -> np.ndarray:
    if set(basis_cases) != set(PHASES):
        raise ValueError("basis cases must contain exactly A, B, and C")
    if inactive_current_tolerance <= 0.0:
        raise ValueError("inactive current tolerance must be positive")

    matrix = np.zeros((3, 3), dtype=complex)
    for column, excited_phase in enumerate(PHASES):
        case = basis_cases[excited_phase]
        currents = _ordered(case.phase_currents_a)
        active_current = currents[column]
        if abs(active_current) <= 1.0e-15:
            raise ValueError(
                f"basis excitation {excited_phase} has zero active current"
            )
        inactive = [
            abs(current)
            for index, current in enumerate(currents)
            if index != column
        ]
        if max(inactive) > inactive_current_tolerance * abs(active_current):
            raise ValueError(
                f"basis excitation {excited_phase} contains inactive "
                "phase current"
            )
        voltages = _ordered(case.phase_voltage_gradients_v_per_m)
        matrix[:, column] = (
            np.asarray(voltages, dtype=complex) / active_current
        )
    return matrix


def symmetrical_component_transform() -> np.ndarray:
    operator = np.exp(1j * 2.0 * pi / 3.0)
    return np.asarray(
        [
            [1.0, 1.0, 1.0],
            [1.0, operator**2, operator],
            [1.0, operator, operator**2],
        ],
        dtype=complex,
    )


def phase_to_sequence_impedance_matrix(
    phase_impedance_matrix: Sequence[Sequence[complex]] | np.ndarray,
) -> np.ndarray:
    matrix = np.asarray(phase_impedance_matrix, dtype=complex)
    if matrix.shape != (3, 3):
        raise ValueError("phase impedance matrix must have shape (3, 3)")
    transform = symmetrical_component_transform()
    return np.linalg.inv(transform) @ matrix @ transform


def reconstruct_phase_voltages(
    phase_impedance_matrix: Sequence[Sequence[complex]] | np.ndarray,
    phase_currents_a: Mapping[str, complex],
) -> dict[str, complex]:
    matrix = np.asarray(phase_impedance_matrix, dtype=complex)
    if matrix.shape != (3, 3):
        raise ValueError("phase impedance matrix must have shape (3, 3)")
    currents = np.asarray(_ordered(phase_currents_a), dtype=complex)
    voltages = matrix @ currents
    return {
        phase: complex(voltages[index])
        for index, phase in enumerate(PHASES)
    }


def solve_voltage_driven_floating_star(
    phase_impedance_matrix_ohm_per_m: (
        Sequence[Sequence[complex]] | np.ndarray
    ),
    source_phase_voltages_v: Mapping[str, complex],
    *,
    length_m: float,
) -> VoltageDrivenStarResult:
    matrix = np.asarray(
        phase_impedance_matrix_ohm_per_m,
        dtype=complex,
    )
    if matrix.shape != (3, 3):
        raise ValueError("phase impedance matrix must have shape (3, 3)")
    if length_m <= 0.0:
        raise ValueError("length must be positive")

    source_voltages = np.asarray(
        _ordered(source_phase_voltages_v),
        dtype=complex,
    )
    augmented = np.zeros((4, 4), dtype=complex)
    augmented[:3, :3] = matrix * length_m
    augmented[:3, 3] = 1.0
    augmented[3, :3] = 1.0
    right_hand_side = np.zeros(4, dtype=complex)
    right_hand_side[:3] = source_voltages

    try:
        solution = np.linalg.solve(augmented, right_hand_side)
    except np.linalg.LinAlgError as error:
        raise ValueError(
            "floating-star circuit matrix is singular"
        ) from error

    currents = {
        phase: complex(solution[index])
        for index, phase in enumerate(PHASES)
    }
    receiver_star_voltage = complex(solution[3])
    cable_drops = {
        phase: complex(
            source_voltages[index] - receiver_star_voltage
        )
        for index, phase in enumerate(PHASES)
    }
    return VoltageDrivenStarResult(
        phase_currents_a=currents,
        receiver_star_voltage_v=receiver_star_voltage,
        cable_voltage_drops_v=cable_drops,
    )


def parse_getdp_phasor(path: Path) -> complex:
    path = Path(path)
    tokens = path.read_text(encoding="utf-8").split()
    if len(tokens) < 3:
        raise ValueError(f"invalid GetDP phasor table: {path}")
    return complex(float(tokens[-2]), float(tokens[-1]))


def parse_getdp_scalar(path: Path) -> float:
    value = parse_getdp_phasor(path)
    if abs(value.imag) > 1.0e-10 * max(abs(value.real), 1.0):
        raise ValueError(f"expected real GetDP scalar in {path}")
    return float(value.real)


def read_getdp_case(output_dir: Path) -> GetdpCasePhasors:
    output_dir = Path(output_dir)
    voltages = {
        phase: parse_getdp_phasor(output_dir / f"voltage_{phase}.txt")
        for phase in PHASES
    }
    currents = {
        phase: parse_getdp_phasor(output_dir / f"current_{phase}.txt")
        for phase in PHASES
    }
    screen_voltages = {}
    for phase in PHASES:
        screen_voltage_path = output_dir / f"voltage_screen_{phase}.txt"
        screen_voltages[phase] = (
            parse_getdp_phasor(screen_voltage_path)
            if screen_voltage_path.exists()
            else 0.0 + 0.0j
        )
    screens = {
        phase: parse_getdp_phasor(
            output_dir / f"current_screen_{phase}.txt"
        )
        for phase in PHASES
    }
    return GetdpCasePhasors(
        phase_voltage_gradients_v_per_m=voltages,
        screen_voltage_gradients_v_per_m=screen_voltages,
        phase_currents_a=currents,
        screen_currents_a=screens,
        conductor_losses_w_per_m=parse_getdp_scalar(
            output_dir / "losses_conductors.txt"
        ),
        screen_losses_w_per_m=parse_getdp_scalar(
            output_dir / "losses_screens.txt"
        ),
    )


def calculate_voltage_drop(
    voltage_gradients_for_unit_current_v_per_m: Mapping[str, complex],
    *,
    length_m: float,
    current_a: float,
    power_factor: float,
    nominal_line_voltage_v: float,
    power_factor_mode: str = "lagging",
) -> VoltageDropResult:
    _ordered(voltage_gradients_for_unit_current_v_per_m)
    if length_m <= 0.0:
        raise ValueError("length must be positive")
    if current_a <= 0.0:
        raise ValueError("current must be positive")
    if not 0.0 <= power_factor <= 1.0:
        raise ValueError("power factor must be in the interval [0, 1]")
    if power_factor_mode not in {"lagging", "leading"}:
        raise ValueError(
            "power factor mode must be 'lagging' or 'leading'"
        )
    if nominal_line_voltage_v <= 0.0:
        raise ValueError("nominal line voltage must be positive")

    power_factor_angle_rad = acos(power_factor)
    current_angle_rad = (
        -power_factor_angle_rad
        if power_factor_mode == "lagging"
        else power_factor_angle_rad
    )
    current_multiplier = current_a * np.exp(1j * current_angle_rad)
    phase_series_drops = {
        phase: (
            complex(voltage_gradients_for_unit_current_v_per_m[phase])
            * current_multiplier
            * length_m
        )
        for phase in PHASES
    }

    operator = np.exp(1j * 2.0 * pi / 3.0)
    receiving_phase_magnitude = nominal_line_voltage_v / sqrt(3.0)
    receiving_voltages = {
        "A": complex(receiving_phase_magnitude, 0.0),
        "B": receiving_phase_magnitude * operator**2,
        "C": receiving_phase_magnitude * operator,
    }
    sending_voltages = {
        phase: receiving_voltages[phase] + phase_series_drops[phase]
        for phase in PHASES
    }

    line_pairs = (("A", "B"), ("B", "C"), ("C", "A"))
    line_drops: dict[str, float] = {}
    for first, second in line_pairs:
        sending_line_voltage = abs(
            sending_voltages[first] - sending_voltages[second]
        )
        line_drops[f"{first}{second}"] = (
            sending_line_voltage - nominal_line_voltage_v
        )

    sequence_impedance = positive_sequence(
        voltage_gradients_for_unit_current_v_per_m
    )
    sin_phi = sqrt(max(0.0, 1.0 - power_factor**2))
    reactive_sign = 1.0 if power_factor_mode == "lagging" else -1.0
    approximate_drop = (
        sqrt(3.0)
        * current_a
        * length_m
        * (
            sequence_impedance.real * power_factor
            + reactive_sign * sequence_impedance.imag * sin_phi
        )
    )
    line_drop_values = tuple(line_drops.values())

    return VoltageDropResult(
        average_line_drop_v=float(np.mean(line_drop_values)),
        maximum_line_drop_v=float(max(line_drop_values)),
        minimum_line_drop_v=float(min(line_drop_values)),
        approximate_line_drop_v=float(approximate_drop),
        line_drops_v=line_drops,
        phase_series_drop_magnitudes_v={
            phase: float(abs(value))
            for phase, value in phase_series_drops.items()
        },
    )
