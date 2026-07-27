from __future__ import annotations

import argparse
import cmath
from dataclasses import dataclass
from math import pi, sqrt
from pathlib import Path
import subprocess
import sys
import time
from typing import Any

import matplotlib

matplotlib.use("Agg")

from matplotlib.collections import PolyCollection
from matplotlib.colors import Normalize
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from cable_fem.getdp_fields import (  # noqa: E402
    load_getdp_vector_view_complex,
    phase_element_masks,
    summarize_phase_electric_field,
)
from cable_fem.getdp_study import (  # noqa: E402
    PHASES,
    floating_star_expected_current,
    operational_impedances,
    read_getdp_case,
    sequence_components,
)
from cable_fem.impedance_matrix import (  # noqa: E402
    complex_relative_error_percent,
)


MODELS_DIR = ROOT / "models"
OUTPUTS_DIR = ROOT / "outputs"
MESH_DIR = OUTPUTS_DIR / "mesh"
GETDP_DIR = OUTPUTS_DIR / "getdp"
Y_GETDP_DIR = GETDP_DIR / "y_sequence"
DATA_DIR = OUTPUTS_DIR / "data"
FIGURE_DIR = OUTPUTS_DIR / "figures"
REPORT_DIR = OUTPUTS_DIR / "reports"
GETDP_EXE = (
    ROOT
    / "tools"
    / "getdp"
    / "runtime"
    / "getdp-git-Windows64"
    / "getdp.exe"
)
GETDP_PRO = MODELS_DIR / "cable_magnetodynamic.pro"
RADII_M = (0.75, 1.0, 1.5)
REFERENCE_Z1_OHM_PER_KM = {
    "flat": complex(0.21002909734968556, 0.16700153433050635),
    "trefoil": complex(0.20864780086005116, 0.14982441795290616),
}
CATALOGUE_URL = (
    "https://latam.prysmian.com/sites/latam.prysmian.com/files/media/"
    "documents/MV_003_02_PT_Voltalene_XLPE_90.pdf"
)


@dataclass(frozen=True)
class YCase:
    formation: str
    outer_radius_m: float

    @property
    def radius_key(self) -> str:
        return f"radius_{self.outer_radius_m:.2f}".replace(".", "p")

    @property
    def result_dir(self) -> Path:
        return Y_GETDP_DIR / self.formation / self.radius_key

    @property
    def full_fields(self) -> bool:
        return abs(self.outer_radius_m - 1.0) <= 1.0e-12


def _mesh_path(formation: str, outer_radius_m: float) -> Path:
    if abs(outer_radius_m - 1.0) <= 1.0e-12:
        return MESH_DIR / f"{formation}_formation.msh"
    suffix = "domain_small" if outer_radius_m < 1.0 else "domain_large"
    return (
        MESH_DIR
        / "getdp_sensitivity"
        / f"{formation}_{suffix}.msh"
    )


def _run_process(
    command: list[str],
    *,
    cwd: Path,
    log_path: Path,
    timeout_s: int = 600,
) -> float:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    completed = subprocess.run(
        command,
        cwd=str(cwd),
        check=False,
        capture_output=True,
        text=True,
        timeout=timeout_s,
    )
    elapsed_s = time.perf_counter() - started
    log_path.write_text(
        (
            f"COMMAND: {' '.join(command)}\n"
            f"EXIT_CODE: {completed.returncode}\n"
            f"ELAPSED_S: {elapsed_s:.6f}\n\n"
            f"STDOUT\n{completed.stdout}\n\n"
            f"STDERR\n{completed.stderr}\n"
        ),
        encoding="utf-8",
    )
    if completed.returncode != 0:
        raise RuntimeError(
            f"command failed with exit code {completed.returncode}; "
            f"see {log_path}"
        )
    return elapsed_s


def _required_files(case: YCase) -> list[Path]:
    files = []
    for phase in PHASES:
        files.extend(
            [
                case.result_dir / f"voltage_{phase}.txt",
                case.result_dir / f"current_{phase}.txt",
                case.result_dir / f"current_screen_{phase}.txt",
            ]
        )
    files.extend(
        [
            case.result_dir / "losses_conductors.txt",
            case.result_dir / "losses_screens.txt",
        ]
    )
    if case.full_fields:
        files.append(case.result_dir / "e.pos")
    return files


