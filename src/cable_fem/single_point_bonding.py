from __future__ import annotations

from dataclasses import dataclass
from math import acos, pi, sqrt
from typing import Mapping

import numpy as np
from numpy.typing import NDArray

from cable_fem.getdp_study import PHASES


@dataclass(frozen=True)
class ScreenVoltageProfile:
    distances_m: NDArray[np.float64]
    voltages_v: dict[str, NDArray[np.complex128]]

    @property
    def open_end_magnitudes_v(self) -> dict[str, float]:
        return {
            phase: float(abs(values[-1]))
            for phase, values in self.voltages_v.items()
        }


def _ordered_screen_gradients(
    gradients_v_per_m: Mapping[str, complex],
) -> dict[str, complex]:
    if set(gradients_v_per_m) != set(PHASES):
        raise ValueError("screen gradients must contain exactly A, B, and C")
    return {
        phase: complex(gradients_v_per_m[phase])
        for phase in PHASES
    }


def operating_current_multiplier(
    *,
    current_a: float,
    power_factor: float,
    power_factor_mode: str = "lagging",
) -> complex:
    if current_a <= 0.0:
        raise ValueError("current must be positive")
    if not 0.0 <= power_factor <= 1.0:
        raise ValueError("power factor must be in the interval [0, 1]")
    if power_factor_mode not in {"lagging", "leading"}:
        raise ValueError("power factor mode must be 'lagging' or 'leading'")

    angle_rad = acos(power_factor)
    if power_factor_mode == "lagging":
        angle_rad = -angle_rad
    return complex(current_a * np.exp(1j * angle_rad))


def calculate_screen_voltage_profile(
    screen_voltage_gradients_for_unit_current_v_per_m: Mapping[str, complex],
    *,
    length_m: float,
    current_a: float,
    power_factor: float,
    power_factor_mode: str = "lagging",
    point_count: int = 151,
) -> ScreenVoltageProfile:
    gradients = _ordered_screen_gradients(
        screen_voltage_gradients_for_unit_current_v_per_m
    )
    if length_m <= 0.0:
        raise ValueError("length must be positive")
    if point_count < 2:
        raise ValueError("point count must be at least two")

    multiplier = operating_current_multiplier(
        current_a=current_a,
        power_factor=power_factor,
        power_factor_mode=power_factor_mode,
    )
    distances = np.linspace(0.0, length_m, point_count, dtype=np.float64)
    voltages = {
        phase: np.asarray(
            complex(gradients[phase]) * multiplier * distances,
            dtype=np.complex128,
        )
        for phase in PHASES
    }
    return ScreenVoltageProfile(distances_m=distances, voltages_v=voltages)


def screen_voltage_profile_rows(
    profile: ScreenVoltageProfile,
    *,
    formation: str,
    source: str,
) -> list[dict[str, float | str]]:
    rows: list[dict[str, float | str]] = []
    for phase in PHASES:
        values = profile.voltages_v[phase]
        for index, distance_m in enumerate(profile.distances_m):
            voltage = complex(values[index])
            rows.append(
                {
                    "source": source,
                    "formation": formation,
                    "screen": phase,
                    "distance_m": float(distance_m),
                    "voltage_real_v": float(voltage.real),
                    "voltage_imag_v": float(voltage.imag),
                    "voltage_magnitude_v": float(abs(voltage)),
                    "voltage_angle_deg": float(
                        np.degrees(np.angle(voltage))
                        if abs(voltage) > sqrt(np.finfo(float).eps)
                        else 0.0
                    ),
                }
            )
    return rows
