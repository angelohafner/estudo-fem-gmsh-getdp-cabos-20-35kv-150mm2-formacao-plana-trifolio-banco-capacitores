from __future__ import annotations

import argparse
import cmath
from dataclasses import dataclass
import json
from math import pi, sqrt
from pathlib import Path
import shutil
import subprocess
import sys
import time
from typing import Any

import gmsh
import matplotlib

matplotlib.use("Agg")

from matplotlib.collections import PolyCollection
from matplotlib.colors import LogNorm
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from cable_fem.getdp_study import (  # noqa: E402
    PHASES,
    calculate_voltage_drop,
    read_getdp_case,
)
from cable_fem.mesh import load_mesh  # noqa: E402


MODELS_DIR = ROOT / "models"
OUTPUTS_DIR = ROOT / "outputs"
MESH_DIR = OUTPUTS_DIR / "mesh"
GETDP_DIR = OUTPUTS_DIR / "getdp"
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
CATALOGUE_URL = (
    "https://latam.prysmian.com/sites/latam.prysmian.com/files/media/"
    "documents/MV_003_02_PT_Voltalene_XLPE_90.pdf"
)
FREQUENCY_HZ = 60.0
TEMPERATURE_C = 90.0
METAL_MESH_M = 0.10e-3
CABLE_LAYER_MESH_M = 0.25e-3
NEAR_CABLE_MESH_M = 0.50e-3


@dataclass(frozen=True)
class CaseDefinition:
    formation: str
    case_name: str
    h_metal_m: float
    outer_radius_m: float
    full_fields: bool

    @property
    def key(self) -> str:
        return f"{self.formation}_{self.case_name}"

    @property
    def geo_path(self) -> Path:
        return MODELS_DIR / f"{self.formation}_formation.geo"

    @property
    def mesh_path(self) -> Path:
        if self.case_name == "nominal":
            return MESH_DIR / f"{self.formation}_formation.msh"
        return (
            MESH_DIR
            / "getdp_sensitivity"
            / f"{self.formation}_{self.case_name}.msh"
        )

    @property
    def result_dir(self) -> Path:
        return GETDP_DIR / self.key


def _gmsh_command() -> list[str]:
    executable = shutil.which("gmsh")
    if executable is None:
        raise FileNotFoundError("gmsh was not found in PATH")
    executable_path = Path(executable)
    python_launcher = executable_path.with_suffix("")
    if executable_path.suffix.lower() == ".bat" and python_launcher.exists():
        return [sys.executable, str(python_launcher)]
    return [str(executable_path)]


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
    log_text = (
        f"COMMAND: {' '.join(command)}\n"
        f"EXIT_CODE: {completed.returncode}\n"
        f"ELAPSED_S: {elapsed_s:.6f}\n\n"
        f"STDOUT\n{completed.stdout}\n\nSTDERR\n{completed.stderr}\n"
    )
    log_path.write_text(log_text, encoding="utf-8")
    if completed.returncode != 0:
        raise RuntimeError(
            f"command failed with exit code {completed.returncode}; "
            f"see {log_path}"
        )
    return elapsed_s


def _result_files_exist(case: CaseDefinition) -> bool:
    required = [
        case.mesh_path,
        case.result_dir / "voltage_A.txt",
        case.result_dir / "voltage_B.txt",
        case.result_dir / "voltage_C.txt",
        case.result_dir / "voltage_screen_A.txt",
        case.result_dir / "voltage_screen_B.txt",
        case.result_dir / "voltage_screen_C.txt",
        case.result_dir / "current_screen_A.txt",
        case.result_dir / "current_screen_B.txt",
        case.result_dir / "current_screen_C.txt",
        case.result_dir / "losses_conductors.txt",
        case.result_dir / "losses_screens.txt",
    ]
    if case.full_fields:
        required.extend(
            [
                case.result_dir / "b.pos",
                case.result_dir / "j.pos",
            ]
        )
    return all(path.exists() for path in required)