def _run_case(case: YCase, *, reuse_existing: bool) -> float:
    mesh_path = _mesh_path(case.formation, case.outer_radius_m)
    if not mesh_path.exists():
        raise FileNotFoundError(mesh_path)
    case.result_dir.mkdir(parents=True, exist_ok=True)
    if reuse_existing and all(path.exists() for path in _required_files(case)):
        return 0.0

    output_path = case.result_dir.resolve().as_posix() + "/"
    post_operation = "CableResults" if case.full_fields else "CableScalars"
    command = [
        str(GETDP_EXE),
        str(GETDP_PRO),
        "-msh",
        str(mesh_path.resolve()),
        "-solve",
        "CableMagnetodynamic",
        "-pos",
        post_operation,
        "-setnumber",
        "YCircuitMode",
        "1",
        "-setnumber",
        "Freq",
        "60",
        "-setnumber",
        "Temperature",
        "20",
        "-setnumber",
        "IAReal",
        "1",
        "-setnumber",
        "IAImag",
        "0",
        "-setnumber",
        "IBReal",
        "-0.5",
        "-setnumber",
        "IBImag",
        "-0.8660254037844386",
        "-setstring",
        "outputPath",
        output_path,
        "-name",
        output_path + "result",
        "-v",
        "3",
    ]
    return _run_process(
        command,
        cwd=ROOT,
        log_path=case.result_dir / "getdp.log",
    )


def _phase_centres(
    formation: str,
) -> dict[str, tuple[float, float]]:
    if formation == "flat":
        return {
            "A": (-0.040, 0.0),
            "B": (0.0, 0.0),
            "C": (0.040, 0.0),
        }
    triangle_height = sqrt(3.0) * 0.040 / 2.0
    return {
        "A": (-0.020, -triangle_height / 3.0),
        "B": (0.020, -triangle_height / 3.0),
        "C": (0.0, 2.0 * triangle_height / 3.0),
    }


def _angle_deg(value: complex) -> float:
    return float(cmath.phase(value) * 180.0 / pi)


def _wrapped_angle_error_deg(actual: complex, expected: complex) -> float:
    difference = _angle_deg(actual) - _angle_deg(expected)
    return float((difference + 180.0) % 360.0 - 180.0)


def _format_complex(value: complex, decimals: int = 9) -> str:
    sign = "+" if value.imag >= 0.0 else "-"
    return (
        f"{value.real:.{decimals}f} {sign} "
        f"j{abs(value.imag):.{decimals}f}"
    )


