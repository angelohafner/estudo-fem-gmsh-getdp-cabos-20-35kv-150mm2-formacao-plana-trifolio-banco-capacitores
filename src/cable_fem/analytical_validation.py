from __future__ import annotations

import cmath
from math import log10, pi, sqrt
from typing import Sequence


MU0_H_PER_M = 4.0e-7 * pi


def geometric_mean_distance_mm(
    formation: str,
    adjacent_spacing_mm: float,
) -> float:
    if adjacent_spacing_mm <= 0.0:
        raise ValueError("adjacent spacing must be positive")
    if formation == "trefoil":
        return float(adjacent_spacing_mm)
    if formation == "flat":
        return float(adjacent_spacing_mm * 2.0 ** (1.0 / 3.0))
    raise ValueError("formation must be 'flat' or 'trefoil'")


def nexans_inductance_mh_per_km(
    *,
    conductor_radius_mm: float,
    geometric_mean_distance_mm: float,
) -> float:
    if conductor_radius_mm <= 0.0:
        raise ValueError("conductor radius must be positive")
    if geometric_mean_distance_mm <= conductor_radius_mm:
        raise ValueError(
            "geometric mean distance must exceed conductor radius"
        )
    return float(
        0.05
        + 0.46
        * log10(geometric_mean_distance_mm / conductor_radius_mm)
    )


def reactance_ohm_per_km(
    inductance_mh_per_km: float,
    frequency_hz: float,
) -> float:
    if inductance_mh_per_km <= 0.0:
        raise ValueError("inductance must be positive")
    if frequency_hz <= 0.0:
        raise ValueError("frequency must be positive")
    return float(
        2.0 * pi * frequency_hz * inductance_mh_per_km / 1000.0
    )


def balanced_phase_currents(current_a: float) -> tuple[complex, ...]:
    if current_a <= 0.0:
        raise ValueError("current must be positive")
    return (
        complex(current_a, 0.0),
        current_a * cmath.exp(complex(0.0, -2.0 * pi / 3.0)),
        current_a * cmath.exp(complex(0.0, 2.0 * pi / 3.0)),
    )


def formation_positions_m(
    formation: str,
    adjacent_spacing_m: float,
) -> tuple[tuple[float, float], ...]:
    if adjacent_spacing_m <= 0.0:
        raise ValueError("adjacent spacing must be positive")
    if formation == "flat":
        return (
            (-adjacent_spacing_m, 0.0),
            (0.0, 0.0),
            (adjacent_spacing_m, 0.0),
        )
    if formation == "trefoil":
        triangle_height = adjacent_spacing_m * sqrt(3.0) / 2.0
        return (
            (-adjacent_spacing_m / 2.0, -triangle_height / 3.0),
            (adjacent_spacing_m / 2.0, -triangle_height / 3.0),
            (0.0, 2.0 * triangle_height / 3.0),
        )
    raise ValueError("formation must be 'flat' or 'trefoil'")


def balanced_external_field_t(
    conductor_positions_m: Sequence[tuple[float, float]],
    phase_currents_a: Sequence[complex],
    *,
    point_m: tuple[float, float],
) -> float:
    if len(conductor_positions_m) != len(phase_currents_a):
        raise ValueError("positions and currents must have the same length")
    if not conductor_positions_m:
        raise ValueError("at least one conductor is required")

    bx_t = 0.0j
    by_t = 0.0j
    point_x, point_y = point_m
    factor = MU0_H_PER_M / (2.0 * pi)
    for (conductor_x, conductor_y), current in zip(
        conductor_positions_m,
        phase_currents_a,
        strict=True,
    ):
        dx = point_x - conductor_x
        dy = point_y - conductor_y
        radius_squared = dx**2 + dy**2
        if radius_squared <= 0.0:
            raise ValueError("field point cannot coincide with a conductor")
        bx_t = bx_t - factor * complex(current) * dy / radius_squared
        by_t = by_t + factor * complex(current) * dx / radius_squared

    return float(sqrt(abs(bx_t) ** 2 + abs(by_t) ** 2))
