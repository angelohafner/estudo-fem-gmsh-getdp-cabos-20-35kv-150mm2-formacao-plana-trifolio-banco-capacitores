from __future__ import annotations

import csv
import json
import math
import re
import shutil
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import yaml
from numpy.typing import NDArray

from cable_fem.geometry import CableCentre, cable_centres
from cable_fem.materials import (
    ALUMINIUM_TEMPERATURE_COEFFICIENT_PER_DEG_C,
    COPPER_TEMPERATURE_COEFFICIENT_PER_DEG_C,
)
from cable_fem.models import SystemSpec


FLOAT_RE = re.compile(
    r"[+-]?(?:(?:\d+\.\d*)|(?:\.\d+)|(?:\d+))(?:[EeDd][+-]?\d+)?"
)
ATP_RUNTIME = Path("C:/ATP/ATP/GNUATP/tpbigG.exe")
ATP_RUN_ROOT = Path("C:/ATP/ATP/CodexRuns")


ComplexMatrix = NDArray[np.complex128]


@dataclass(frozen=True)
class AtpSettings:
    earth_resistivity_ohm_m: float
    burial_depth_m: float
    insulation_relative_permittivity: float
    jacket_relative_permittivity: float
    copper_resistivity_20_ohm_m: float
    model_length_m: float
    screen_grounding: str

    def validate(self) -> None:
        positive_values = {
            "earth resistivity": self.earth_resistivity_ohm_m,
            "burial depth": self.burial_depth_m,
            "insulation relative permittivity": self.insulation_relative_permittivity,
            "jacket relative permittivity": self.jacket_relative_permittivity,
            "copper resistivity": self.copper_resistivity_20_ohm_m,
            "model length": self.model_length_m,
        }
        for name, value in positive_values.items():
            if value <= 0.0:
                raise ValueError(f"{name} must be positive")
        if self.screen_grounding not in {"both_ends", "single_end"}:
            raise ValueError("screen grounding must be both_ends or single_end")


@dataclass(frozen=True)
class AtpRunArtifacts:
    deck_path: Path
    listing_path: Path
    punch_path: Path | None
    debug_path: Path | None
    stdout: str
    stderr: str


@dataclass(frozen=True)
class AtpStudyResults:
    grounded_phase_matrix_ohm_per_m: ComplexMatrix
    full_conductor_matrix_ohm_per_m: ComplexMatrix
    sequence_matrix_ohm_per_m: ComplexMatrix
    screen_currents_for_positive_sequence_a: ComplexMatrix
    screen_currents_for_zero_sequence_a: ComplexMatrix

    @property
    def grounded_phase_matrix_ohm_per_km(self) -> ComplexMatrix:
        return self.grounded_phase_matrix_ohm_per_m * 1000.0

    @property
    def sequence_matrix_ohm_per_km(self) -> ComplexMatrix:
        return self.sequence_matrix_ohm_per_m * 1000.0

    @property
    def z1_ohm_per_km(self) -> complex:
        return complex(self.sequence_matrix_ohm_per_km[1, 1])

    @property
    def z0_ohm_per_km(self) -> complex:
        return complex(self.sequence_matrix_ohm_per_km[0, 0])


def load_atp_settings(path: Path) -> AtpSettings:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("configuration root must be a mapping")
    atp_data = raw.get("atp", {})
    if not isinstance(atp_data, dict):
        raise ValueError("atp section must be a mapping")
    settings = AtpSettings(
        earth_resistivity_ohm_m=float(atp_data.get("earth_resistivity_ohm_m", 100.0)),
        burial_depth_m=float(atp_data.get("burial_depth_m", 1.0)),
        insulation_relative_permittivity=float(
            atp_data.get("insulation_relative_permittivity", 2.3)
        ),
        jacket_relative_permittivity=float(
            atp_data.get("jacket_relative_permittivity", 3.5)
        ),
        copper_resistivity_20_ohm_m=float(
            atp_data.get("copper_resistivity_20_ohm_m", 1.7241e-8)
        ),
        model_length_m=float(atp_data.get("model_length_m", 1.0)),
        screen_grounding=str(atp_data.get("screen_grounding", "both_ends")),
    )
    settings.validate()
    return settings


def compact_atp_float(value: float) -> str:
    text = f"{value:.5E}"
    text = text.replace("E-0", "E-").replace("E+0", "E+")
    if len(text) <= 10:
        return text.rjust(10)
    text = f"{value:.4E}"
    text = text.replace("E-0", "E-").replace("E+0", "E+")
    if len(text) <= 10:
        return text.rjust(10)
    raise ValueError(f"value cannot be represented in ATP E10 field: {value}")


