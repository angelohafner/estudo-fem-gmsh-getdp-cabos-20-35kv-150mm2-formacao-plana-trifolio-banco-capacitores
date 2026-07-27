from __future__ import annotations

from dataclasses import dataclass
from math import pi
from typing import Any

import numpy as np

from cable_fem.getdp_study import (
    balanced_phase_currents,
    calculate_voltage_drop,
    phase_to_sequence_impedance_matrix,
    reconstruct_phase_voltages,
)


@dataclass(frozen=True)
class FormationMetrics:
    phase_matrix_ohm_per_km: np.ndarray
    phase_matrix_ohm: np.ndarray
    sequence_matrix_ohm_per_km: np.ndarray
    sequence_matrix_ohm: np.ndarray
    positive_sequence_impedance_ohm_per_km: complex
    average_line_drop_v: float
    minimum_line_drop_v: float
    maximum_line_drop_v: float
    approximate_line_drop_v: float
    line_drops_v: dict[str, float]
    total_balanced_losses_w: float
    length_m: float
    current_a: float
    power_factor: float
    power_factor_mode: str
    nominal_line_voltage_v: float

    @property
    def positive_sequence_angle_deg(self) -> float:
        return float(
            np.angle(self.positive_sequence_impedance_ohm_per_km)
            * 180.0
            / pi
        )

    @property
    def line_drop_spread_v(self) -> float:
        return self.maximum_line_drop_v - self.minimum_line_drop_v


def percent_difference(value: float, reference: float) -> float:
    if abs(reference) <= 1.0e-15:
        raise ValueError("reference value must be non-zero")
    return float((value - reference) / reference * 100.0)


def calculate_formation_metrics(
    phase_matrix_ohm_per_km: np.ndarray,
    *,
    length_m: float,
    current_a: float,
    power_factor: float,
    nominal_line_voltage_v: float,
    power_factor_mode: str = "lagging",
) -> FormationMetrics:
    matrix = np.asarray(phase_matrix_ohm_per_km, dtype=complex)
    if matrix.shape != (3, 3):
        raise ValueError("phase impedance matrix must have shape (3, 3)")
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

    sequence_matrix = phase_to_sequence_impedance_matrix(matrix)
    positive_sequence = complex(sequence_matrix[1, 1])
    length_km = length_m / 1000.0
    unit_currents = balanced_phase_currents(1.0)
    unit_gradients = reconstruct_phase_voltages(
        matrix / 1000.0,
        unit_currents,
    )
    voltage_drop = calculate_voltage_drop(
        unit_gradients,
        length_m=length_m,
        current_a=current_a,
        power_factor=power_factor,
        nominal_line_voltage_v=nominal_line_voltage_v,
        power_factor_mode=power_factor_mode,
    )
    total_losses = (
        3.0
        * current_a**2
        * positive_sequence.real
        * length_km
    )

    return FormationMetrics(
        phase_matrix_ohm_per_km=matrix,
        phase_matrix_ohm=matrix * length_km,
        sequence_matrix_ohm_per_km=sequence_matrix,
        sequence_matrix_ohm=sequence_matrix * length_km,
        positive_sequence_impedance_ohm_per_km=positive_sequence,
        average_line_drop_v=voltage_drop.average_line_drop_v,
        minimum_line_drop_v=voltage_drop.minimum_line_drop_v,
        maximum_line_drop_v=voltage_drop.maximum_line_drop_v,
        approximate_line_drop_v=voltage_drop.approximate_line_drop_v,
        line_drops_v=voltage_drop.line_drops_v,
        total_balanced_losses_w=float(total_losses),
        length_m=float(length_m),
        current_a=float(current_a),
        power_factor=float(power_factor),
        power_factor_mode=power_factor_mode,
        nominal_line_voltage_v=float(nominal_line_voltage_v),
    )


def compare_formation_metrics(
    flat: FormationMetrics,
    trefoil: FormationMetrics,
) -> dict[str, Any]:
    flat_z1 = flat.positive_sequence_impedance_ohm_per_km
    trefoil_z1 = trefoil.positive_sequence_impedance_ohm_per_km
    line_drop_difference = (
        flat.average_line_drop_v - trefoil.average_line_drop_v
    )
    loss_difference = (
        flat.total_balanced_losses_w
        - trefoil.total_balanced_losses_w
    )
    return {
        "r1_difference_ohm_per_km": flat_z1.real - trefoil_z1.real,
        "r1_difference_percent": percent_difference(
            flat_z1.real,
            trefoil_z1.real,
        ),
        "x1_difference_ohm_per_km": flat_z1.imag - trefoil_z1.imag,
        "x1_difference_percent": percent_difference(
            flat_z1.imag,
            trefoil_z1.imag,
        ),
        "z1_magnitude_difference_ohm_per_km": (
            abs(flat_z1) - abs(trefoil_z1)
        ),
        "z1_magnitude_difference_percent": percent_difference(
            abs(flat_z1),
            abs(trefoil_z1),
        ),
        "z1_angle_difference_deg": (
            flat.positive_sequence_angle_deg
            - trefoil.positive_sequence_angle_deg
        ),
        "z1_angle_difference_percent": percent_difference(
            flat.positive_sequence_angle_deg,
            trefoil.positive_sequence_angle_deg,
        ),
        "line_drop_difference_v": line_drop_difference,
        "line_drop_difference_percent": percent_difference(
            flat.average_line_drop_v,
            trefoil.average_line_drop_v,
        ),
        "line_drop_vs_nominal_percent": (
            line_drop_difference
            / flat.nominal_line_voltage_v
            * 100.0
        ),
        "loss_difference_w": loss_difference,
        "loss_difference_percent": percent_difference(
            flat.total_balanced_losses_w,
            trefoil.total_balanced_losses_w,
        ),
        "flat_line_drop_spread_v": flat.line_drop_spread_v,
        "trefoil_line_drop_spread_v": trefoil.line_drop_spread_v,
    }