def _case_rows(
    case: YCase,
    *,
    solve_time_s: float,
) -> tuple[
    list[dict[str, Any]],
    list[dict[str, Any]],
    dict[str, Any],
    list[dict[str, Any]],
]:
    result = read_getdp_case(case.result_dir)
    currents = result.phase_currents_a
    gradients = result.phase_voltage_gradients_v_per_m
    current_sequences = sequence_components(currents)
    gradient_sequences = sequence_components(gradients)
    z1_ohm_per_km = (
        gradient_sequences["1"] / current_sequences["1"] * 1000.0
    )
    operational = {
        phase: value * 1000.0
        for phase, value in operational_impedances(
            gradients,
            currents,
        ).items()
    }

    current_rows = []
    operational_rows = []
    for phase in PHASES:
        current = currents[phase]
        current_rows.append(
            {
                "formation": case.formation,
                "outer_radius_m": case.outer_radius_m,
                "phase": phase,
                "current_real_a": current.real,
                "current_imag_a": current.imag,
                "current_magnitude_a": abs(current),
                "current_angle_deg": _angle_deg(current),
            }
        )
        impedance = operational[phase]
        gradient = gradients[phase]
        operational_rows.append(
            {
                "formation": case.formation,
                "outer_radius_m": case.outer_radius_m,
                "phase": phase,
                "gradient_real_v_per_m": gradient.real,
                "gradient_imag_v_per_m": gradient.imag,
                "resistance_ohm_per_km": impedance.real,
                "reactance_ohm_per_km": impedance.imag,
                "magnitude_ohm_per_km": abs(impedance),
                "angle_deg": _angle_deg(impedance),
            }
        )

    expected_c = floating_star_expected_current(
        currents["A"],
        currents["B"],
    )
    kcl_residual = sum(currents.values())
    magnitude_error_percent = (
        abs(abs(currents["C"]) - abs(expected_c))
        / max(abs(expected_c), 1.0e-15)
        * 100.0
    )
    angle_error_deg = abs(
        _wrapped_angle_error_deg(currents["C"], expected_c)
    )
    i1_magnitude = max(abs(current_sequences["1"]), 1.0e-15)
    sequence_row = {
        "formation": case.formation,
        "outer_radius_m": case.outer_radius_m,
        "solve_time_s": solve_time_s,
        "kcl_residual_real_a": kcl_residual.real,
        "kcl_residual_imag_a": kcl_residual.imag,
        "kcl_residual_magnitude_a": abs(kcl_residual),
        "phase_c_expected_real_a": expected_c.real,
        "phase_c_expected_imag_a": expected_c.imag,
        "phase_c_magnitude_error_percent": magnitude_error_percent,
        "phase_c_angle_error_deg": angle_error_deg,
        "i0_real_a": current_sequences["0"].real,
        "i0_imag_a": current_sequences["0"].imag,
        "i0_over_i1_percent": (
            abs(current_sequences["0"]) / i1_magnitude * 100.0
        ),
        "i1_real_a": current_sequences["1"].real,
        "i1_imag_a": current_sequences["1"].imag,
        "i1_magnitude_a": abs(current_sequences["1"]),
        "i2_real_a": current_sequences["2"].real,
        "i2_imag_a": current_sequences["2"].imag,
        "i2_over_i1_percent": (
            abs(current_sequences["2"]) / i1_magnitude * 100.0
        ),
        "g0_real_v_per_m": gradient_sequences["0"].real,
        "g0_imag_v_per_m": gradient_sequences["0"].imag,
        "g1_real_v_per_m": gradient_sequences["1"].real,
        "g1_imag_v_per_m": gradient_sequences["1"].imag,
        "g2_real_v_per_m": gradient_sequences["2"].real,
        "g2_imag_v_per_m": gradient_sequences["2"].imag,
        "z1_resistance_ohm_per_km": z1_ohm_per_km.real,
        "z1_reactance_ohm_per_km": z1_ohm_per_km.imag,
        "z1_magnitude_ohm_per_km": abs(z1_ohm_per_km),
        "z1_angle_deg": _angle_deg(z1_ohm_per_km),
    }

    reference_z1 = REFERENCE_Z1_OHM_PER_KM[case.formation]
    z1_error = complex_relative_error_percent(
        z1_ohm_per_km,
        reference_z1,
    )
    validation_rows = [
        {
            "formation": case.formation,
            "outer_radius_m": case.outer_radius_m,
            "metric": "kcl_residual_magnitude_a",
            "value": abs(kcl_residual),
            "limit": 1.0e-6,
            "passed": abs(kcl_residual) < 1.0e-6,
        },
        {
            "formation": case.formation,
            "outer_radius_m": case.outer_radius_m,
            "metric": "phase_c_magnitude_error_percent",
            "value": magnitude_error_percent,
            "limit": 0.1,
            "passed": magnitude_error_percent < 0.1,
        },
        {
            "formation": case.formation,
            "outer_radius_m": case.outer_radius_m,
            "metric": "phase_c_angle_error_deg",
            "value": angle_error_deg,
            "limit": 0.1,
            "passed": angle_error_deg < 0.1,
        },
        {
            "formation": case.formation,
            "outer_radius_m": case.outer_radius_m,
            "metric": "i0_over_i1_percent",
            "value": sequence_row["i0_over_i1_percent"],
            "limit": 0.1,
            "passed": sequence_row["i0_over_i1_percent"] < 0.1,
        },
        {
            "formation": case.formation,
            "outer_radius_m": case.outer_radius_m,
            "metric": "i2_over_i1_percent",
            "value": sequence_row["i2_over_i1_percent"],
            "limit": 0.1,
            "passed": sequence_row["i2_over_i1_percent"] < 0.1,
        },
        {
            "formation": case.formation,
            "outer_radius_m": case.outer_radius_m,
            "metric": "z1_reference_error_percent",
            "value": z1_error,
            "limit": 0.1,
            "passed": z1_error < 0.1,
        },
    ]
    return current_rows, operational_rows, sequence_row, validation_rows