def _run_case(
    case: CaseDefinition,
    *,
    reuse_existing: bool,
) -> tuple[float, float]:
    case.result_dir.mkdir(parents=True, exist_ok=True)
    case.mesh_path.parent.mkdir(parents=True, exist_ok=True)
    if reuse_existing and _result_files_exist(case):
        return 0.0, 0.0

    gmsh_command = [
        *_gmsh_command(),
        case.geo_path.name,
        "-2",
        "-setnumber",
        "hMetal",
        f"{case.h_metal_m:.12g}",
        "-setnumber",
        "hCable",
        f"{CABLE_LAYER_MESH_M:.12g}",
        "-setnumber",
        "hAirNear",
        f"{NEAR_CABLE_MESH_M:.12g}",
        "-setnumber",
        "outerRadius",
        f"{case.outer_radius_m:.12g}",
        "-format",
        "msh4",
        "-o",
        str(case.mesh_path.resolve()),
    ]
    mesh_time_s = _run_process(
        gmsh_command,
        cwd=MODELS_DIR,
        log_path=case.result_dir / "gmsh.log",
    )

    if not GETDP_EXE.exists():
        raise FileNotFoundError(GETDP_EXE)
    output_path = case.result_dir.resolve().as_posix() + "/"
    post_operation = "CableResults" if case.full_fields else "CableScalars"
    getdp_command = [
        str(GETDP_EXE),
        str(GETDP_PRO),
        "-msh",
        str(case.mesh_path.resolve()),
        "-solve",
        "CableMagnetodynamic",
        "-pos",
        post_operation,
        "-setnumber",
        "Freq",
        f"{FREQUENCY_HZ:.12g}",
        "-setnumber",
        "Temperature",
        f"{TEMPERATURE_C:.12g}",
        "-setnumber",
        "ScreenOpenMode",
        "1",
        "-setstring",
        "outputPath",
        output_path,
        "-name",
        output_path + "result",
        "-v",
        "3",
    ]
    solve_time_s = _run_process(
        getdp_command,
        cwd=ROOT,
        log_path=case.result_dir / "getdp.log",
    )
    return mesh_time_s, solve_time_s


def _mesh_statistics(mesh_path: Path) -> dict[str, float | int]:
    mesh = load_mesh(mesh_path)
    points = mesh.nodes_xy[mesh.triangles]
    edges = np.stack(
        [
            np.linalg.norm(points[:, 1] - points[:, 0], axis=1),
            np.linalg.norm(points[:, 2] - points[:, 1], axis=1),
            np.linalg.norm(points[:, 0] - points[:, 2], axis=1),
        ],
        axis=1,
    )
    longest_edge = np.max(edges, axis=1)
    edge_1 = points[:, 1] - points[:, 0]
    edge_2 = points[:, 2] - points[:, 0]
    areas = 0.5 * np.abs(
        edge_1[:, 0] * edge_2[:, 1]
        - edge_1[:, 1] * edge_2[:, 0]
    )
    perimeters = np.sum(edges, axis=1)
    inradii = 2.0 * areas / perimeters
    aspect_ratios = longest_edge / (2.0 * sqrt(3.0) * inradii)
    normalized_quality = (
        4.0
        * sqrt(3.0)
        * areas
        / np.sum(edges**2, axis=1)
    )

    def region_edges(prefixes: tuple[str, ...]) -> np.ndarray:
        mask = np.asarray(
            [
                str(name).startswith(prefixes)
                for name in mesh.triangle_region_names
            ],
            dtype=bool,
        )
        return longest_edge[mask]

    conductor_edges = region_edges(("conductor_",))
    screen_edges = region_edges(("screen_",))
    cable_edges = region_edges(("insulation_", "sheath_"))
    air_edges = region_edges(("air",))

    return {
        "nodes": int(mesh.nodes_xy.shape[0]),
        "triangles": int(mesh.triangles.shape[0]),
        "minimum_edge_mm": float(np.min(edges) * 1000.0),
        "maximum_edge_mm": float(np.max(edges) * 1000.0),
        "maximum_aspect_ratio": float(np.max(aspect_ratios)),
        "p95_aspect_ratio": float(np.percentile(aspect_ratios, 95.0)),
        "minimum_normalized_quality": float(np.min(normalized_quality)),
        "conductor_mean_edge_mm": float(
            np.mean(conductor_edges) * 1000.0
        ),
        "conductor_p95_edge_mm": float(
            np.percentile(conductor_edges, 95.0) * 1000.0
        ),
        "screen_mean_edge_mm": float(np.mean(screen_edges) * 1000.0),
        "screen_p95_edge_mm": float(
            np.percentile(screen_edges, 95.0) * 1000.0
        ),
        "cable_layers_mean_edge_mm": float(
            np.mean(cable_edges) * 1000.0
        ),
        "cable_layers_p95_edge_mm": float(
            np.percentile(cable_edges, 95.0) * 1000.0
        ),
        "air_mean_edge_mm": float(np.mean(air_edges) * 1000.0),
        "air_p95_edge_mm": float(
            np.percentile(air_edges, 95.0) * 1000.0
        ),
    }


