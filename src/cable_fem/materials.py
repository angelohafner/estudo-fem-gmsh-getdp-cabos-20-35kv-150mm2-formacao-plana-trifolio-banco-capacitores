from __future__ import annotations

from math import pi

from cable_fem.models import SystemSpec


MU_0_H_PER_M = 4.0e-7 * pi
ALUMINIUM_TEMPERATURE_COEFFICIENT_PER_DEG_C = 0.00403
COPPER_CONDUCTIVITY_20_S_PER_M = 58.0e6
COPPER_TEMPERATURE_COEFFICIENT_PER_DEG_C = 0.00393


def aluminium_conductivity_s_per_m(
    system: SystemSpec,
    temperature_deg_c: float,
) -> float:
    temperature_factor = 1.0 + (
        ALUMINIUM_TEMPERATURE_COEFFICIENT_PER_DEG_C
        * (temperature_deg_c - 20.0)
    )
    if temperature_factor <= 0.0:
        raise ValueError("invalid aluminium temperature factor")
    return (
        system.cable.calibrated_aluminium_conductivity_20_s_per_m
        / temperature_factor
    )


def copper_conductivity_s_per_m(temperature_deg_c: float) -> float:
    temperature_factor = 1.0 + (
        COPPER_TEMPERATURE_COEFFICIENT_PER_DEG_C
        * (temperature_deg_c - 20.0)
    )
    if temperature_factor <= 0.0:
        raise ValueError("invalid copper temperature factor")
    return COPPER_CONDUCTIVITY_20_S_PER_M / temperature_factor


def screen_model_conductivity_s_per_m(
    system: SystemSpec,
    temperature_deg_c: float,
) -> float:
    inner_radius = system.cable.insulation_outer_radius_m
    outer_radius = inner_radius + system.screen_model_thickness_m
    model_area = pi * (outer_radius**2 - inner_radius**2)
    area_ratio = system.cable.screen_area_m2 / model_area
    return copper_conductivity_s_per_m(temperature_deg_c) * area_ratio


def region_conductivity_s_per_m(
    region_name: str,
    system: SystemSpec,
    temperature_deg_c: float,
) -> float:
    if region_name.startswith("conductor_"):
        return aluminium_conductivity_s_per_m(system, temperature_deg_c)
    if region_name.startswith("screen_"):
        return screen_model_conductivity_s_per_m(system, temperature_deg_c)
    return 0.0