def compact_atp_line(values: list[float]) -> str:
    return "".join(compact_atp_float(value) for value in values)


def equivalent_screen_outer_radius_m(system: SystemSpec) -> float:
    inner_radius_m = system.cable.insulation_outer_radius_m
    area_m2 = system.cable.screen_area_m2
    return math.sqrt(inner_radius_m * inner_radius_m + area_m2 / math.pi)


def calibrated_core_resistivity_ohm_m(system: SystemSpec) -> float:
    area_m2 = math.pi * system.cable.conductor_radius_m * system.cable.conductor_radius_m
    return system.cable.dc_resistance_20_ohm_per_m * area_m2


def conductor_resistivity_ohm_m(
    system: SystemSpec,
    temperature_deg_c: float,
) -> float:
    factor = 1.0 + (
        ALUMINIUM_TEMPERATURE_COEFFICIENT_PER_DEG_C
        * (temperature_deg_c - 20.0)
    )
    if factor <= 0.0:
        raise ValueError("invalid aluminium temperature factor")
    return calibrated_core_resistivity_ohm_m(system) * factor


def copper_resistivity_ohm_m(
    settings: AtpSettings,
    temperature_deg_c: float,
) -> float:
    factor = 1.0 + (
        COPPER_TEMPERATURE_COEFFICIENT_PER_DEG_C
        * (temperature_deg_c - 20.0)
    )
    if factor <= 0.0:
        raise ValueError("invalid copper temperature factor")
    return settings.copper_resistivity_20_ohm_m * factor


def formation_cable_centres(
    system: SystemSpec,
    formation: str,
) -> tuple[CableCentre, ...]:
    if formation == "flat":
        return cable_centres(system)
    if formation == "trefoil":
        pitch = system.cable_pitch_m
        height = math.sqrt(3.0) * pitch / 2.0
        coordinates = {
            "A": (-pitch / 2.0, -height / 3.0),
            "B": (pitch / 2.0, -height / 3.0),
            "C": (0.0, 2.0 * height / 3.0),
        }
        centres = []
        for index, phase in enumerate(("A", "B", "C")):
            x_m, y_m = coordinates[phase]
            centres.append(
                CableCentre(
                    index=index,
                    phase=phase,
                    phase_position=0,
                    x_m=x_m,
                    y_m=y_m,
                )
            )
        return tuple(centres)
    raise ValueError("formation must be flat or trefoil")


def build_cable_parameters_deck(
    system: SystemSpec,
    settings: AtpSettings,
    *,
    grounded_screens: bool,
    formation: str = "flat",
    temperature_deg_c: float = 20.0,
) -> str:
    system.validate()
    settings.validate()

    centres = formation_cable_centres(system, formation)
    if len(centres) != 3:
        raise ValueError("ATP deck generation expects exactly three single-core cables")

    screen_outer_radius_m = equivalent_screen_outer_radius_m(system)
    radii = [
        0.0,
        system.cable.conductor_radius_m,
        system.cable.insulation_outer_radius_m,
        screen_outer_radius_m,
        system.cable.overall_radius_m,
    ]
    physical = [
        conductor_resistivity_ohm_m(system, temperature_deg_c),
        1.0,
        1.0,
        settings.insulation_relative_permittivity,
        copper_resistivity_ohm_m(settings, temperature_deg_c),
        1.0,
        1.0,
        settings.jacket_relative_permittivity,
    ]
    coordinates: list[float] = []
    minimum_x_m = min(centre.x_m for centre in centres)
    for centre in centres:
        coordinates.append(settings.burial_depth_m - centre.y_m)
        coordinates.append(centre.x_m - minimum_x_m)

    grounded_count = 3 if grounded_screens else 0
    formation_label = "Trefoil formation" if formation == "trefoil" else "Flat formation"
    deck_lines = [
        f"C {formation_label} cable impedance study - Prysmian Voltalene 20/35 kV Al 150 mm2",
        "C Three single-core cables generated from config/cable_system.yaml.",
        f"C Resistivities are temperature-corrected at {temperature_deg_c:.1f} degC.",
        "C Screens are reduced only for the both-ends grounded reference deck.",
        "CABLE PARAMETERS",
        "C       <BUS1><BUS2> pairs for phase cores and metallic screens",
        "BRANCH  CA1   CA2   CB1   CB2   CC1   CC2   SA1   SA2   SB1   SB2   SC1   SC2",
        "$ERASE",
        "C ITPISYST<NPC>IEARTKMODEIZFLAIYFLA<NPP>NGRNDIDATA<IYG>",
        f"    2   -1    3         1    0              {grounded_count}    0    0",
        "C Number of conductors per single-core coaxial cable: core + metallic screen",
        "    2    2    2",
        "C Boundary radii: R1 core inner, R2 core outer, R3 screen inner, R4 screen outer, R5 jacket outer",
        compact_atp_line(radii),
        "C Physical data: rho_core, mu_core, mu_ins1, eps_ins1, rho_screen, mu_screen, mu_ins2, eps_ins2",
        compact_atp_line(physical),
        compact_atp_line(radii),
        compact_atp_line(physical),
        compact_atp_line(radii),
        compact_atp_line(physical),
        f"C {formation_label}: vertical depth followed by horizontal coordinate for A, B, C.",
        "C -VERT--><-HORIZ--><--VERT--><-HORIZ--><--VERT--><-HORIZ-->",
        compact_atp_line(coordinates),
        "C ----ROE-----><------FREQ--->IDEC>IPNT><-DIST-><-IPUNCH->",
        (
            f"{settings.earth_resistivity_ohm_m:14.1f}"
            f"{system.frequency_hz:16.1f}"
            f"{settings.model_length_m:18.1f}"
            "         2"
        ),
        "$PUNCH",
        "",
    ]
    return "\n".join(deck_lines)