def _case_row(
    case: CaseDefinition,
    *,
    mesh_time_s: float,
    solve_time_s: float,
) -> tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, Any]]]:
    phasors = read_getdp_case(case.result_dir)
    impedance = phasors.positive_sequence_impedance_ohm_per_m
    mesh_stats = _mesh_statistics(case.mesh_path)
    row: dict[str, Any] = {
        "formation": case.formation,
        "case_name": case.case_name,
        "h_metal_mm": case.h_metal_m * 1000.0,
        "outer_radius_m": case.outer_radius_m,
        "resistance_ohm_per_km": impedance.real * 1000.0,
        "reactance_ohm_per_km": impedance.imag * 1000.0,
        "impedance_magnitude_ohm_per_km": abs(impedance) * 1000.0,
        "impedance_angle_deg": float(cmath.phase(impedance) * 180.0 / pi),
        "conductor_losses_w_per_m_at_1a": (
            phasors.conductor_losses_w_per_m
        ),
        "screen_losses_w_per_m_at_1a": phasors.screen_losses_w_per_m,
        "maximum_screen_current_ratio": max(
            abs(value) for value in phasors.screen_currents_a.values()
        ),
        "mesh_time_s": mesh_time_s,
        "solve_time_s": solve_time_s,
        **mesh_stats,
    }
    phase_rows: list[dict[str, Any]] = []
    for phase, value in (
        phasors.phase_operational_impedances_ohm_per_m.items()
    ):
        phase_rows.append(
            {
                "formation": case.formation,
                "case_name": case.case_name,
                "phase": phase,
                "resistance_ohm_per_km": value.real * 1000.0,
                "reactance_ohm_per_km": value.imag * 1000.0,
                "impedance_magnitude_ohm_per_km": abs(value) * 1000.0,
            }
        )
    screen_rows: list[dict[str, Any]] = []
    for phase, value in phasors.screen_currents_a.items():
        screen_rows.append(
            {
                "formation": case.formation,
                "case_name": case.case_name,
                "screen": phase,
                "current_real_a_per_1a_phase": value.real,
                "current_imag_a_per_1a_phase": value.imag,
                "current_magnitude_a_per_1a_phase": abs(value),
                "current_angle_deg": float(cmath.phase(value) * 180.0 / pi),
            }
        )
    return row, phase_rows, screen_rows


