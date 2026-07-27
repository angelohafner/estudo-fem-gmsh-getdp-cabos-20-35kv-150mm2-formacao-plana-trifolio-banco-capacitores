from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import time
from typing import Any

import pandas as pd
import yaml


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from cable_fem.fem import (  # noqa: E402
    HarmonicSolution,
    balanced_phase_currents,
    solve_harmonic_case,
)
from cable_fem.geometry import GeometryMetadata, build_geometry  # noqa: E402
from cable_fem.mesh import MeshData, load_mesh  # noqa: E402
from cable_fem.models import SystemSpec, load_system_spec  # noqa: E402
from cable_fem.plotting import (  # noqa: E402
    plot_field,
    plot_geometry,
    plot_impedance_summary,
)
from cable_fem.reporting import CATALOGUE_URL, write_engineering_report  # noqa: E402
from cable_fem.results import CaseResults, extract_case_results  # noqa: E402


CONFIG_PATH = ROOT / "config" / "cable_system.yaml"
OUTPUT_ROOT = ROOT / "outputs"
MESH_DIR = OUTPUT_ROOT / "mesh"
DATA_DIR = OUTPUT_ROOT / "data"
FIGURE_DIR = OUTPUT_ROOT / "figures"
REPORT_DIR = OUTPUT_ROOT / "reports"


def _complex_components(value: complex) -> dict[str, float]:
    return {
        "real": float(value.real),
        "imag": float(value.imag),
        "magnitude": float(abs(value)),
    }


def _solve(
    mesh: MeshData,
    system: SystemSpec,
    *,
    frequency_hz: float,
    temperature_deg_c: float,
) -> tuple[HarmonicSolution, CaseResults, float]:
    started = time.perf_counter()
    solution = solve_harmonic_case(
        mesh,
        system,
        frequency_hz=frequency_hz,
        temperature_deg_c=temperature_deg_c,
        phase_currents_a=balanced_phase_currents(1.0),
    )
    elapsed_s = time.perf_counter() - started
    return solution, extract_case_results(solution), elapsed_s


def _build_and_load(
    system: SystemSpec,
    mesh_path: Path,
    mesh_scale: float,
) -> tuple[GeometryMetadata, MeshData, float]:
    started = time.perf_counter()
    metadata = build_geometry(system, mesh_path, mesh_scale=mesh_scale)
    mesh = load_mesh(mesh_path)
    elapsed_s = time.perf_counter() - started
    return metadata, mesh, elapsed_s


def _result_row(
    label: str,
    result: CaseResults,
    metadata: GeometryMetadata,
    mesh_time_s: float,
    solve_time_s: float,
) -> dict[str, Any]:
    impedance = result.positive_sequence_impedance_ohm_per_m
    return {
        "case": label,
        "frequency_hz": result.frequency_hz,
        "temperature_deg_c": result.temperature_deg_c,
        "resistance_ohm_per_m": impedance.real,
        "reactance_ohm_per_m": impedance.imag,
        "impedance_magnitude_ohm_per_m": abs(impedance),
        "resistance_ohm_per_km": result.resistance_ohm_per_km,
        "reactance_ohm_per_km": result.reactance_ohm_per_km,
        "impedance_magnitude_ohm_per_km": (
            result.impedance_magnitude_ohm_per_km
        ),
        "impedance_angle_deg": result.impedance_angle_deg,
        "conductor_losses_w_per_m": result.conductor_losses_w_per_m,
        "screen_losses_w_per_m": result.screen_losses_w_per_m,
        "maximum_screen_current_ratio": result.maximum_screen_current_ratio,
        "maximum_current_density_a_per_m2": (
            result.maximum_current_density_a_per_m2
        ),
        "maximum_magnetic_flux_density_t": (
            result.maximum_magnetic_flux_density_t
        ),
        "current_balance_error_a": result.current_balance_error_a,
        "relative_residual": result.relative_residual,
        "mesh_nodes": metadata.node_count,
        "mesh_triangles": metadata.triangle_count,
        "mesh_time_s": mesh_time_s,
        "solve_time_s": solve_time_s,
    }