def _electric_field_rows(
    formation: str,
    result_dir: Path,
    operational_frame: pd.DataFrame,
) -> tuple[list[dict[str, Any]], np.ndarray, np.ndarray]:
    coordinates, vectors = load_getdp_vector_view_complex(
        result_dir / "e.pos"
    )
    summaries = summarize_phase_electric_field(
        coordinates,
        vectors,
        _phase_centres(formation),
        conductor_radius_m=0.00701,
    )
    rows = []
    selected_operational = operational_frame[
        (operational_frame["formation"] == formation)
        & (operational_frame["outer_radius_m"] == 1.0)
    ]
    currents = read_getdp_case(result_dir).phase_currents_a
    for phase in PHASES:
        summary = summaries[phase]
        average = summary.average_ez_v_per_m
        current = currents[phase]
        local_average_impedance = average / current * 1000.0
        gradient_row = selected_operational[
            selected_operational["phase"] == phase
        ].iloc[0]
        gradient = complex(
            gradient_row["gradient_real_v_per_m"],
            gradient_row["gradient_imag_v_per_m"],
        )
        rows.append(
            {
                "formation": formation,
                "phase": phase,
                "average_ez_real_v_per_m": average.real,
                "average_ez_imag_v_per_m": average.imag,
                "average_ez_magnitude_v_per_m": abs(average),
                "average_ez_angle_deg": _angle_deg(average),
                "area_weighted_ez_magnitude_v_per_m": (
                    summary.area_weighted_magnitude_v_per_m
                ),
                "minimum_ez_magnitude_v_per_m": (
                    summary.minimum_magnitude_v_per_m
                ),
                "maximum_ez_magnitude_v_per_m": (
                    summary.maximum_magnitude_v_per_m
                ),
                "conductor_area_m2": summary.conductor_area_m2,
                "element_count": summary.element_count,
                "local_average_resistance_ohm_per_km": (
                    local_average_impedance.real
                ),
                "local_average_reactance_ohm_per_km": (
                    local_average_impedance.imag
                ),
                "terminal_gradient_real_v_per_m": gradient.real,
                "terminal_gradient_imag_v_per_m": gradient.imag,
                "terminal_gradient_magnitude_v_per_m": abs(gradient),
                "average_ez_vs_gradient_percent": (
                    abs(average - gradient)
                    / max(abs(gradient), 1.0e-15)
                    * 100.0
                ),
            }
        )
    return rows, coordinates, vectors