def run_atp_deck(
    deck_text: str,
    *,
    case_name: str,
    output_dir: Path,
    atp_executable: Path = ATP_RUNTIME,
    run_root: Path = ATP_RUN_ROOT,
) -> AtpRunArtifacts:
    if not atp_executable.exists():
        raise FileNotFoundError(atp_executable)

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    run_root.mkdir(parents=True, exist_ok=True)

    stamp = f"{time.time_ns() % 1_000_000_000:09d}"
    scratch_dir = run_root / f"cbl_{stamp}"
    scratch_dir.mkdir(parents=True, exist_ok=True)

    scratch_deck = scratch_dir / "case.dat"
    scratch_deck.write_text(deck_text, encoding="ascii")
    prefix = str(scratch_dir / "case.")

    completed = subprocess.run(
        [str(atp_executable), "disk", str(scratch_deck), prefix, "-R"],
        cwd=str(atp_executable.parent),
        check=False,
        capture_output=True,
        text=True,
    )

    produced_paths = {
        suffix: scratch_dir / f"case.{suffix}"
        for suffix in ("lis", "pch", "dbg", "pl4")
    }
    if not produced_paths["lis"].exists():
        raise RuntimeError(
            "ATP did not produce a listing file.\n"
            + completed.stdout
            + "\n"
            + completed.stderr
        )

    copied_paths: dict[str, Path] = {}
    for suffix, scratch_path in produced_paths.items():
        if scratch_path.exists():
            destination = output_dir / f"{case_name}.{suffix}"
            shutil.copy2(scratch_path, destination)
            copied_paths[suffix] = destination

    deck_destination = output_dir / f"{case_name}.dat"
    deck_destination.write_text(deck_text, encoding="ascii")

    listing_text = copied_paths["lis"].read_text(encoding="latin-1", errors="replace")
    if "KILL =" in listing_text or "error termination" in listing_text.lower():
        raise RuntimeError(f"ATP listing reports an error: {copied_paths['lis']}")

    return AtpRunArtifacts(
        deck_path=deck_destination,
        listing_path=copied_paths["lis"],
        punch_path=copied_paths.get("pch"),
        debug_path=copied_paths.get("dbg"),
        stdout=completed.stdout,
        stderr=completed.stderr,
    )


def _parse_float_values(line: str, limit: int | None = None) -> list[float]:
    values = [
        float(match.group(0).replace("D", "E").replace("d", "E"))
        for match in FLOAT_RE.finditer(line)
    ]
    if limit is not None:
        return values[:limit]
    return values


