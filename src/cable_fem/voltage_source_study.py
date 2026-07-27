from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from cable_fem.getdp_study import (
    GetdpCasePhasors,
    PHASES,
    sequence_components,
)


@dataclass(frozen=True)
class VoltageDrivenCaseMetrics:
    receiver_star_voltage_v: complex
    receiver_star_estimates_v: dict[str, complex]
    receiver_star_spread_v: float
    cable_voltage_drops_v: dict[str, complex]
    source_impedances_ohm: dict[str, complex]
    cable_impedances_ohm: dict[str, complex]
    current_sequences_a: dict[str, complex]
    source_voltage_sequences_v: dict[str, complex]
    cable_voltage_sequences_v: dict[str, complex]
    positive_sequence_impedance_ohm: complex
    kcl_residual_a: complex
    source_power_va: complex
    cable_power_va: complex
    joule_losses_w: float


def _validate_phase_values(
    values: Mapping[str, complex],
    *,
    quantity: str,
) -> dict[str, complex]:
    if set(values) != set(PHASES):
        raise ValueError(
            f"{quantity} must contain exactly A, B, and C"
        )
    return {
        phase: complex(values[phase])
        for phase in PHASES
    }


def _phase_ratios(
    numerators: Mapping[str, complex],
    currents: Mapping[str, complex],
) -> dict[str, complex]:
    ratios = {}
    for phase in PHASES:
        if abs(currents[phase]) <= 1.0e-15:
            raise ValueError(f"phase {phase} current is zero")
        ratios[phase] = complex(numerators[phase] / currents[phase])
    return ratios


def analyze_voltage_driven_case(
    case: GetdpCasePhasors,
    source_phase_voltages_v: Mapping[str, complex],
    *,
    length_m: float,
) -> VoltageDrivenCaseMetrics:
    if length_m <= 0.0:
        raise ValueError("length must be positive")

    source_voltages = _validate_phase_values(
        source_phase_voltages_v,
        quantity="source phase voltages",
    )
    currents = _validate_phase_values(
        case.phase_currents_a,
        quantity="phase currents",
    )
    gradients = _validate_phase_values(
        case.phase_voltage_gradients_v_per_m,
        quantity="phase voltage gradients",
    )
    cable_drops = {
        phase: complex(gradients[phase] * length_m)
        for phase in PHASES
    }
    neutral_estimates = {
        phase: complex(source_voltages[phase] - cable_drops[phase])
        for phase in PHASES
    }
    receiver_star_voltage = complex(
        sum(neutral_estimates.values()) / len(PHASES)
    )
    neutral_spread = max(
        abs(neutral_estimates[phase] - receiver_star_voltage)
        for phase in PHASES
    )

    current_sequences = sequence_components(currents)
    source_sequences = sequence_components(source_voltages)
    cable_sequences = sequence_components(cable_drops)
    if abs(current_sequences["1"]) <= 1.0e-15:
        raise ValueError("positive-sequence current is zero")

    source_power = sum(
        source_voltages[phase] * currents[phase].conjugate()
        for phase in PHASES
    )
    cable_power = sum(
        cable_drops[phase] * currents[phase].conjugate()
        for phase in PHASES
    )
    joule_losses = (
        case.conductor_losses_w_per_m
        + case.screen_losses_w_per_m
    ) * length_m

    return VoltageDrivenCaseMetrics(
        receiver_star_voltage_v=receiver_star_voltage,
        receiver_star_estimates_v=neutral_estimates,
        receiver_star_spread_v=float(neutral_spread),
        cable_voltage_drops_v=cable_drops,
        source_impedances_ohm=_phase_ratios(
            source_voltages,
            currents,
        ),
        cable_impedances_ohm=_phase_ratios(
            cable_drops,
            currents,
        ),
        current_sequences_a=current_sequences,
        source_voltage_sequences_v=source_sequences,
        cable_voltage_sequences_v=cable_sequences,
        positive_sequence_impedance_ohm=complex(
            cable_sequences["1"] / current_sequences["1"]
        ),
        kcl_residual_a=complex(sum(currents.values())),
        source_power_va=complex(source_power),
        cable_power_va=complex(cable_power),
        joule_losses_w=float(joule_losses),
    )