def _phase_rows(
    label: str,
    solution: HarmonicSolution,
    result: CaseResults,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for phase in ("A", "B", "C"):
        voltage = solution.phase_voltage_gradients_v_per_m[phase]
        current = solution.phase_currents_a[phase]
        impedance = result.phase_impedances_ohm_per_m[phase]
        rows.append(
            {
                "case": label,
                "phase": phase,
                "current_real_a": current.real,
                "current_imag_a": current.imag,
                "current_magnitude_a": abs(current),
                "voltage_gradient_real_v_per_m": voltage.real,
                "voltage_gradient_imag_v_per_m": voltage.imag,
                "impedance_real_ohm_per_km": impedance.real * 1000.0,
                "impedance_imag_ohm_per_km": impedance.imag * 1000.0,
                "impedance_magnitude_ohm_per_km": abs(impedance) * 1000.0,
            }
        )
    return rows


def _screen_rows(
    label: str,
    solution: HarmonicSolution,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for region_name, current in solution.screen_currents_a.items():
        phase = region_name.rsplit("_", maxsplit=1)[-1]
        phase_current = solution.phase_currents_a[phase]
        rows.append(
            {
                "case": label,
                "screen_region": region_name,
                "phase": phase,
                "current_real_a": current.real,
                "current_imag_a": current.imag,
                "current_magnitude_a": abs(current),
                "current_ratio": abs(current) / abs(phase_current),
                "loss_w_per_m": solution.screen_losses_w_per_m[region_name],
            }
        )
    return rows


def _sensitivity_row(
    study: str,
    parameter: str,
    metadata: GeometryMetadata,
    result: CaseResults,
    nominal: CaseResults,
) -> dict[str, Any]:
    delta_percent = (
        abs(
            result.impedance_magnitude_ohm_per_km
            - nominal.impedance_magnitude_ohm_per_km
        )
        / nominal.impedance_magnitude_ohm_per_km
        * 100.0
    )
    return {
        "study": study,
        "parameter": parameter,
        "nodes": metadata.node_count,
        "triangles": metadata.triangle_count,
        "resistance_ohm_per_km": result.resistance_ohm_per_km,
        "reactance_ohm_per_km": result.reactance_ohm_per_km,
        "impedance_magnitude_ohm_per_km": (
            result.impedance_magnitude_ohm_per_km
        ),
        "impedance_delta_percent": delta_percent,
        "maximum_screen_current_ratio": result.maximum_screen_current_ratio,
        "relative_residual": result.relative_residual,
    }


def _validation_rows(
    system: SystemSpec,
    solutions: dict[str, HarmonicSolution],
    results: dict[str, CaseResults],
    sensitivity: pd.DataFrame,
) -> list[dict[str, Any]]:
    dc_result = results["dc_20c"]
    ac_result = results["ac_20c"]
    catalogue_resistance = system.cable.dc_resistance_20_ohm_per_m * 1000.0
    dc_error_percent = (
        abs(dc_result.resistance_ohm_per_km - catalogue_resistance)
        / catalogue_resistance
        * 100.0
    )

    imposed = balanced_phase_currents(1.0)
    maximum_current_error = max(
        abs(solution.phase_currents_a[phase] - imposed[phase])
        for solution in solutions.values()
        for phase in ("A", "B", "C")
    )
    maximum_residual = max(
        solution.relative_residual for solution in solutions.values()
    )
    mesh_delta = float(
        sensitivity.loc[
            sensitivity["study"] == "mesh",
            "impedance_delta_percent",
        ].max()
    )
    boundary_delta = float(
        sensitivity.loc[
            sensitivity["study"] == "outer_boundary",
            "impedance_delta_percent",
        ].max()
    )
    current_square_sum = sum(
        abs(value) ** 2 for value in solutions["ac_20c"].phase_currents_a.values()
    )
    loss_resistance_ohm_per_km = (
        (
            ac_result.conductor_losses_w_per_m
            + ac_result.screen_losses_w_per_m
        )
        / current_square_sum
        * 1000.0
    )
    power_balance_error_percent = (
        abs(loss_resistance_ohm_per_km - ac_result.resistance_ohm_per_km)
        / ac_result.resistance_ohm_per_km
        * 100.0
    )

    return [
        {
            "check": "DC resistance versus catalogue",
            "value": f"{dc_error_percent:.6e} %",
            "limit": "<= 0.2 %",
            "passed": dc_error_percent <= 0.2,
        },
        {
            "check": "Maximum imposed-current error",
            "value": f"{maximum_current_error:.6e} A",
            "limit": "<= 1e-7 A",
            "passed": maximum_current_error <= 1.0e-7,
        },
        {
            "check": "Maximum linear-system residual",
            "value": f"{maximum_residual:.6e}",
            "limit": "<= 1e-8",
            "passed": maximum_residual <= 1.0e-8,
        },
        {
            "check": "AC resistance not below DC resistance",
            "value": (
                f"{ac_result.resistance_ohm_per_km:.9f} versus "
                f"{dc_result.resistance_ohm_per_km:.9f} ohm/km"
            ),
            "limit": "Rac >= Rdc",
            "passed": (
                ac_result.resistance_ohm_per_km
                >= dc_result.resistance_ohm_per_km
            ),
        },
        {
            "check": "Loss-based resistance agreement",
            "value": f"{power_balance_error_percent:.6e} %",
            "limit": "<= 0.2 %",
            "passed": power_balance_error_percent <= 0.2,
        },
        {
            "check": "Mesh sensitivity of impedance magnitude",
            "value": f"{mesh_delta:.6f} %",
            "limit": "<= 0.5 %",
            "passed": mesh_delta <= 0.5,
        },
        {
            "check": "Outer-boundary sensitivity of impedance magnitude",
            "value": f"{boundary_delta:.6f} %",
            "limit": "<= 0.5 %",
            "passed": boundary_delta <= 0.5,
        },
    ]


def _case_json(
    result: CaseResults,
    solution: HarmonicSolution,
) -> dict[str, Any]:
    return {
        "frequency_hz": result.frequency_hz,
        "temperature_deg_c": result.temperature_deg_c,
        "positive_sequence_impedance_ohm_per_m": _complex_components(
            result.positive_sequence_impedance_ohm_per_m
        ),
        "resistance_ohm_per_km": result.resistance_ohm_per_km,
        "reactance_ohm_per_km": result.reactance_ohm_per_km,
        "impedance_magnitude_ohm_per_km": (
            result.impedance_magnitude_ohm_per_km
        ),
        "impedance_angle_deg": result.impedance_angle_deg,
        "phase_impedances_ohm_per_m": {
            phase: _complex_components(value)
            for phase, value in result.phase_impedances_ohm_per_m.items()
        },
        "screen_currents_a": {
            region: _complex_components(value)
            for region, value in solution.screen_currents_a.items()
        },
        "conductor_losses_w_per_m": result.conductor_losses_w_per_m,
        "screen_losses_w_per_m": result.screen_losses_w_per_m,
        "maximum_screen_current_ratio": result.maximum_screen_current_ratio,
        "relative_residual": result.relative_residual,
    }


def _method_comparison(nominal: CaseResults) -> pd.DataFrame:
    rows = [
        {
            "method": "FEM magnetodinamico 2D",
            "resistance_ohm_per_km": nominal.resistance_ohm_per_km,
            "reactance_ohm_per_km": nominal.reactance_ohm_per_km,
            "impedance_magnitude_ohm_per_km": (
                nominal.impedance_magnitude_ohm_per_km
            ),
            "magnitude_delta_vs_fem_percent": 0.0,
        }
    ]
    atp_path = (
        DATA_DIR / "sequence_impedance_matrix_grounded_screens.csv"
    )
    if atp_path.exists():
        atp_frame = pd.read_csv(atp_path)
        selected = atp_frame[
            (atp_frame["from"] == "positive")
            & (atp_frame["to"] == "positive")
        ]
        if len(selected) == 1:
            row = selected.iloc[0]
            resistance = float(row["r_ohm_per_km"])
            reactance = float(row["x_ohm_per_km"])
            magnitude = abs(complex(resistance, reactance))
            delta = (
                abs(magnitude - nominal.impedance_magnitude_ohm_per_km)
                / nominal.impedance_magnitude_ohm_per_km
                * 100.0
            )
            rows.append(
                {
                    "method": "ATP/EMTP CABLE PARAMETERS",
                    "resistance_ohm_per_km": resistance,
                    "reactance_ohm_per_km": reactance,
                    "impedance_magnitude_ohm_per_km": magnitude,
                    "magnitude_delta_vs_fem_percent": delta,
                }
            )
    return pd.DataFrame(rows)


def main() -> int:
    for directory in (MESH_DIR, DATA_DIR, FIGURE_DIR, REPORT_DIR):
        directory.mkdir(parents=True, exist_ok=True)

    raw_config = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8"))
    system = load_system_spec(CONFIG_PATH)
    nominal_mesh_path = MESH_DIR / "flat_cables.msh"
    nominal_metadata, nominal_mesh, nominal_mesh_time_s = _build_and_load(
        system,
        nominal_mesh_path,
        mesh_scale=1.0,
    )

    case_definitions = [
        ("dc_20c", 0.0, 20.0),
        ("ac_20c", system.frequency_hz, 20.0),
        ("ac_90c", system.frequency_hz, 90.0),
    ]
    solutions: dict[str, HarmonicSolution] = {}
    results: dict[str, CaseResults] = {}
    solve_times: dict[str, float] = {}
    result_rows: list[dict[str, Any]] = []
    phase_rows: list[dict[str, Any]] = []
    screen_rows: list[dict[str, Any]] = []

    for label, frequency_hz, temperature_deg_c in case_definitions:
        solution, result, solve_time_s = _solve(
            nominal_mesh,
            system,
            frequency_hz=frequency_hz,
            temperature_deg_c=temperature_deg_c,
        )
        solutions[label] = solution
        results[label] = result
        solve_times[label] = solve_time_s
        result_rows.append(
            _result_row(
                label,
                result,
                nominal_metadata,
                nominal_mesh_time_s,
                solve_time_s,
            )
        )
        phase_rows.extend(_phase_rows(label, solution, result))
        screen_rows.extend(_screen_rows(label, solution))

    nominal_result = results["ac_20c"]
    sensitivity_rows: list[dict[str, Any]] = []
    for mesh_scale in (1.4, 1.0, 0.8):
        if mesh_scale == 1.0:
            metadata = nominal_metadata
            sensitivity_result = nominal_result
        else:
            scale_text = str(mesh_scale).replace(".", "p")
            mesh_path = (
                MESH_DIR / "sensitivity" / f"mesh_scale_{scale_text}.msh"
            )
            metadata, mesh, _ = _build_and_load(
                system,
                mesh_path,
                mesh_scale=mesh_scale,
            )
            _, sensitivity_result, _ = _solve(
                mesh,
                system,
                frequency_hz=system.frequency_hz,
                temperature_deg_c=20.0,
            )
        sensitivity_rows.append(
            _sensitivity_row(
                "mesh",
                f"mesh_scale={mesh_scale:.1f}",
                metadata,
                sensitivity_result,
                nominal_result,
            )
        )

    configured_radii = raw_config["study"]["outer_radius_sensitivity_m"]
    radii = sorted({float(value) for value in [*configured_radii, 1.0]})
    for radius_m in radii:
        if radius_m == system.outer_domain_radius_m:
            metadata = nominal_metadata
            sensitivity_result = nominal_result
        else:
            sensitivity_system = replace(
                system,
                outer_domain_radius_m=radius_m,
            )
            radius_text = str(radius_m).replace(".", "p")
            mesh_path = (
                MESH_DIR
                / "sensitivity"
                / f"outer_radius_{radius_text}_m.msh"
            )
            metadata, mesh, _ = _build_and_load(
                sensitivity_system,
                mesh_path,
                mesh_scale=1.0,
            )
            _, sensitivity_result, _ = _solve(
                mesh,
                sensitivity_system,
                frequency_hz=system.frequency_hz,
                temperature_deg_c=20.0,
            )
        sensitivity_rows.append(
            _sensitivity_row(
                "outer_boundary",
                f"outer_radius_m={radius_m:.2f}",
                metadata,
                sensitivity_result,
                nominal_result,
            )
        )

    results_frame = pd.DataFrame(result_rows)
    phases_frame = pd.DataFrame(phase_rows)
    screens_frame = pd.DataFrame(screen_rows)
    sensitivity_frame = pd.DataFrame(sensitivity_rows)
    validation_frame = pd.DataFrame(
        _validation_rows(
            system,
            solutions,
            results,
            sensitivity_frame,
        )
    )
    comparison_frame = _method_comparison(nominal_result)

    results_frame.to_csv(DATA_DIR / "results_summary.csv", index=False)
    phases_frame.to_csv(DATA_DIR / "phase_results.csv", index=False)
    screens_frame.to_csv(DATA_DIR / "screen_results.csv", index=False)
    sensitivity_frame.to_csv(DATA_DIR / "sensitivity.csv", index=False)
    validation_frame.to_csv(DATA_DIR / "validation.csv", index=False)
    comparison_frame.to_csv(
        DATA_DIR / "fem_atp_comparison.csv",
        index=False,
    )

    structured_results = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "configuration_file": str(CONFIG_PATH.relative_to(ROOT)),
        "catalogue": {
            "manufacturer": "Prysmian",
            "document": "MV_003_02_PT_Voltalene_XLPE_90",
            "url": CATALOGUE_URL,
            "local_file": (
                "docs/sources/prysmian_voltalene_20_35kv.pdf"
            ),
            "product_code": system.cable.part_number,
        },
        "geometry": {
            "phase_sequence": list(system.phase_sequence),
            "cable_pitch_m": system.cable_pitch_m,
            "cable_clearance_m": system.cable_clearance_m,
            "outer_domain_radius_m": system.outer_domain_radius_m,
            "mesh_nodes": nominal_metadata.node_count,
            "mesh_triangles": nominal_metadata.triangle_count,
        },
        "cases": {
            label: _case_json(results[label], solutions[label])
            for label, _, _ in case_definitions
        },
        "validation_passed": bool(validation_frame["passed"].all()),
    }
    (DATA_DIR / "fem_study_results.json").write_text(
        json.dumps(structured_results, indent=2),
        encoding="utf-8",
    )

    plot_geometry(system, FIGURE_DIR / "geometry.png")
    plot_field(
        nominal_mesh,
        solutions["ac_20c"],
        system,
        FIGURE_DIR / "magnetic_flux_density_20c.png",
        quantity="magnetic_flux_density",
    )
    plot_field(
        nominal_mesh,
        solutions["ac_20c"],
        system,
        FIGURE_DIR / "current_density_20c.png",
        quantity="current_density",
    )
    plot_impedance_summary(
        [
            ("DC 20 C", results["dc_20c"]),
            ("60 Hz 20 C", results["ac_20c"]),
            ("60 Hz 90 C", results["ac_90c"]),
        ],
        FIGURE_DIR / "impedance_summary.png",
        FIGURE_DIR / "impedance_summary.html",
    )
    write_engineering_report(
        REPORT_DIR / "engineering_report.md",
        system,
        results,
        solutions,
        sensitivity_frame,
        validation_frame,
        comparison_frame,
    )

    print(
        "Z1 at 60 Hz and 20 C: "
        f"{nominal_result.resistance_ohm_per_km:.9f} "
        f"+ j{nominal_result.reactance_ohm_per_km:.9f} ohm/km"
    )
    print(
        "Maximum screen current: "
        f"{nominal_result.maximum_screen_current_ratio * 100.0:.5f} % "
        "of phase current"
    )
    print(
        f"Validation: {'PASS' if validation_frame['passed'].all() else 'FAIL'}"
    )
    print(f"Report: {REPORT_DIR / 'engineering_report.md'}")
    return 0 if validation_frame["passed"].all() else 1


if __name__ == "__main__":
    raise SystemExit(main())