def _plot_electric_field(
    formation: str,
    coordinates: np.ndarray,
    vectors: np.ndarray,
    output_path: Path,
) -> None:
    centres = _phase_centres(formation)
    masks = phase_element_masks(
        coordinates,
        centres,
        conductor_radius_m=0.00701,
    )
    triangle_ez = np.mean(vectors[:, :, 2], axis=1)
    magnitudes = np.abs(triangle_ez)
    angles = np.angle(triangle_ez, deg=True)
    magnitude_min = float(np.min(magnitudes))
    magnitude_max = float(np.max(magnitudes))

    figure, axes = plt.subplots(
        2,
        3,
        figsize=(12.0, 7.2),
        constrained_layout=True,
    )
    magnitude_collection = None
    angle_collection = None
    for column, phase in enumerate(PHASES):
        mask = masks[phase]
        polygons = coordinates[mask] * 1000.0
        magnitude_collection = PolyCollection(
            polygons,
            array=magnitudes[mask],
            cmap="viridis",
            norm=Normalize(vmin=magnitude_min, vmax=magnitude_max),
            edgecolors="none",
        )
        angle_collection = PolyCollection(
            polygons,
            array=angles[mask],
            cmap="twilight",
            norm=Normalize(vmin=-180.0, vmax=180.0),
            edgecolors="none",
        )
        axes[0, column].add_collection(magnitude_collection)
        axes[1, column].add_collection(angle_collection)
        centre_mm = np.asarray(centres[phase]) * 1000.0
        for row in range(2):
            axes[row, column].set_xlim(
                centre_mm[0] - 7.5,
                centre_mm[0] + 7.5,
            )
            axes[row, column].set_ylim(
                centre_mm[1] - 7.5,
                centre_mm[1] + 7.5,
            )
            axes[row, column].set_aspect("equal")
            axes[row, column].set_xlabel("x (mm)")
            axes[row, column].set_ylabel("y (mm)")
        axes[0, column].set_title(f"Fase {phase}: modulo Ez")
        axes[1, column].set_title(f"Fase {phase}: angulo Ez")

    formation_label = "plana" if formation == "flat" else "trifolio"
    figure.suptitle(
        f"Campo eletrico longitudinal - formacao {formation_label}"
    )
    if magnitude_collection is not None:
        magnitude_colorbar = figure.colorbar(
            magnitude_collection,
            ax=axes[0, :].tolist(),
            shrink=0.88,
        )
        magnitude_colorbar.set_label("|Ez| (V/m)")
    if angle_collection is not None:
        angle_colorbar = figure.colorbar(
            angle_collection,
            ax=axes[1, :].tolist(),
            shrink=0.88,
        )
        angle_colorbar.set_label("angulo Ez (graus)")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(output_path, dpi=300)
    plt.close(figure)


def _plot_heatmap(
    nominal_operational: pd.DataFrame,
    *,
    value_column: str,
    title: str,
    output_path: Path,
) -> None:
    matrix = np.zeros((2, 3), dtype=float)
    for row, formation in enumerate(("flat", "trefoil")):
        selected = nominal_operational[
            nominal_operational["formation"] == formation
        ]
        for column, phase in enumerate(PHASES):
            matrix[row, column] = float(
                selected[selected["phase"] == phase][
                    value_column
                ].iloc[0]
            )

    figure, axes = plt.subplots(
        figsize=(7.5, 3.8),
        constrained_layout=True,
    )
    image = axes.imshow(matrix, cmap="viridis")
    axes.set_xticks(range(3), PHASES)
    axes.set_yticks(range(2), ["Plana", "Trifolio"])
    axes.set_xlabel("Fase")
    axes.set_ylabel("Formacao")
    axes.set_title(title)
    minimum = float(np.min(matrix))
    maximum = float(np.max(matrix))
    span = max(maximum - minimum, 1.0e-15)
    for row in range(2):
        for column in range(3):
            normalized = (matrix[row, column] - minimum) / span
            color = "white" if normalized < 0.45 else "black"
            axes.text(
                column,
                row,
                f"{matrix[row, column]:.6f}",
                ha="center",
                va="center",
                color=color,
            )
    colorbar = figure.colorbar(image, ax=axes)
    colorbar.set_label("ohm/km")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(output_path, dpi=300)
    plt.close(figure)


def _plot_z1(
    sequence_frame: pd.DataFrame,
    output_path: Path,
) -> None:
    nominal = sequence_frame[sequence_frame["outer_radius_m"] == 1.0]
    resistance = [
        float(
            nominal[nominal["formation"] == formation][
                "z1_resistance_ohm_per_km"
            ].iloc[0]
        )
        for formation in ("flat", "trefoil")
    ]
    reactance = [
        float(
            nominal[nominal["formation"] == formation][
                "z1_reactance_ohm_per_km"
            ].iloc[0]
        )
        for formation in ("flat", "trefoil")
    ]
    positions = np.arange(2)
    width = 0.34
    figure, axes = plt.subplots(
        figsize=(7.0, 4.2),
        constrained_layout=True,
    )
    axes.bar(
        positions - width / 2.0,
        resistance,
        width,
        label="R1",
        color="#c62828",
    )
    axes.bar(
        positions + width / 2.0,
        reactance,
        width,
        label="X1",
        color="#1565c0",
    )
    axes.set_xticks(positions, ["Plana", "Trifolio"])
    axes.set_ylabel("ohm/km")
    axes.set_title("Impedancia de sequencia positiva")
    axes.legend()
    axes.grid(True, axis="y", color="#eceff1")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(output_path, dpi=300)
    plt.close(figure)