def parse_total_impedance_matrix(listing_path: Path) -> ComplexMatrix:
    lines = Path(listing_path).read_text(encoding="latin-1", errors="replace").splitlines()
    header_index = None
    for index, line in enumerate(lines):
        if "Total impedance [Zc], in ohm/m" in line:
            header_index = index
            break
    if header_index is None:
        raise ValueError(f"could not find total impedance matrix in {listing_path}")

    rows: list[list[complex]] = []
    row_index = header_index + 1
    order: int | None = None
    while row_index < len(lines):
        if not lines[row_index].strip():
            row_index = row_index + 1
            continue
        real_values = _parse_float_values(lines[row_index])
        if order is None:
            order = len(real_values)
        if not real_values or len(real_values) < order:
            break
        imag_values = _parse_float_values(lines[row_index + 1], order)
        if len(imag_values) < order:
            raise ValueError("imaginary row has fewer values than expected")
        rows.append(
            [
                complex(real_values[col_index], imag_values[col_index])
                for col_index in range(order)
            ]
        )
        row_index = row_index + 2
        if len(rows) == order:
            break

    if order is None or len(rows) != order:
        raise ValueError("incomplete total impedance matrix")
    return np.asarray(rows, dtype=np.complex128)


def sequence_transform() -> ComplexMatrix:
    a = complex(-0.5, math.sqrt(3.0) / 2.0)
    return np.asarray(
        [
            [1.0 + 0.0j, 1.0 + 0.0j, 1.0 + 0.0j],
            [1.0 + 0.0j, a * a, a],
            [1.0 + 0.0j, a, a * a],
        ],
        dtype=np.complex128,
    )


def sequence_impedance_matrix(phase_matrix: ComplexMatrix) -> ComplexMatrix:
    transform = sequence_transform()
    return np.linalg.inv(transform) @ phase_matrix @ transform


def balanced_positive_phase_currents(magnitude_a: float = 1.0) -> ComplexMatrix:
    a = complex(-0.5, math.sqrt(3.0) / 2.0)
    return np.asarray([magnitude_a, magnitude_a * a * a, magnitude_a * a])


def zero_sequence_phase_currents(magnitude_a: float = 1.0) -> ComplexMatrix:
    return np.asarray([magnitude_a, magnitude_a, magnitude_a], dtype=np.complex128)


def kron_reduce_grounded_screens(full_matrix: ComplexMatrix) -> ComplexMatrix:
    if full_matrix.shape != (6, 6):
        raise ValueError("full conductor matrix must be 6x6")
    z_phase_phase = full_matrix[:3, :3]
    z_phase_screen = full_matrix[:3, 3:]
    z_screen_phase = full_matrix[3:, :3]
    z_screen_screen = full_matrix[3:, 3:]
    return z_phase_phase - z_phase_screen @ np.linalg.solve(
        z_screen_screen,
        z_screen_phase,
    )


def grounded_screen_currents(
    full_matrix: ComplexMatrix,
    phase_currents_a: ComplexMatrix,
) -> ComplexMatrix:
    if full_matrix.shape != (6, 6):
        raise ValueError("full conductor matrix must be 6x6")
    z_screen_phase = full_matrix[3:, :3]
    z_screen_screen = full_matrix[3:, 3:]
    return -np.linalg.solve(z_screen_screen, z_screen_phase @ phase_currents_a)


def single_point_screen_voltage_gradients(
    full_matrix: ComplexMatrix,
    phase_currents_a: ComplexMatrix,
) -> ComplexMatrix:
    if full_matrix.shape != (6, 6):
        raise ValueError("full conductor matrix must be 6x6")
    currents = np.asarray(phase_currents_a, dtype=np.complex128)
    if currents.shape != (3,):
        raise ValueError("phase currents must contain three values")
    z_screen_phase = full_matrix[3:, :3]
    return z_screen_phase @ currents


def phasor_to_dict(value: complex) -> dict[str, float]:
    return {
        "real": float(value.real),
        "imag": float(value.imag),
        "magnitude": float(abs(value)),
        "angle_deg": float(math.degrees(math.atan2(value.imag, value.real))),
    }


def matrix_to_serializable(matrix: ComplexMatrix) -> list[list[dict[str, float]]]:
    return [
        [phasor_to_dict(complex(value)) for value in row]
        for row in matrix.tolist()
    ]


def write_matrix_csv(path: Path, matrix: ComplexMatrix, labels: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["from", "to", "r_ohm_per_km", "x_ohm_per_km"])
        for row_index, from_label in enumerate(labels):
            for col_index, to_label in enumerate(labels):
                value = complex(matrix[row_index, col_index]) * 1000.0
                writer.writerow(
                    [
                        from_label,
                        to_label,
                        f"{value.real:.9g}",
                        f"{value.imag:.9g}",
                    ]
                )


def write_sequence_csv(path: Path, sequence_matrix: ComplexMatrix) -> None:
    labels = ["zero", "positive", "negative"]
    write_matrix_csv(path, sequence_matrix, labels)


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
