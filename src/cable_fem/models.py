from __future__ import annotations

from dataclasses import dataclass
from math import pi
from pathlib import Path
from typing import Any

import yaml


MM_TO_M = 1.0e-3
MM2_TO_M2 = 1.0e-6
OHM_PER_KM_TO_OHM_PER_M = 1.0e-3
TARGET_PHASE_AREA_M2 = 150.0 * MM2_TO_M2


@dataclass(frozen=True)
class CableSpec:
    product_name: str
    part_number: str
    conductor_area_m2: float
    conductor_diameter_m: float
    insulation_outer_diameter_m: float
    overall_diameter_m: float
    screen_area_m2: float
    dc_resistance_20_ohm_per_m: float

    @property
    def conductor_radius_m(self) -> float:
        return self.conductor_diameter_m / 2.0

    @property
    def insulation_outer_radius_m(self) -> float:
        return self.insulation_outer_diameter_m / 2.0

    @property
    def overall_radius_m(self) -> float:
        return self.overall_diameter_m / 2.0

    @property
    def conductor_geometric_area_m2(self) -> float:
        return pi * self.conductor_radius_m**2

    @property
    def calibrated_aluminium_conductivity_20_s_per_m(self) -> float:
        return 1.0 / (
            self.dc_resistance_20_ohm_per_m
            * self.conductor_geometric_area_m2
        )

    def validate(self) -> None:
        positive_values = {
            "conductor area": self.conductor_area_m2,
            "conductor diameter": self.conductor_diameter_m,
            "insulation outer diameter": self.insulation_outer_diameter_m,
            "overall diameter": self.overall_diameter_m,
            "screen area": self.screen_area_m2,
            "DC resistance": self.dc_resistance_20_ohm_per_m,
        }
        for name, value in positive_values.items():
            if value <= 0.0:
                raise ValueError(f"{name} must be positive")

        if not (
            self.conductor_diameter_m
            < self.insulation_outer_diameter_m
            < self.overall_diameter_m
        ):
            raise ValueError(
                "Cable diameters must be nested: conductor < insulation < overall"
            )


@dataclass(frozen=True)
class SystemSpec:
    cable: CableSpec
    frequency_hz: float
    parallel_cables_per_phase: int
    phase_sequence: tuple[str, ...]
    cable_clearance_m: float
    outer_domain_radius_m: float
    screen_model_thickness_m: float

    @property
    def phase_conductor_area_m2(self) -> float:
        return self.parallel_cables_per_phase * self.cable.conductor_area_m2

    @property
    def cable_pitch_m(self) -> float:
        return self.cable.overall_diameter_m + self.cable_clearance_m

    @property
    def cable_count(self) -> int:
        return len(self.phase_sequence)

    @property
    def row_half_width_m(self) -> float:
        centre_half_width = (self.cable_count - 1) * self.cable_pitch_m / 2.0
        return centre_half_width + self.cable.overall_radius_m

    def validate(self) -> None:
        self.cable.validate()

        if self.frequency_hz <= 0.0:
            raise ValueError("frequency must be positive")
        if self.parallel_cables_per_phase <= 0:
            raise ValueError("parallel cable count must be positive")
        if self.cable_clearance_m < 0.0:
            raise ValueError("cable clearance cannot be negative")
        if self.screen_model_thickness_m <= 0.0:
            raise ValueError("screen model thickness must be positive")
        if self.screen_model_thickness_m >= (
            self.cable.overall_radius_m - self.cable.insulation_outer_radius_m
        ):
            raise ValueError("screen model thickness does not fit inside sheath")

        required_length = 3 * self.parallel_cables_per_phase
        if self.cable_count != required_length:
            raise ValueError(
                "phase sequence length must equal three times the parallel count"
            )
        if set(self.phase_sequence) != {"A", "B", "C"}:
            raise ValueError("phase sequence must contain only A, B, and C")
        for phase in ("A", "B", "C"):
            if self.phase_sequence.count(phase) != self.parallel_cables_per_phase:
                raise ValueError(f"phase {phase} cable count is inconsistent")

        if abs(self.phase_conductor_area_m2 - TARGET_PHASE_AREA_M2) > 1.0e-12:
            raise ValueError("installed conductor area must be exactly 150 mm2 per phase")

        minimum_outer_radius = 2.0 * self.row_half_width_m
        if self.outer_domain_radius_m <= minimum_outer_radius:
            raise ValueError(
                "outer domain radius must exceed twice the cable-row half width"
            )


def _required(mapping: dict[str, Any], key: str) -> Any:
    if key not in mapping:
        raise ValueError(f"missing configuration key: {key}")
    return mapping[key]


def load_system_spec(path: Path) -> SystemSpec:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("configuration root must be a mapping")

    cable_data = _required(raw, "cable")
    system_data = _required(raw, "system")
    if not isinstance(cable_data, dict) or not isinstance(system_data, dict):
        raise ValueError("cable and system sections must be mappings")

    cable = CableSpec(
        product_name=str(_required(cable_data, "product_name")),
        part_number=str(_required(cable_data, "part_number")),
        conductor_area_m2=float(_required(cable_data, "conductor_area_mm2"))
        * MM2_TO_M2,
        conductor_diameter_m=float(
            _required(cable_data, "conductor_diameter_mm")
        )
        * MM_TO_M,
        insulation_outer_diameter_m=float(
            _required(cable_data, "insulation_outer_diameter_mm")
        )
        * MM_TO_M,
        overall_diameter_m=float(_required(cable_data, "overall_diameter_mm"))
        * MM_TO_M,
        screen_area_m2=float(_required(cable_data, "screen_area_mm2"))
        * MM2_TO_M2,
        dc_resistance_20_ohm_per_m=float(
            _required(cable_data, "dc_resistance_20_ohm_per_km")
        )
        * OHM_PER_KM_TO_OHM_PER_M,
    )
    system = SystemSpec(
        cable=cable,
        frequency_hz=float(_required(system_data, "frequency_hz")),
        parallel_cables_per_phase=int(
            _required(system_data, "parallel_cables_per_phase")
        ),
        phase_sequence=tuple(
            str(value) for value in _required(system_data, "phase_sequence")
        ),
        cable_clearance_m=float(_required(system_data, "cable_clearance_mm"))
        * MM_TO_M,
        outer_domain_radius_m=float(
            _required(system_data, "outer_domain_radius_m")
        ),
        screen_model_thickness_m=float(
            _required(system_data, "screen_model_thickness_mm")
        )
        * MM_TO_M,
    )
    system.validate()
    return system