def _write_report(
    currents: pd.DataFrame,
    operational: pd.DataFrame,
    sequence: pd.DataFrame,
    electric_field: pd.DataFrame,
    validation: pd.DataFrame,
    output_path: Path,
) -> None:
    nominal_currents = currents[currents["outer_radius_m"] == 1.0][
        [
            "formation",
            "phase",
            "current_real_a",
            "current_imag_a",
            "current_magnitude_a",
            "current_angle_deg",
        ]
    ].copy()
    nominal_currents.columns = [
        "Formacao",
        "Fase",
        "Re(I) A",
        "Im(I) A",
        "Modulo I (A)",
        "Angulo (graus)",
    ]

    nominal_operational = operational[
        operational["outer_radius_m"] == 1.0
    ][
        [
            "formation",
            "phase",
            "resistance_ohm_per_km",
            "reactance_ohm_per_km",
            "magnitude_ohm_per_km",
            "angle_deg",
        ]
    ].copy()
    nominal_operational.columns = [
        "Formacao",
        "Fase",
        "Rop (ohm/km)",
        "Xop (ohm/km)",
        "Modulo Zop (ohm/km)",
        "Angulo (graus)",
    ]

    nominal_sequence = sequence[sequence["outer_radius_m"] == 1.0][
        [
            "formation",
            "kcl_residual_magnitude_a",
            "i0_over_i1_percent",
            "i2_over_i1_percent",
            "z1_resistance_ohm_per_km",
            "z1_reactance_ohm_per_km",
            "z1_magnitude_ohm_per_km",
        ]
    ].copy()
    nominal_sequence.columns = [
        "Formacao",
        "Residuo KCL (A)",
        "I0/I1 (%)",
        "I2/I1 (%)",
        "R1 (ohm/km)",
        "X1 (ohm/km)",
        "Modulo Z1 (ohm/km)",
    ]

    sequence_phasor_rows = []
    for _, row in sequence[
        sequence["outer_radius_m"] == 1.0
    ].iterrows():
        for component in ("0", "1", "2"):
            current = complex(
                row[f"i{component}_real_a"],
                row[f"i{component}_imag_a"],
            )
            gradient = complex(
                row[f"g{component}_real_v_per_m"],
                row[f"g{component}_imag_v_per_m"],
            )
            sequence_phasor_rows.append(
                {
                    "Formacao": row["formation"],
                    "Sequencia": component,
                    "Corrente (A)": _format_complex(current, 12),
                    "Gradiente (V/m)": _format_complex(
                        gradient,
                        12,
                    ),
                    "Modulo I (A)": abs(current),
                    "Modulo G (V/m)": abs(gradient),
                }
            )
    sequence_phasor_view = pd.DataFrame(sequence_phasor_rows)

    field_view = electric_field[
        [
            "formation",
            "phase",
            "average_ez_real_v_per_m",
            "average_ez_imag_v_per_m",
            "average_ez_magnitude_v_per_m",
            "local_average_resistance_ohm_per_km",
            "terminal_gradient_magnitude_v_per_m",
            "average_ez_vs_gradient_percent",
        ]
    ].copy()
    field_view.columns = [
        "Formacao",
        "Fase",
        "Re(Ez medio) V/m",
        "Im(Ez medio) V/m",
        "Modulo Ez medio (V/m)",
        "Re de Ezmedio/I (ohm/km)",
        "Modulo gradiente terminal (V/m)",
        "Diferenca Ez vs G (%)",
    ]

    domain_view = sequence[
        [
            "formation",
            "outer_radius_m",
            "z1_resistance_ohm_per_km",
            "z1_reactance_ohm_per_km",
            "z1_magnitude_ohm_per_km",
        ]
    ].copy()
    domain_view.columns = [
        "Formacao",
        "Raio externo (m)",
        "R1 (ohm/km)",
        "X1 (ohm/km)",
        "Modulo Z1 (ohm/km)",
    ]

    validation_view = validation[
        [
            "formation",
            "outer_radius_m",
            "metric",
            "value",
            "limit",
            "passed",
        ]
    ].copy()
    validation_view.columns = [
        "Formacao",
        "Raio (m)",
        "Metrica",
        "Valor",
        "Limite",
        "Passou",
    ]
    validation_view["Passou"] = validation_view["Passou"].map(
        lambda value: "sim" if bool(value) else "nao"
    )

    flat_nominal = sequence[
        (sequence["formation"] == "flat")
        & (sequence["outer_radius_m"] == 1.0)
    ].iloc[0]
    trefoil_nominal = sequence[
        (sequence["formation"] == "trefoil")
        & (sequence["outer_radius_m"] == 1.0)
    ].iloc[0]
    phase_c = nominal_currents[
        nominal_currents["Fase"] == "C"
    ].iloc[0]

    report = f"""# Ligacao Y flutuante e sequencia positiva

## Configuracao

Foram simulados os mesmos cabos Prysmian Voltalene 20/35 kV, 1x150 mm2 Al,
nas formacoes plana e trifolio, a 60 Hz e 20 C. As blindagens permanecem
aterradas nas duas extremidades. A malha usa alvo de 0,10 mm nos metais e
1,0 mm nas demais camadas.

Fonte: [catalogo oficial Prysmian]({CATALOGUE_URL}).

No terminal receptor, os tres condutores foram ligados a um no estrela
flutuante. Duas fontes ideais impuseram:

- `IA = 1 angulo 0 graus A`;
- `IB = 1 angulo -120 graus A`.

A corrente de C nao foi prescrita. Um ramo de retorno de tensao nula fecha o
circuito no terminal emissor, e a equacao de rede do GetDP calcula `IC`.

## Correntes calculadas

{nominal_currents.round(12).to_markdown(index=False)}

A fase C resultou em modulo `{phase_c['Modulo I (A)']:.12f} A` e angulo
`{phase_c['Angulo (graus)']:.12f} graus`, conforme a KCL do no flutuante.

## Componentes simetricas

{nominal_sequence.round(12).to_markdown(index=False)}

Fasores de corrente e gradiente:

{sequence_phasor_view.round(12).to_markdown(index=False)}

O valor correto de sequencia positiva e unico e foi calculado por
`Z1 = G1/I1`. Para a formacao plana:
`Z1 = {flat_nominal['z1_resistance_ohm_per_km']:.9f} +
j{flat_nominal['z1_reactance_ohm_per_km']:.9f} ohm/km`.
Para o trifolio:
`Z1 = {trefoil_nominal['z1_resistance_ohm_per_km']:.9f} +
j{trefoil_nominal['z1_reactance_ohm_per_km']:.9f} ohm/km`.

## Impedancias operacionais

{nominal_operational.round(9).to_markdown(index=False)}

Os valores `Gk/Ik` sao impedancias operacionais. Eles combinam termos proprios
e mutuos e nao representam tres impedancias de sequencia positiva. Na
formacao plana, a geometria nao e ciclicamente simetrica e os tres valores
operacionais podem ser diferentes. No trifolio, eles praticamente coincidem.

## Campo eletrico longitudinal

{field_view.round(9).to_markdown(index=False)}

O mapa `Ez(x,y)` e um campo local na secao transversal. Sua media complexa
esta relacionada a `I/(sigma A)` e, portanto, reproduz principalmente a
parcela resistiva interna. O gradiente terminal `Gk=-Uk` inclui tambem a fem
indutiva associada ao potencial vetor. Por isso, a impedancia serie deve ser
calculada com `Gk/Ik`, e nao dividindo pontualmente `Ez` pela corrente total.

Como o modelo e 2D e invariante em z, o gradiente e constante ao longo de um
trecho uniforme. A queda em um comprimento L e obtida por `DeltaVk=Gk L`.

## Sensibilidade ao dominio

{domain_view.round(9).to_markdown(index=False)}

O modo positivo permanece pouco sensivel a fronteira `Az=0`. O modelo nao
possui solo ou retorno explicito pela terra; portanto, componentes de modo
comum e sequencia zero nao devem ser usadas em estudos de aterramento.

## Validacao

{validation_view.round(12).to_markdown(index=False)}

## Arquivos e reproducao

Execute:

`python scripts/run_getdp_y_sequence_study.py`

Para reutilizar as solucoes:

`python scripts/run_getdp_y_sequence_study.py --reuse-existing`
"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(report, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Run the floating-Y positive-sequence Gmsh/GetDP study."
        )
    )
    parser.add_argument(
        "--reuse-existing",
        action="store_true",
        help="Reuse completed GetDP outputs.",
    )
    args = parser.parse_args()

    current_rows = []
    operational_rows = []
    sequence_rows = []
    validation_rows = []

    for formation in ("flat", "trefoil"):
        for outer_radius_m in RADII_M:
            case = YCase(formation, outer_radius_m)
            print(
                f"Running {formation}, R={outer_radius_m:.2f} m, "
                "floating Y"
            )
            solve_time_s = _run_case(
                case,
                reuse_existing=args.reuse_existing,
            )
            currents, operational, sequence, validation = _case_rows(
                case,
                solve_time_s=solve_time_s,
            )
            current_rows.extend(currents)
            operational_rows.extend(operational)
            sequence_rows.append(sequence)
            validation_rows.extend(validation)

    current_frame = pd.DataFrame(current_rows)
    operational_frame = pd.DataFrame(operational_rows)
    sequence_frame = pd.DataFrame(sequence_rows)
    validation_frame = pd.DataFrame(validation_rows)

    field_rows = []
    field_data = {}
    for formation in ("flat", "trefoil"):
        nominal_case = YCase(formation, 1.0)
        rows, coordinates, vectors = _electric_field_rows(
            formation,
            nominal_case.result_dir,
            operational_frame,
        )
        field_rows.extend(rows)
        field_data[formation] = (coordinates, vectors)
    field_frame = pd.DataFrame(field_rows)

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    current_frame.to_csv(
        DATA_DIR / "getdp_y_phase_currents.csv",
        index=False,
    )
    field_frame.to_csv(
        DATA_DIR / "getdp_y_electric_field_summary.csv",
        index=False,
    )
    operational_frame.to_csv(
        DATA_DIR / "getdp_y_operational_impedances.csv",
        index=False,
    )
    sequence_frame.to_csv(
        DATA_DIR / "getdp_y_sequence_results.csv",
        index=False,
    )
    validation_frame.to_csv(
        DATA_DIR / "getdp_y_validation.csv",
        index=False,
    )

    for formation in ("flat", "trefoil"):
        coordinates, vectors = field_data[formation]
        _plot_electric_field(
            formation,
            coordinates,
            vectors,
            FIGURE_DIR / f"getdp_y_electric_field_{formation}.png",
        )

    nominal_operational = operational_frame[
        operational_frame["outer_radius_m"] == 1.0
    ]
    _plot_heatmap(
        nominal_operational,
        value_column="resistance_ohm_per_km",
        title="Resistencia operacional por fase",
        output_path=FIGURE_DIR / "getdp_y_resistance_heatmap.png",
    )
    _plot_heatmap(
        nominal_operational,
        value_column="reactance_ohm_per_km",
        title="Reatancia operacional por fase",
        output_path=FIGURE_DIR / "getdp_y_reactance_heatmap.png",
    )
    _plot_heatmap(
        nominal_operational,
        value_column="magnitude_ohm_per_km",
        title="Modulo da impedancia operacional por fase",
        output_path=(
            FIGURE_DIR / "getdp_y_impedance_magnitude_heatmap.png"
        ),
    )
    _plot_z1(
        sequence_frame,
        FIGURE_DIR / "getdp_y_z1_comparison.png",
    )
    _write_report(
        current_frame,
        operational_frame,
        sequence_frame,
        field_frame,
        validation_frame,
        REPORT_DIR / "y_connected_positive_sequence_report.md",
    )

    passed = bool(validation_frame["passed"].all())
    print(
        "Maximum KCL residual: "
        f"{sequence_frame['kcl_residual_magnitude_a'].max():.3e} A"
    )
    print(
        "Report: "
        f"{REPORT_DIR / 'y_connected_positive_sequence_report.md'}"
    )
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