def _convergence_frame(case_frame: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    for formation in ("flat", "trefoil"):
        selected = case_frame[case_frame["formation"] == formation]
        fine = selected[selected["case_name"] == "mesh_fine"].iloc[0]
        large_domain = selected[
            selected["case_name"] == "domain_large"
        ].iloc[0]
        for case_name in ("mesh_coarse", "nominal", "mesh_fine"):
            item = selected[selected["case_name"] == case_name].iloc[0]
            delta = (
                abs(
                    item["impedance_magnitude_ohm_per_km"]
                    - fine["impedance_magnitude_ohm_per_km"]
                )
                / fine["impedance_magnitude_ohm_per_km"]
                * 100.0
            )
            rows.append(
                {
                    "formation": formation,
                    "study": "mesh",
                    "case_name": case_name,
                    "parameter": f"h_metal_mm={item['h_metal_mm']:.3f}",
                    "nodes": int(item["nodes"]),
                    "triangles": int(item["triangles"]),
                    "resistance_ohm_per_km": (
                        item["resistance_ohm_per_km"]
                    ),
                    "reactance_ohm_per_km": (
                        item["reactance_ohm_per_km"]
                    ),
                    "impedance_magnitude_ohm_per_km": (
                        item["impedance_magnitude_ohm_per_km"]
                    ),
                    "delta_percent": delta,
                    "reference": "mesh_fine",
                }
            )
        for case_name in ("domain_small", "nominal", "domain_large"):
            item = selected[selected["case_name"] == case_name].iloc[0]
            delta = (
                abs(
                    item["impedance_magnitude_ohm_per_km"]
                    - large_domain["impedance_magnitude_ohm_per_km"]
                )
                / large_domain["impedance_magnitude_ohm_per_km"]
                * 100.0
            )
            rows.append(
                {
                    "formation": formation,
                    "study": "outer_domain",
                    "case_name": case_name,
                    "parameter": (
                        f"outer_radius_m={item['outer_radius_m']:.2f}"
                    ),
                    "nodes": int(item["nodes"]),
                    "triangles": int(item["triangles"]),
                    "resistance_ohm_per_km": (
                        item["resistance_ohm_per_km"]
                    ),
                    "reactance_ohm_per_km": (
                        item["reactance_ohm_per_km"]
                    ),
                    "impedance_magnitude_ohm_per_km": (
                        item["impedance_magnitude_ohm_per_km"]
                    ),
                    "delta_percent": delta,
                    "reference": "domain_large",
                }
            )
    return pd.DataFrame(rows)


def _voltage_drop_frame(
    nominal_outputs: dict[str, Path],
) -> pd.DataFrame:
    phasors = {
        formation: read_getdp_case(path)
        for formation, path in nominal_outputs.items()
    }
    rows: list[dict[str, Any]] = []
    for power_factor in (1.0, 0.9, 0.8):
        for current_a in (100.0, 200.0, 300.0):
            results = {
                formation: calculate_voltage_drop(
                    item.phase_voltage_gradients_v_per_m,
                    length_m=150.0,
                    current_a=current_a,
                    power_factor=power_factor,
                    nominal_line_voltage_v=35_000.0,
                )
                for formation, item in phasors.items()
            }
            flat = results["flat"]
            trefoil = results["trefoil"]
            difference = (
                flat.average_line_drop_v - trefoil.average_line_drop_v
            )
            relative_to_flat = (
                difference / flat.average_line_drop_v * 100.0
            )
            relative_to_nominal = difference / 35_000.0 * 100.0
            rows.append(
                {
                    "length_m": 150.0,
                    "current_a": current_a,
                    "power_factor": power_factor,
                    "flat_average_line_drop_v": (
                        flat.average_line_drop_v
                    ),
                    "flat_minimum_line_drop_v": (
                        flat.minimum_line_drop_v
                    ),
                    "flat_maximum_line_drop_v": (
                        flat.maximum_line_drop_v
                    ),
                    "flat_approximate_line_drop_v": (
                        flat.approximate_line_drop_v
                    ),
                    "trefoil_average_line_drop_v": (
                        trefoil.average_line_drop_v
                    ),
                    "trefoil_minimum_line_drop_v": (
                        trefoil.minimum_line_drop_v
                    ),
                    "trefoil_maximum_line_drop_v": (
                        trefoil.maximum_line_drop_v
                    ),
                    "trefoil_approximate_line_drop_v": (
                        trefoil.approximate_line_drop_v
                    ),
                    "difference_flat_minus_trefoil_v": difference,
                    "difference_relative_to_flat_drop_percent": (
                        relative_to_flat
                    ),
                    "difference_relative_to_35kv_percent": (
                        relative_to_nominal
                    ),
                    "flat_drop_v_per_a": (
                        flat.average_line_drop_v / current_a
                    ),
                    "trefoil_drop_v_per_a": (
                        trefoil.average_line_drop_v / current_a
                    ),
                    "negligible_dual_criterion": bool(
                        abs(relative_to_flat) < 1.0
                        and abs(relative_to_nominal) < 0.1
                    ),
                    "flat_drop_ab_v": flat.line_drops_v["AB"],
                    "flat_drop_bc_v": flat.line_drops_v["BC"],
                    "flat_drop_ca_v": flat.line_drops_v["CA"],
                    "trefoil_drop_ab_v": trefoil.line_drops_v["AB"],
                    "trefoil_drop_bc_v": trefoil.line_drops_v["BC"],
                    "trefoil_drop_ca_v": trefoil.line_drops_v["CA"],
                }
            )
    return pd.DataFrame(rows)


def _plot_mesh_detail(
    mesh_path: Path,
    formation: str,
    output_path: Path,
) -> None:
    mesh = load_mesh(mesh_path)
    x_mm = mesh.nodes_xy[:, 0] * 1000.0
    y_mm = mesh.nodes_xy[:, 1] * 1000.0
    triangles = mesh.triangles
    region_codes = np.asarray(
        [
            0
            if str(name) == "air"
            else 1
            if str(name).startswith(("insulation_", "sheath_"))
            else 2
            if str(name).startswith("screen_")
            else 3
            for name in mesh.triangle_region_names
        ]
    )

    figure, axes = plt.subplots(
        1,
        3,
        figsize=(15.0, 4.8),
        constrained_layout=True,
    )
    axes[0].tripcolor(
        x_mm,
        y_mm,
        triangles,
        facecolors=region_codes,
        cmap="viridis",
        shading="flat",
    )
    axes[0].set_title(f"Geometria {formation}")
    axes[0].set_xlim(-70.0, 70.0)
    axes[0].set_ylim(-45.0, 45.0)

    centre_a = (-40.0, 0.0) if formation == "flat" else (
        -20.0,
        -40.0 * sqrt(3.0) / 6.0,
    )
    for axes_index, half_width in ((1, 8.0), (2, 1.4)):
        axes[axes_index].triplot(
            x_mm,
            y_mm,
            triangles,
            color="#263238",
            linewidth=0.18,
        )
        if axes_index == 1:
            axes[axes_index].set_xlim(
                centre_a[0] - half_width,
                centre_a[0] + half_width,
            )
            axes[axes_index].set_ylim(
                centre_a[1] - half_width,
                centre_a[1] + half_width,
            )
            axes[axes_index].set_title("Condutor A: h = 0,10 mm")
        else:
            screen_y = centre_a[1] + 16.8
            axes[axes_index].set_xlim(
                centre_a[0] - half_width,
                centre_a[0] + half_width,
            )
            axes[axes_index].set_ylim(screen_y - 0.8, screen_y + 0.8)
            axes[axes_index].set_title("Blindagem: 0,5 mm / 5 elementos")

    for item in axes:
        item.set_aspect("equal")
        item.set_xlabel("x (mm)")
        item.set_ylabel("y (mm)")
        item.grid(True, color="#eceff1", linewidth=0.5)
    figure.savefig(output_path, dpi=300)
    plt.close(figure)


def _load_getdp_vector_view(
    path: Path,
) -> tuple[np.ndarray, np.ndarray]:
    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.merge(str(path))
        tags = gmsh.view.getTags()
        if len(tags) != 1:
            raise ValueError(f"expected one view in {path}")
        data_types, element_counts, blocks = gmsh.view.getListData(tags[0])
        if data_types != ["VT"] or len(blocks) != 1:
            raise ValueError(f"unsupported GetDP view layout in {path}")
        element_count = int(element_counts[0])
        raw = np.asarray(blocks[0], dtype=np.float64).reshape(
            element_count,
            27,
        )
        coordinates = np.stack(
            [raw[:, 0:3], raw[:, 3:6]],
            axis=2,
        )
        real_values = raw[:, 9:18].reshape(element_count, 3, 3)
        imaginary_values = raw[:, 18:27].reshape(element_count, 3, 3)
        complex_values = real_values + 1j * imaginary_values
        magnitudes = np.mean(
            np.sqrt(np.sum(np.abs(complex_values) ** 2, axis=2)),
            axis=1,
        )
        return coordinates, magnitudes
    finally:
        gmsh.finalize()


def _plot_getdp_field(
    view_path: Path,
    formation: str,
    quantity: str,
    output_path: Path,
) -> None:
    coordinates, values = _load_getdp_vector_view(view_path)
    centroids = np.mean(coordinates, axis=1)
    if formation == "flat":
        mask = (
            (np.abs(centroids[:, 0]) <= 0.12)
            & (np.abs(centroids[:, 1]) <= 0.06)
        )
    else:
        mask = (
            (np.abs(centroids[:, 0]) <= 0.08)
            & (np.abs(centroids[:, 1]) <= 0.07)
        )
    polygons = coordinates[mask] * 1000.0
    selected_values = values[mask]
    positive = selected_values[selected_values > 0.0]
    lower = max(float(np.percentile(positive, 1.0)), 1.0e-15)
    upper = float(np.max(positive))

    collection = PolyCollection(
        polygons,
        array=selected_values,
        cmap="viridis",
        norm=LogNorm(vmin=lower, vmax=upper),
        edgecolors="none",
    )
    figure, axes = plt.subplots(
        figsize=(10.0, 5.2),
        constrained_layout=True,
    )
    axes.add_collection(collection)
    axes.autoscale_view()
    axes.set_aspect("equal")
    axes.set_xlabel("x (mm)")
    axes.set_ylabel("y (mm)")
    axes.set_title(f"{quantity} - formacao {formation} - 1 A RMS")
    colorbar = figure.colorbar(collection, ax=axes)
    colorbar.set_label(quantity)
    figure.savefig(output_path, dpi=300)
    plt.close(figure)


def _plot_impedance(
    nominal: pd.DataFrame,
    output_path: Path,
) -> None:
    labels = ["Plana", "Trifolio"]
    resistance = [
        float(
            nominal[nominal["formation"] == formation][
                "resistance_ohm_per_km"
            ].iloc[0]
        )
        for formation in ("flat", "trefoil")
    ]
    reactance = [
        float(
            nominal[nominal["formation"] == formation][
                "reactance_ohm_per_km"
            ].iloc[0]
        )
        for formation in ("flat", "trefoil")
    ]
    positions = np.arange(2)
    width = 0.35
    figure, axes = plt.subplots(figsize=(7.5, 4.6), constrained_layout=True)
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
    axes.set_xticks(positions, labels)
    axes.set_ylabel("ohm/km")
    axes.set_title("Impedancia positiva a 60 Hz e 90 C")
    axes.legend()
    axes.grid(True, axis="y", color="#eceff1")
    figure.savefig(output_path, dpi=300)
    plt.close(figure)


def _plot_voltage_drop(
    voltage_drop: pd.DataFrame,
    output_path: Path,
) -> None:
    selected = voltage_drop[voltage_drop["current_a"] == 300.0]
    labels = [
        f"fp {value:.1f}"
        for value in selected["power_factor"].tolist()
    ]
    flat = selected["flat_average_line_drop_v"].to_numpy()
    trefoil = selected["trefoil_average_line_drop_v"].to_numpy()
    positions = np.arange(len(labels))
    width = 0.35
    figure, axes = plt.subplots(figsize=(8.0, 4.8), constrained_layout=True)
    axes.bar(
        positions - width / 2.0,
        flat,
        width,
        label="Plana",
        color="#c62828",
    )
    axes.bar(
        positions + width / 2.0,
        trefoil,
        width,
        label="Trifolio",
        color="#1565c0",
    )
    axes.set_xticks(positions, labels)
    axes.set_ylabel("Queda media entre fases (V)")
    axes.set_title("150 m, 300 A, sistema de referencia 35 kV")
    axes.legend()
    axes.grid(True, axis="y", color="#eceff1")
    figure.savefig(output_path, dpi=300)
    plt.close(figure)


def _markdown_table(frame: pd.DataFrame) -> str:
    return frame.to_markdown(index=False)


def _write_report(
    case_frame: pd.DataFrame,
    phase_frame: pd.DataFrame,
    convergence: pd.DataFrame,
    voltage_drop: pd.DataFrame,
    output_path: Path,
) -> None:
    nominal = case_frame[case_frame["case_name"] == "nominal"].copy()
    nominal_view = nominal[
        [
            "formation",
            "resistance_ohm_per_km",
            "reactance_ohm_per_km",
            "impedance_magnitude_ohm_per_km",
            "maximum_screen_current_ratio",
            "nodes",
            "triangles",
        ]
    ].copy()
    nominal_view.columns = [
        "Formacao",
        "R1 (ohm/km)",
        "X1 (ohm/km)",
        "Modulo Z1 (ohm/km)",
        "Maior Iblind/Ifase",
        "Nos",
        "Triangulos",
    ]

    quality_view = nominal[
        [
            "formation",
            "conductor_mean_edge_mm",
            "conductor_p95_edge_mm",
            "screen_mean_edge_mm",
            "screen_p95_edge_mm",
            "cable_layers_mean_edge_mm",
            "cable_layers_p95_edge_mm",
            "p95_aspect_ratio",
            "maximum_aspect_ratio",
        ]
    ].copy()
    quality_view.columns = [
        "Formacao",
        "h cond medio (mm)",
        "h cond p95 (mm)",
        "h blind medio (mm)",
        "h blind p95 (mm)",
        "h camadas medio (mm)",
        "h camadas p95 (mm)",
        "Aspecto p95",
        "Aspecto max",
    ]

    phase_view = phase_frame[
        phase_frame["case_name"] == "nominal"
    ][
        [
            "formation",
            "phase",
            "resistance_ohm_per_km",
            "reactance_ohm_per_km",
            "impedance_magnitude_ohm_per_km",
        ]
    ].copy()
    phase_view.columns = [
        "Formacao",
        "Fase",
        "Rop (ohm/km)",
        "Xop (ohm/km)",
        "Modulo Zop (ohm/km)",
    ]

    convergence_view = convergence[
        [
            "formation",
            "study",
            "parameter",
            "nodes",
            "resistance_ohm_per_km",
            "reactance_ohm_per_km",
            "delta_percent",
            "reference",
        ]
    ].copy()
    convergence_view.columns = [
        "Formacao",
        "Estudo",
        "Parametro",
        "Nos",
        "R1 (ohm/km)",
        "X1 (ohm/km)",
        "Delta modulo Z1 (%)",
        "Referencia",
    ]

    voltage_view = voltage_drop[
        [
            "current_a",
            "power_factor",
            "flat_average_line_drop_v",
            "trefoil_average_line_drop_v",
            "difference_flat_minus_trefoil_v",
            "difference_relative_to_flat_drop_percent",
            "difference_relative_to_35kv_percent",
            "negligible_dual_criterion",
        ]
    ].copy()
    voltage_view.columns = [
        "I (A)",
        "fp",
        "Queda plana (V)",
        "Queda trifolio (V)",
        "Diferenca (V)",
        "Diferenca / queda plana (%)",
        "Diferenca / 35 kV (%)",
        "Criterio duplo",
    ]
    voltage_view["Criterio duplo"] = voltage_view["Criterio duplo"].map(
        lambda value: "sim" if bool(value) else "nao"
    )

    mesh_nominal_delta = float(
        convergence[
            (convergence["case_name"] == "nominal")
            & (convergence["study"] == "mesh")
        ]["delta_percent"].max()
    )
    domain_nominal_delta = float(
        convergence[
            (convergence["case_name"] == "nominal")
            & (convergence["study"] == "outer_domain")
        ]["delta_percent"].max()
    )
    representative = voltage_drop[
        (voltage_drop["current_a"] == 300.0)
        & (voltage_drop["power_factor"] == 0.9)
    ].iloc[0]

    report = f"""# Comparacao entre formacao plana e trifolio

## Resumo

Foram executados dois modelos magnetodinamicos 2D nativos em Gmsh/GetDP para
tres cabos Prysmian Voltalene 20/35 kV, aluminio, 1x150 mm2, codigo 46564537.
As blindagens equivalentes de 6 mm2 de cobre foram modeladas com corrente
longitudinal nula, representando aterramento em apenas uma extremidade. A
frequencia foi 60 Hz e a temperatura eletrica foi 90 C.

Fonte: [catalogo oficial Prysmian]({CATALOGUE_URL}).

{_markdown_table(nominal_view.round(9))}

O trifolio reduz principalmente X1, pois iguala as distancias mutuas entre as
tres fases. R1 muda pouco: material, secao, comprimento e temperatura sao os
mesmos, e a pequena diferenca vem das correntes induzidas e das perdas nas
blindagens.

## Impedancia por fase e de sequencia

{_markdown_table(phase_view.round(9))}

Na formacao plana, `Vfase/Ifase` nao e igual nas tres fases porque as distancias
mutuas e os acoplamentos com as blindagens nao sao ciclicamente simetricos. A
fase B ocupa a posicao central, enquanto A e C ocupam as extremidades. Esses
valores sao impedancias operacionais para a excitacao trifasica equilibrada,
e nao tres impedancias de sequencia positiva.

Por definicao, a impedancia de sequencia positiva e unica:

`Z1 = V1 / I1`

Ela e obtida aplicando a transformacao de componentes simetricas aos tres
fasores calculados. Para o trifolio, a simetria geometrica faz as impedancias
operacionais das fases praticamente coincidirem.

## Malha

Os condutores e as blindagens usam alvo de 0,10 mm. Isolacao e cobertura usam
0,25 mm. A blindagem equivalente tem 0,5 mm de espessura radial, portanto recebe
cinco elementos atraves da espessura. O ar cresce de 0,5 mm perto dos cabos ate
55 mm na fronteira distante.

{_markdown_table(quality_view.round(6))}

## Convergencia

{_markdown_table(convergence_view.round(9))}

A diferenca maxima da malha nominal em relacao a malha fina foi
{mesh_nominal_delta:.6f}%. A diferenca maxima do raio nominal de 1,0 m em
relacao ao raio de 1,5 m foi {domain_nominal_delta:.6f}%.

## Queda de tensao em 150 m

A queda exata foi calculada em dominio de fases:

`Vs_abc - Vr_abc = L Zabc Iabc`

Tambem foi conferida pela aproximacao equilibrada:

`DeltaV_LL = sqrt(3) I L (R1 cos(phi) + X1 sin(phi))`

{_markdown_table(voltage_view.round(9))}

No exemplo de 300 A e fator de potencia 0,9, a diferenca entre as formacoes e
{representative['difference_flat_minus_trefoil_v']:.6f} V, equivalente a
{representative['difference_relative_to_35kv_percent']:.9f}% de 35 kV e a
{representative['difference_relative_to_flat_drop_percent']:.6f}% da propria
queda no cabo plano.

Portanto, a diferenca e desprezivel quando avaliada contra a tensao do sistema:
fica muito abaixo de 0,1% de 35 kV. Ela nao e sempre inferior a 1% da propria
queda do cabo, pois o trifolio reduz de modo perceptivel a parcela reativa,
especialmente com fator de potencia indutivo. A queda total ja e pequena por
causa do trecho curto de 150 m e da tensao elevada do sistema.

Este estudo mantem a mesma temperatura nos dois arranjos. Diferencas termicas
de ampacidade nao foram modeladas. Em instalacao real, o trifolio pode ter
dissipacao termica diferente e operar a outra temperatura, alterando R1.

## Arquivos nativos

- `models/flat_formation.geo`
- `models/trefoil_formation.geo`
- `models/cable_geometry_common.geo`
- `models/cable_magnetodynamic.pro`
- `outputs/mesh/flat_formation.msh`
- `outputs/mesh/trefoil_formation.msh`
- `outputs/getdp/flat_nominal/result.res`
- `outputs/getdp/trefoil_nominal/result.res`

GetDP utilizado: 4.0.0-git-8850e98c, snapshot oficial de 2026.

## Reproducao

Execute:

`python scripts/run_getdp_comparison.py`

Os logs completos de Gmsh e GetDP permanecem em cada pasta de caso dentro de
`outputs/getdp/`.
"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(report, encoding="utf-8")


def _build_cases() -> list[CaseDefinition]:
    cases: list[CaseDefinition] = []
    for formation in ("flat", "trefoil"):
        cases.extend(
            [
                CaseDefinition(
                    formation,
                    "mesh_coarse",
                    0.15e-3,
                    1.0,
                    False,
                ),
        CaseDefinition(
            formation,
            "nominal",
            METAL_MESH_M,
                    1.0,
                    True,
                ),
                CaseDefinition(
                    formation,
                    "mesh_fine",
                    0.075e-3,
                    1.0,
                    False,
                ),
        CaseDefinition(
            formation,
            "domain_small",
            METAL_MESH_M,
                    0.75,
                    False,
                ),
        CaseDefinition(
            formation,
            "domain_large",
            METAL_MESH_M,
                    1.50,
                    False,
                ),
            ]
        )
    return cases


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--reuse-existing",
        action="store_true",
        help="Reuse meshes and scalar outputs when all required files exist.",
    )
    args = parser.parse_args()

    for directory in (
        MESH_DIR,
        GETDP_DIR,
        DATA_DIR,
        FIGURE_DIR,
        REPORT_DIR,
    ):
        directory.mkdir(parents=True, exist_ok=True)

    case_rows: list[dict[str, Any]] = []
    phase_rows: list[dict[str, Any]] = []
    screen_rows: list[dict[str, Any]] = []
    for case in _build_cases():
        print(
            f"Running {case.key}: h={case.h_metal_m * 1000.0:.3f} mm, "
            f"Rout={case.outer_radius_m:.2f} m"
        )
        mesh_time_s, solve_time_s = _run_case(
            case,
            reuse_existing=args.reuse_existing,
        )
        row, phases, screens = _case_row(
            case,
            mesh_time_s=mesh_time_s,
            solve_time_s=solve_time_s,
        )
        case_rows.append(row)
        phase_rows.extend(phases)
        screen_rows.extend(screens)

    case_frame = pd.DataFrame(case_rows)
    phase_frame = pd.DataFrame(phase_rows)
    screen_frame = pd.DataFrame(screen_rows)
    convergence = _convergence_frame(case_frame)
    voltage_drop = _voltage_drop_frame(
        {
            "flat": GETDP_DIR / "flat_nominal",
            "trefoil": GETDP_DIR / "trefoil_nominal",
        }
    )

    case_frame.to_csv(DATA_DIR / "getdp_case_results.csv", index=False)
    phase_frame.to_csv(
        DATA_DIR / "getdp_phase_operational_impedance.csv",
        index=False,
    )
    screen_frame.to_csv(
        DATA_DIR / "getdp_screen_currents.csv",
        index=False,
    )
    convergence.to_csv(
        DATA_DIR / "getdp_convergence.csv",
        index=False,
    )
    voltage_drop.to_csv(
        DATA_DIR / "voltage_drop_comparison.csv",
        index=False,
    )

    nominal = case_frame[case_frame["case_name"] == "nominal"]
    summary = {
        "getdp_version": "4.0.0-git-8850e98c",
        "frequency_hz": FREQUENCY_HZ,
        "temperature_deg_c": TEMPERATURE_C,
        "length_m": 150.0,
        "formations": {
            row["formation"]: {
                "resistance_ohm_per_km": row["resistance_ohm_per_km"],
                "reactance_ohm_per_km": row["reactance_ohm_per_km"],
                "impedance_magnitude_ohm_per_km": (
                    row["impedance_magnitude_ohm_per_km"]
                ),
                "nodes": int(row["nodes"]),
                "triangles": int(row["triangles"]),
            }
            for _, row in nominal.iterrows()
        },
    }
    (DATA_DIR / "getdp_flat_vs_trefoil.json").write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8",
    )

    _plot_mesh_detail(
        MESH_DIR / "flat_formation.msh",
        "flat",
        FIGURE_DIR / "getdp_mesh_flat.png",
    )
    _plot_mesh_detail(
        MESH_DIR / "trefoil_formation.msh",
        "trefoil",
        FIGURE_DIR / "getdp_mesh_trefoil.png",
    )
    for formation in ("flat", "trefoil"):
        _plot_getdp_field(
            GETDP_DIR / f"{formation}_nominal" / "b.pos",
            formation,
            "|B| (T)",
            FIGURE_DIR / f"getdp_b_{formation}.png",
        )
        _plot_getdp_field(
            GETDP_DIR / f"{formation}_nominal" / "j.pos",
            formation,
            "|J| (A/m2)",
            FIGURE_DIR / f"getdp_j_{formation}.png",
        )
    _plot_impedance(
        nominal,
        FIGURE_DIR / "getdp_impedance_flat_vs_trefoil.png",
    )
    _plot_voltage_drop(
        voltage_drop,
        FIGURE_DIR / "voltage_drop_flat_vs_trefoil.png",
    )
    _write_report(
        case_frame,
        phase_frame,
        convergence,
        voltage_drop,
        REPORT_DIR / "flat_vs_trefoil_report.md",
    )

    mesh_nominal_delta = float(
        convergence[
            (convergence["case_name"] == "nominal")
            & (convergence["study"] == "mesh")
        ]["delta_percent"].max()
    )
    domain_nominal_delta = float(
        convergence[
            (convergence["case_name"] == "nominal")
            & (convergence["study"] == "outer_domain")
        ]["delta_percent"].max()
    )
    passed = mesh_nominal_delta <= 0.5 and domain_nominal_delta <= 0.5
    print(f"Nominal mesh maximum delta: {mesh_nominal_delta:.6f} %")
    print(f"Nominal domain maximum delta: {domain_nominal_delta:.6f} %")
    print(f"Report: {REPORT_DIR / 'flat_vs_trefoil_report.md'}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
