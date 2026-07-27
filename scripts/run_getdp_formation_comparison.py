from __future__ import annotations

import argparse
import cmath
from math import pi
from pathlib import Path
import subprocess
import sys
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from cable_fem.formation_comparison import (  # noqa: E402
    FormationMetrics,
    calculate_formation_metrics,
    compare_formation_metrics,
    percent_difference,
)
from cable_fem.analytical_validation import (  # noqa: E402
    MU0_H_PER_M,
    balanced_external_field_t,
    balanced_phase_currents,
    formation_positions_m,
    geometric_mean_distance_mm,
    nexans_inductance_mh_per_km,
    reactance_ohm_per_km,
)
from cable_fem.getdp_study import read_getdp_case  # noqa: E402
from cable_fem.single_point_bonding import (  # noqa: E402
    calculate_screen_voltage_profile,
    screen_voltage_profile_rows,
)


DATA_DIR = ROOT / "outputs" / "data"
FIGURE_DIR = ROOT / "outputs" / "figures"
REPORT_DIR = ROOT / "outputs" / "reports"
GETDP_DIR = ROOT / "outputs" / "getdp"
SOURCE_PDF = ROOT / "docs" / "sources" / "prysmian_voltalene_20_35kv.pdf"
PRYSMIAN_BALTICS_PDF = (
    ROOT
    / "docs"
    / "sources"
    / "prysmian_baltics_power_cables_2022.pdf"
)
NEXANS_GUIDE_PDF = (
    ROOT
    / "docs"
    / "sources"
    / "nexans_morocco_medium_voltage_catalogue.pdf"
)
CATALOGUE_URL = (
    "https://latam.prysmian.com/sites/latam.prysmian.com/files/media/"
    "documents/MV_003_02_PT_Voltalene_XLPE_90.pdf"
)
PRYSMIAN_BALTICS_URL = (
    "https://baltics.prysmiangroup.com/sites/default/files/atoms/files/"
    "Prysmian-Group-Baltics_Catalogue_PowerCables_EN-2022-april.pdf"
)
NEXANS_GUIDE_URL = (
    "https://www.nexans.ma/.rest/eservice/dam/v1/file/246830/"
    "Catalogue%20MT_Nexans.pdf"
)
NEXANS_PRODUCT_URL = (
    "https://latrivenetacavi.nexans.com/en/products/"
    "industrial-and-logistics/industrial-nocpr/"
    "ARG16H1R1238563/product~ID540493416~.html"
)
FORMATIONS = ("flat", "trefoil")
PHASES = ("A", "B", "C")
SEQUENCES = ("0", "1", "2")
LENGTH_M = 150.0
CURRENT_A = 300.0
POWER_FACTOR = 0.0
POWER_FACTOR_MODE = "leading"
NOMINAL_LINE_VOLTAGE_V = 35_000.0
OUTER_RADIUS_M = 1.0
FREQUENCY_HZ = 60.0
TEMPERATURE_C = 90.0
CONDUCTOR_RADIUS_MM = 7.0
CABLE_SPACING_MM = 40.0
METAL_MESH_MM = 0.10
CABLE_LAYER_MESH_MM = 0.25
NEAR_CABLE_MESH_MM = 0.50


def _format_complex(value: complex, decimals: int = 6) -> str:
    sign = "+" if value.imag >= 0.0 else "-"
    return (
        f"{value.real:.{decimals}f} {sign} "
        f"j{abs(value.imag):.{decimals}f}"
    )


def _safe_percent_difference(value: float, reference: float) -> float:
    if abs(reference) <= 1.0e-15:
        if abs(value) <= 1.0e-15:
            return 0.0
        return float("nan")
    return percent_difference(value, reference)


def _run_source_studies(*, reuse_existing: bool) -> None:
    commands = [
        ([sys.executable, str(ROOT / "scripts" / "run_getdp_comparison.py")], True),
        ([sys.executable, str(ROOT / "scripts" / "run_getdp_matrix_study.py")], True),
        ([sys.executable, str(ROOT / "scripts" / "run_atp_study.py")], False),
    ]
    if reuse_existing:
        for command, supports_reuse in commands:
            if supports_reuse:
                command.append("--reuse-existing")
    for command, _ in commands:
        print(f"Executing: {' '.join(command)}", flush=True)
        completed = subprocess.run(
            command,
            cwd=str(ROOT),
            check=False,
        )
        if completed.returncode != 0:
            raise RuntimeError(
                f"source study failed with exit code {completed.returncode}: "
                f"{' '.join(command)}"
            )


def _load_nominal_matrix(formation: str) -> np.ndarray:
    path = DATA_DIR / f"getdp_phase_impedance_matrix_{formation}.csv"
    frame = pd.read_csv(path)
    selected = frame[
        (frame["formation"] == formation)
        & np.isclose(frame["outer_radius_m"], OUTER_RADIUS_M)
        & (frame["coordinate_type"] == "phase")
    ]
    if len(selected) != 9:
        raise ValueError(
            f"expected 9 nominal matrix elements for {formation}, "
            f"found {len(selected)} in {path}"
        )
    matrix = np.zeros((3, 3), dtype=complex)
    for row in selected.itertuples(index=False):
        row_index = PHASES.index(str(row.row))
        column_index = PHASES.index(str(row.column))
        matrix[row_index, column_index] = complex(
            float(row.resistance_ohm_per_km),
            float(row.reactance_ohm_per_km),
        )
    return matrix


def matrix_comparison_rows(
    flat_matrix_ohm_per_km: np.ndarray,
    trefoil_matrix_ohm_per_km: np.ndarray,
    *,
    length_m: float,
) -> list[dict[str, Any]]:
    if length_m <= 0.0:
        raise ValueError("length must be positive")
    flat_matrix = np.asarray(flat_matrix_ohm_per_km, dtype=complex)
    trefoil_matrix = np.asarray(trefoil_matrix_ohm_per_km, dtype=complex)
    if flat_matrix.shape != (3, 3) or trefoil_matrix.shape != (3, 3):
        raise ValueError("both phase matrices must have shape (3, 3)")

    length_km = length_m / 1000.0
    rows = []
    for row_index, row_label in enumerate(PHASES):
        for column_index, column_label in enumerate(PHASES):
            flat_value = complex(flat_matrix[row_index, column_index])
            trefoil_value = complex(trefoil_matrix[row_index, column_index])
            rows.append(
                {
                    "row": row_label,
                    "column": column_label,
                    "element": f"Z{row_label}{column_label}",
                    "length_m": length_m,
                    "flat_resistance_ohm_per_km": flat_value.real,
                    "flat_reactance_ohm_per_km": flat_value.imag,
                    "flat_magnitude_ohm_per_km": abs(flat_value),
                    "flat_angle_deg": cmath.phase(flat_value) * 180.0 / pi,
                    "trefoil_resistance_ohm_per_km": trefoil_value.real,
                    "trefoil_reactance_ohm_per_km": trefoil_value.imag,
                    "trefoil_magnitude_ohm_per_km": abs(trefoil_value),
                    "trefoil_angle_deg": (
                        cmath.phase(trefoil_value) * 180.0 / pi
                    ),
                    "flat_resistance_ohm_150m": (
                        flat_value.real * length_km
                    ),
                    "flat_reactance_ohm_150m": (
                        flat_value.imag * length_km
                    ),
                    "flat_magnitude_ohm_150m": abs(flat_value) * length_km,
                    "trefoil_resistance_ohm_150m": (
                        trefoil_value.real * length_km
                    ),
                    "trefoil_reactance_ohm_150m": (
                        trefoil_value.imag * length_km
                    ),
                    "trefoil_magnitude_ohm_150m": (
                        abs(trefoil_value) * length_km
                    ),
                    "resistance_difference_percent_vs_trefoil": (
                        _safe_percent_difference(
                            flat_value.real,
                            trefoil_value.real,
                        )
                    ),
                    "reactance_difference_percent_vs_trefoil": (
                        _safe_percent_difference(
                            flat_value.imag,
                            trefoil_value.imag,
                        )
                    ),
                    "magnitude_difference_percent_vs_trefoil": (
                        _safe_percent_difference(
                            abs(flat_value),
                            abs(trefoil_value),
                        )
                    ),
                }
            )
    return rows


def _sequence_rows(
    metrics_by_formation: dict[str, FormationMetrics],
) -> list[dict[str, Any]]:
    rows = []
    for formation in FORMATIONS:
        metrics = metrics_by_formation[formation]
        for row_index, row_label in enumerate(SEQUENCES):
            for column_index, column_label in enumerate(SEQUENCES):
                value_per_km = complex(
                    metrics.sequence_matrix_ohm_per_km[
                        row_index,
                        column_index,
                    ]
                )
                value_section = complex(
                    metrics.sequence_matrix_ohm[
                        row_index,
                        column_index,
                    ]
                )
                rows.append(
                    {
                        "formation": formation,
                        "row": row_label,
                        "column": column_label,
                        "element": f"Z{row_label}{column_label}",
                        "length_m": metrics.length_m,
                        "resistance_ohm_per_km": value_per_km.real,
                        "reactance_ohm_per_km": value_per_km.imag,
                        "magnitude_ohm_per_km": abs(value_per_km),
                        "angle_deg": (
                            cmath.phase(value_per_km) * 180.0 / pi
                        ),
                        "resistance_ohm_150m": value_section.real,
                        "reactance_ohm_150m": value_section.imag,
                        "magnitude_ohm_150m": abs(value_section),
                    }
                )
    return rows


def practical_comparison_rows(
    flat: FormationMetrics,
    trefoil: FormationMetrics,
    *,
    flat_screen_current_ratio: float,
    trefoil_screen_current_ratio: float,
) -> list[dict[str, Any]]:
    flat_z1 = flat.positive_sequence_impedance_ohm_per_km
    trefoil_z1 = trefoil.positive_sequence_impedance_ohm_per_km
    definitions = [
        (
            "R1",
            "ohm/km",
            flat_z1.real,
            trefoil_z1.real,
        ),
        (
            "X1",
            "ohm/km",
            flat_z1.imag,
            trefoil_z1.imag,
        ),
        (
            "Z1_magnitude",
            "ohm/km",
            abs(flat_z1),
            abs(trefoil_z1),
        ),
        (
            "Z1_angle",
            "deg",
            flat.positive_sequence_angle_deg,
            trefoil.positive_sequence_angle_deg,
        ),
        (
            "average_line_drop",
            "V",
            flat.average_line_drop_v,
            trefoil.average_line_drop_v,
        ),
        (
            "line_drop_spread",
            "V",
            flat.line_drop_spread_v,
            trefoil.line_drop_spread_v,
        ),
        (
            "total_joule_losses",
            "W",
            flat.total_balanced_losses_w,
            trefoil.total_balanced_losses_w,
        ),
        (
            "maximum_screen_current_ratio",
            "A/A",
            flat_screen_current_ratio,
            trefoil_screen_current_ratio,
        ),
    ]
    rows = []
    for metric, unit, flat_value, trefoil_value in definitions:
        rows.append(
            {
                "metric": metric,
                "unit": unit,
                "flat_value": flat_value,
                "trefoil_value": trefoil_value,
                "difference_value": flat_value - trefoil_value,
                "difference_percent_vs_trefoil": (
                    _safe_percent_difference(flat_value, trefoil_value)
                ),
                "length_m": flat.length_m,
                "current_a": flat.current_a,
                "power_factor": flat.power_factor,
                "power_factor_mode": flat.power_factor_mode,
            }
        )
    return rows


def _manufacturer_rows(
    flat_metrics: FormationMetrics,
    trefoil_metrics: FormationMetrics,
) -> list[dict[str, Any]]:
    geometric_conductor_area_mm2 = pi * 7.0**2
    rows = [
        {
            "parameter": "rated_voltage",
            "unit": "kV",
            "catalogue_value": "20/35",
            "model_value": "20/35",
            "catalogue_page": 3,
            "model_note": "Cable class used in the study",
        },
        {
            "parameter": "nominal_conductor_area",
            "unit": "mm2",
            "catalogue_value": "150",
            "model_value": f"{geometric_conductor_area_mm2:.6f}",
            "catalogue_page": 7,
            "model_note": (
                "14 mm circular geometry; electrical conductivity calibrated "
                "to catalogue Rdc"
            ),
        },
        {
            "parameter": "conductor_diameter",
            "unit": "mm",
            "catalogue_value": "14.0",
            "model_value": "14.0",
            "catalogue_page": 7,
            "model_note": "Exact geometric input",
        },
        {
            "parameter": "diameter_over_insulation",
            "unit": "mm",
            "catalogue_value": "33.1",
            "model_value": "33.1",
            "catalogue_page": 7,
            "model_note": "Exact geometric input",
        },
        {
            "parameter": "overall_diameter",
            "unit": "mm",
            "catalogue_value": "39.0",
            "model_value": "39.0",
            "catalogue_page": 7,
            "model_note": "Exact geometric input",
        },
        {
            "parameter": "copper_screen_area",
            "unit": "mm2",
            "catalogue_value": "6",
            "model_value": "6",
            "catalogue_page": 3,
            "model_note": "Equivalent annulus with conductivity scaling",
        },
        {
            "parameter": "maximum_dc_resistance_20c",
            "unit": "ohm/km",
            "catalogue_value": "0.206",
            "model_value": "0.206",
            "catalogue_page": 7,
            "model_note": "Electrical calibration target",
        },
        {
            "parameter": "calculated_flat_R1_ac_20c",
            "unit": "ohm/km",
            "catalogue_value": "not listed",
            "model_value": (
                f"{flat_metrics.positive_sequence_impedance_ohm_per_km.real:.9f}"
            ),
            "catalogue_page": 7,
            "model_note": "Gmsh/GetDP result at 60 Hz",
        },
        {
            "parameter": "calculated_trefoil_R1_ac_20c",
            "unit": "ohm/km",
            "catalogue_value": "not listed",
            "model_value": (
                f"{trefoil_metrics.positive_sequence_impedance_ohm_per_km.real:.9f}"
            ),
            "catalogue_page": 7,
            "model_note": "Gmsh/GetDP result at 60 Hz",
        },
    ]
    return rows


def _analytical_reactance_rows(
    metrics: dict[str, FormationMetrics],
) -> list[dict[str, Any]]:
    rows = []
    for formation in FORMATIONS:
        gmd_mm = geometric_mean_distance_mm(
            formation,
            CABLE_SPACING_MM,
        )
        inductance_mh_per_km = nexans_inductance_mh_per_km(
            conductor_radius_mm=CONDUCTOR_RADIUS_MM,
            geometric_mean_distance_mm=gmd_mm,
        )
        analytical_x = reactance_ohm_per_km(
            inductance_mh_per_km,
            FREQUENCY_HZ,
        )
        fem_x = (
            metrics[formation]
            .positive_sequence_impedance_ohm_per_km
            .imag
        )
        rows.append(
            {
                "formation": formation,
                "frequency_hz": FREQUENCY_HZ,
                "adjacent_spacing_mm": CABLE_SPACING_MM,
                "geometric_mean_distance_mm": gmd_mm,
                "conductor_radius_mm": CONDUCTOR_RADIUS_MM,
                "analytical_inductance_mh_per_km": (
                    inductance_mh_per_km
                ),
                "analytical_reactance_ohm_per_km": analytical_x,
                "fem_reactance_ohm_per_km": fem_x,
                "fem_difference_percent_vs_analytical": (
                    _safe_percent_difference(fem_x, analytical_x)
                ),
                "formula": (
                    "L=0.05+0.46*log10(Dm/r) mH/km; X=2*pi*f*L"
                ),
                "source": "Nexans medium-voltage technical guide",
                "source_url": NEXANS_GUIDE_URL,
                "source_page": "PDF 3, printed pages 4-5",
            }
        )
    return rows


def _catalogue_reactance_rows(
    metrics: dict[str, FormationMetrics],
) -> list[dict[str, Any]]:
    catalogue_cases = [
        {
            "catalogue": "Prysmian Group Baltics",
            "product": "AXQJ-TT Pure TSLI 12/20(24) kV 1x150/25 Al",
            "formation": "flat",
            "frequency_hz": 50.0,
            "catalogue_spacing_mm": 70.0,
            "catalogue_conductor_radius_mm": 7.0,
            "catalogue_reactance_ohm_per_km": 0.20,
            "source_url": PRYSMIAN_BALTICS_URL,
            "source_page": "PDF 33, printed pages 62-63",
            "notes": (
                "Flat centre spacing stated as 70 mm; voltage class and "
                "screen area differ from the modeled cable"
            ),
        },
        {
            "catalogue": "Prysmian Group Baltics",
            "product": "AXQJ-TT Pure TSLI 12/20(24) kV 1x150/25 Al",
            "formation": "trefoil",
            "frequency_hz": 50.0,
            "catalogue_spacing_mm": 34.0,
            "catalogue_conductor_radius_mm": 7.0,
            "catalogue_reactance_ohm_per_km": 0.11,
            "source_url": PRYSMIAN_BALTICS_URL,
            "source_page": "PDF 33, printed pages 62-63",
            "notes": (
                "Trefoil spacing taken as the listed 34 mm cable diameter; "
                "voltage class and screen area differ from the model"
            ),
        },
        {
            "catalogue": "Nexans La Triveneta Cavi",
            "product": "ARG16H1R12 12/20(24) kV 1x150 Al",
            "formation": "flat",
            "frequency_hz": 50.0,
            "catalogue_spacing_mm": None,
            "catalogue_conductor_radius_mm": 7.15,
            "catalogue_reactance_ohm_per_km": 0.17,
            "source_url": NEXANS_PRODUCT_URL,
            "source_page": "online product data",
            "notes": (
                "Catalogue does not state centre spacing or screen bonding; "
                "use as an indicative range only"
            ),
        },
        {
            "catalogue": "Nexans La Triveneta Cavi",
            "product": "ARG16H1R12 12/20(24) kV 1x150 Al",
            "formation": "trefoil",
            "frequency_hz": 50.0,
            "catalogue_spacing_mm": None,
            "catalogue_conductor_radius_mm": 7.15,
            "catalogue_reactance_ohm_per_km": 0.11,
            "source_url": NEXANS_PRODUCT_URL,
            "source_page": "online product data",
            "notes": (
                "Catalogue does not state centre spacing or screen bonding; "
                "use as an indicative range only"
            ),
        },
    ]

    rows = []
    for case in catalogue_cases:
        formation = str(case["formation"])
        frequency_hz = float(case["frequency_hz"])
        fem_x_at_catalogue_frequency = (
            metrics[formation]
            .positive_sequence_impedance_ohm_per_km
            .imag
            * frequency_hz
            / FREQUENCY_HZ
        )
        model_gmd_mm = geometric_mean_distance_mm(
            formation,
            CABLE_SPACING_MM,
        )
        model_inductance = nexans_inductance_mh_per_km(
            conductor_radius_mm=CONDUCTOR_RADIUS_MM,
            geometric_mean_distance_mm=model_gmd_mm,
        )
        analytical_model_x = reactance_ohm_per_km(
            model_inductance,
            frequency_hz,
        )

        catalogue_spacing = case["catalogue_spacing_mm"]
        analytical_catalogue_x = float("nan")
        analytical_catalogue_difference = float("nan")
        if catalogue_spacing is not None:
            catalogue_gmd_mm = geometric_mean_distance_mm(
                formation,
                float(catalogue_spacing),
            )
            catalogue_inductance = nexans_inductance_mh_per_km(
                conductor_radius_mm=float(
                    case["catalogue_conductor_radius_mm"]
                ),
                geometric_mean_distance_mm=catalogue_gmd_mm,
            )
            analytical_catalogue_x = reactance_ohm_per_km(
                catalogue_inductance,
                frequency_hz,
            )
            analytical_catalogue_difference = _safe_percent_difference(
                analytical_catalogue_x,
                float(case["catalogue_reactance_ohm_per_km"]),
            )

        rows.append(
            {
                **case,
                "model_spacing_mm": CABLE_SPACING_MM,
                "fem_reactance_at_catalogue_frequency_ohm_per_km": (
                    fem_x_at_catalogue_frequency
                ),
                "analytical_model_geometry_ohm_per_km": (
                    analytical_model_x
                ),
                "analytical_catalogue_geometry_ohm_per_km": (
                    analytical_catalogue_x
                ),
                "fem_difference_percent_vs_catalogue": (
                    _safe_percent_difference(
                        fem_x_at_catalogue_frequency,
                        float(case["catalogue_reactance_ohm_per_km"]),
                    )
                ),
                "analytical_catalogue_difference_percent": (
                    analytical_catalogue_difference
                ),
            }
        )
    return rows


def _external_field_rows() -> list[dict[str, Any]]:
    currents = balanced_phase_currents(CURRENT_A)
    distances_m = np.geomspace(0.1, 2.0, 80)
    rows = []
    for formation in FORMATIONS:
        positions = formation_positions_m(
            formation,
            CABLE_SPACING_MM / 1000.0,
        )
        for distance_m in distances_m:
            field_t = balanced_external_field_t(
                positions,
                currents,
                point_m=(float(distance_m), 0.0),
            )
            single_conductor_field_t = (
                MU0_H_PER_M
                * CURRENT_A
                / (2.0 * pi * float(distance_m))
            )
            rows.append(
                {
                    "formation": formation,
                    "distance_from_bundle_center_m": distance_m,
                    "balanced_field_microtesla": field_t * 1.0e6,
                    "single_conductor_field_microtesla": (
                        single_conductor_field_t * 1.0e6
                    ),
                    "balanced_to_single_percent": (
                        field_t / single_conductor_field_t * 100.0
                    ),
                    "current_a": CURRENT_A,
                    "adjacent_spacing_mm": CABLE_SPACING_MM,
                    "current_sum_real_a": sum(currents).real,
                    "current_sum_imag_a": sum(currents).imag,
                }
            )
    return rows


def _fem_screen_voltage_rows() -> tuple[
    list[dict[str, float | str]],
    list[dict[str, float | str]],
]:
    profile_rows: list[dict[str, float | str]] = []
    summary_rows: list[dict[str, float | str]] = []
    for formation in FORMATIONS:
        phasors = read_getdp_case(GETDP_DIR / f"{formation}_nominal")
        profile = calculate_screen_voltage_profile(
            phasors.screen_voltage_gradients_v_per_m,
            length_m=LENGTH_M,
            current_a=CURRENT_A,
            power_factor=POWER_FACTOR,
            power_factor_mode=POWER_FACTOR_MODE,
        )
        profile_rows.extend(
            screen_voltage_profile_rows(
                profile,
                formation=formation,
                source="FEM",
            )
        )
        for phase, voltage in profile.open_end_magnitudes_v.items():
            summary_rows.append(
                {
                    "source": "FEM",
                    "formation": formation,
                    "screen": phase,
                    "open_end_voltage_v": voltage,
                    "length_m": LENGTH_M,
                    "current_a": CURRENT_A,
                    "power_factor": POWER_FACTOR,
                    "power_factor_mode": POWER_FACTOR_MODE,
                    "temperature_deg_c": TEMPERATURE_C,
                }
            )
    return profile_rows, summary_rows


def _open_end_magnitude_lookup(
    rows: pd.DataFrame,
) -> dict[str, dict[str, float]]:
    lookup: dict[str, dict[str, float]] = {}
    for formation in FORMATIONS:
        selected = rows[rows["formation"] == formation]
        lookup[formation] = {
            str(row.screen): float(row.open_end_voltage_v)
            for row in selected.itertuples(index=False)
        }
    return lookup


def fem_atp_comparison_rows(
    *,
    fem_open_end_magnitudes: dict[str, dict[str, float]],
    atp_open_end_magnitudes: dict[str, dict[str, float]],
) -> list[dict[str, float | str]]:
    rows: list[dict[str, float | str]] = []
    for formation in FORMATIONS:
        for phase in PHASES:
            fem_value = float(fem_open_end_magnitudes[formation][phase])
            atp_value = float(atp_open_end_magnitudes[formation][phase])
            difference = atp_value - fem_value
            percent = (
                difference / fem_value * 100.0
                if abs(fem_value) > 1.0e-15
                else float("nan")
            )
            rows.append(
                {
                    "formation": formation,
                    "screen": phase,
                    "fem_open_end_voltage_v": fem_value,
                    "atp_open_end_voltage_v": atp_value,
                    "difference_atp_minus_fem_v": difference,
                    "difference_percent_vs_fem": percent,
                    "length_m": LENGTH_M,
                    "current_a": CURRENT_A,
                    "power_factor": POWER_FACTOR,
                    "temperature_deg_c": TEMPERATURE_C,
                }
            )
    return rows


def _matrix_markdown(
    matrix: np.ndarray,
    labels: tuple[str, ...],
    *,
    scale: float = 1.0,
) -> str:
    frame = pd.DataFrame(
        [
            [
                _format_complex(complex(value) * scale, decimals=6)
                for value in row
            ]
            for row in matrix
        ],
        index=[f"V{label}" for label in labels],
        columns=[f"I{label}" for label in labels],
    )
    frame.index.name = "linha/coluna"
    return frame.reset_index().to_markdown(index=False)


def _plot_magnitude_heatmaps(
    matrices: dict[str, np.ndarray],
    output_path: Path,
) -> None:
    values = [np.abs(matrix) for matrix in matrices.values()]
    minimum = min(float(np.min(value)) for value in values)
    maximum = max(float(np.max(value)) for value in values)
    figure, axes = plt.subplots(1, 2, figsize=(10.5, 4.5))
    image = None
    for axis, formation in zip(axes, FORMATIONS, strict=True):
        data = np.abs(matrices[formation])
        image = axis.imshow(
            data,
            cmap="magma",
            vmin=minimum,
            vmax=maximum,
        )
        axis.set_xticks(range(3), PHASES)
        axis.set_yticks(range(3), PHASES)
        axis.set_xlabel("Fase da corrente excitada")
        axis.set_ylabel("Fase da tensao calculada")
        axis.set_title("Plana" if formation == "flat" else "Trifolio")
        for row in range(3):
            for column in range(3):
                normalized = (
                    (data[row, column] - minimum)
                    / (maximum - minimum)
                )
                color = "white" if normalized < 0.55 else "black"
                axis.text(
                    column,
                    row,
                    f"{data[row, column]:.5f}",
                    ha="center",
                    va="center",
                    color=color,
                    fontsize=9,
                )
    figure.suptitle("|Zabc| a 60 Hz e 90 C (ohm/km)")
    if image is not None:
        figure.colorbar(image, ax=axes.ravel().tolist(), shrink=0.86)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close(figure)


def _plot_practical_comparison(
    flat: FormationMetrics,
    trefoil: FormationMetrics,
    *,
    flat_screen_ratio: float,
    trefoil_screen_ratio: float,
    output_path: Path,
) -> None:
    labels = ["Plana", "Trifolio"]
    colors = ["#C44E52", "#2A9D8F"]
    flat_z1 = flat.positive_sequence_impedance_ohm_per_km
    trefoil_z1 = trefoil.positive_sequence_impedance_ohm_per_km
    figure, axes = plt.subplots(2, 2, figsize=(10.5, 7.2))

    impedance_values = [
        [flat_z1.real, trefoil_z1.real],
        [flat_z1.imag, trefoil_z1.imag],
        [abs(flat_z1), abs(trefoil_z1)],
    ]
    positions = np.arange(3)
    width = 0.34
    axes[0, 0].bar(
        positions - width / 2.0,
        [values[0] for values in impedance_values],
        width,
        label=labels[0],
        color=colors[0],
    )
    axes[0, 0].bar(
        positions + width / 2.0,
        [values[1] for values in impedance_values],
        width,
        label=labels[1],
        color=colors[1],
    )
    axes[0, 0].set_xticks(positions, ["R1", "X1", "|Z1|"])
    axes[0, 0].set_ylabel("ohm/km")
    axes[0, 0].set_title("Impedancia de sequencia positiva")
    axes[0, 0].legend()

    axes[0, 1].bar(
        labels,
        [-flat.average_line_drop_v, -trefoil.average_line_drop_v],
        color=colors,
    )
    axes[0, 1].set_ylabel("V")
    axes[0, 1].set_title(
        "Elevacao no recebimento em 150 m, 300 A, fp 0 capacitivo"
    )

    axes[1, 0].bar(
        labels,
        [flat.total_balanced_losses_w, trefoil.total_balanced_losses_w],
        color=colors,
    )
    axes[1, 0].set_ylabel("W")
    axes[1, 0].set_title("Perdas Joule totais em 150 m")

    axes[1, 1].bar(
        labels,
        [flat_screen_ratio * 100.0, trefoil_screen_ratio * 100.0],
        color=colors,
    )
    axes[1, 1].set_ylabel("% da corrente de fase")
    axes[1, 1].set_title("Maior corrente induzida na blindagem")

    for axis in axes.ravel():
        axis.grid(axis="y", alpha=0.25)
    figure.suptitle(
        "Comparacao pratica com carga puramente capacitiva a 60 Hz e 90 C",
        fontsize=14,
    )
    figure.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close(figure)


def _plot_reactance_validation(
    analytical: pd.DataFrame,
    catalogue: pd.DataFrame,
    output_path: Path,
) -> None:
    figure, axes = plt.subplots(1, 2, figsize=(11.5, 4.9))
    colors = ["#2E74B5", "#D9822B"]

    formation_labels = ["Plana", "Trifolio"]
    positions = np.arange(len(formation_labels))
    width = 0.34
    axes[0].bar(
        positions - width / 2.0,
        analytical["fem_reactance_ohm_per_km"],
        width,
        label="FEM Gmsh/GetDP",
        color=colors[0],
    )
    axes[0].bar(
        positions + width / 2.0,
        analytical["analytical_reactance_ohm_per_km"],
        width,
        label="Formula Nexans",
        color=colors[1],
    )
    axes[0].set_xticks(positions, formation_labels)
    axes[0].set_ylabel("X1 (ohm/km)")
    axes[0].set_title("Mesma geometria: 60 Hz e 40 mm")
    axes[0].legend()

    catalogue_labels = [
        "Prysmian\nplana",
        "Prysmian\ntrifolio",
        "Nexans\nplana",
        "Nexans\ntrifolio",
    ]
    catalogue_positions = np.arange(len(catalogue_labels))
    axes[1].bar(
        catalogue_positions - width / 2.0,
        catalogue["catalogue_reactance_ohm_per_km"],
        width,
        label="Catalogo a 50 Hz",
        color="#2A9D8F",
    )
    axes[1].bar(
        catalogue_positions + width / 2.0,
        catalogue[
            "fem_reactance_at_catalogue_frequency_ohm_per_km"
        ],
        width,
        label="FEM escalado a 50 Hz",
        color="#C44E52",
    )
    axes[1].set_xticks(catalogue_positions, catalogue_labels)
    axes[1].set_ylabel("Reatancia (ohm/km)")
    axes[1].set_title("Catalogos: geometrias nao identicas")
    axes[1].legend()

    for axis in axes:
        axis.grid(axis="y", alpha=0.25)
    figure.suptitle(
        "Validacao da reatancia por FEM, formula analitica e catalogos",
        fontsize=14,
    )
    figure.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close(figure)


def _plot_external_field(
    field_profile: pd.DataFrame,
    output_path: Path,
) -> None:
    figure, axes = plt.subplots(1, 2, figsize=(11.5, 4.9))
    colors = {"flat": "#C44E52", "trefoil": "#2A9D8F"}
    labels = {"flat": "Plana", "trefoil": "Trifolio"}

    for formation in FORMATIONS:
        selected = field_profile[
            field_profile["formation"] == formation
        ]
        axes[0].loglog(
            selected["distance_from_bundle_center_m"],
            selected["balanced_field_microtesla"],
            color=colors[formation],
            linewidth=2.0,
            label=labels[formation],
        )
        axes[1].semilogx(
            selected["distance_from_bundle_center_m"],
            selected["balanced_to_single_percent"],
            color=colors[formation],
            linewidth=2.0,
            label=labels[formation],
        )

    reference = field_profile[
        field_profile["formation"] == "flat"
    ]
    axes[0].loglog(
        reference["distance_from_bundle_center_m"],
        reference["single_conductor_field_microtesla"],
        color="#5B6573",
        linestyle="--",
        linewidth=1.6,
        label="Um condutor de 300 A",
    )
    axes[0].set_xlabel("Distancia ao centro do conjunto (m)")
    axes[0].set_ylabel("Campo magnetico RMS (microtesla)")
    axes[0].set_title("Campo externo de correntes equilibradas")
    axes[0].legend()

    axes[1].set_xlabel("Distancia ao centro do conjunto (m)")
    axes[1].set_ylabel("Campo do conjunto / campo de um condutor (%)")
    axes[1].set_title("Cancelamento do termo dominante")
    axes[1].legend()

    for axis in axes:
        axis.grid(which="both", alpha=0.25)
    figure.suptitle(
        "A soma IA + IB + IC = 0 reduz fortemente o campo distante",
        fontsize=14,
    )
    figure.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close(figure)


def _plot_screen_voltage_profile(
    profiles: pd.DataFrame,
    output_path: Path,
) -> None:
    colors = {"A": "#2E74B5", "B": "#D9822B", "C": "#2A9D8F"}
    labels = {"flat": "Plana", "trefoil": "Trifolio"}
    figure, axes = plt.subplots(1, 2, figsize=(11.5, 4.9), sharey=True)
    for axis, formation in zip(axes, FORMATIONS, strict=True):
        selected_formation = profiles[profiles["formation"] == formation]
        for source, linestyle in (("FEM", "-"), ("ATP", "--")):
            selected_source = selected_formation[
                selected_formation["source"] == source
            ]
            for phase in PHASES:
                selected_phase = selected_source[
                    selected_source["screen"] == phase
                ]
                axis.plot(
                    selected_phase["distance_m"],
                    selected_phase["voltage_magnitude_v"],
                    color=colors[phase],
                    linestyle=linestyle,
                    linewidth=2.0 if source == "FEM" else 1.6,
                    label=f"{source} S{phase}",
                )
        axis.set_xlabel("Distancia desde a extremidade aterrada (m)")
        axis.set_title(labels[formation])
        axis.grid(True, alpha=0.25)
        axis.legend(fontsize=8, ncol=2)
    axes[0].set_ylabel("Modulo Vblindagem-terra (V RMS)")
    figure.suptitle(
        "Tensao entre blindagem e terra com aterramento em uma extremidade",
        fontsize=14,
    )
    figure.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close(figure)


def _validation_rows(
    matrices: dict[str, np.ndarray],
    metrics: dict[str, FormationMetrics],
    case_results: pd.DataFrame,
) -> list[dict[str, Any]]:
    rows = []
    for formation in FORMATIONS:
        matrix = matrices[formation]
        scale = max(float(np.max(np.abs(matrix))), 1.0e-15)
        symmetry_error_percent = (
            float(np.max(np.abs(matrix - matrix.T))) / scale * 100.0
        )
        rows.append(
            {
                "validation": f"{formation}_matrix_reciprocity",
                "value": symmetry_error_percent,
                "limit": 0.001,
                "unit": "%",
                "passed": symmetry_error_percent <= 0.001,
            }
        )

    flat = matrices["flat"]
    flat_external_error_percent = (
        abs(flat[0, 0] - flat[2, 2])
        / max(abs(flat[0, 0]), abs(flat[2, 2]), 1.0e-15)
        * 100.0
    )
    rows.append(
        {
            "validation": "flat_external_self_impedance_symmetry",
            "value": flat_external_error_percent,
            "limit": 0.01,
            "unit": "%",
            "passed": flat_external_error_percent <= 0.01,
        }
    )

    trefoil = matrices["trefoil"]
    trefoil_diagonal_spread_percent = (
        float(np.max(np.abs(np.diag(trefoil) - np.mean(np.diag(trefoil)))))
        / max(float(np.mean(np.abs(np.diag(trefoil)))), 1.0e-15)
        * 100.0
    )
    rows.append(
        {
            "validation": "trefoil_diagonal_uniformity",
            "value": trefoil_diagonal_spread_percent,
            "limit": 0.01,
            "unit": "%",
            "passed": trefoil_diagonal_spread_percent <= 0.01,
        }
    )

    for formation in FORMATIONS:
        direct = case_results[
            (case_results["formation"] == formation)
            & (case_results["case_name"] == "nominal")
        ]
        if len(direct) != 1:
            raise ValueError(
                f"expected one nominal direct case for {formation}"
            )
        row = direct.iloc[0]
        direct_z1 = complex(
            float(row["resistance_ohm_per_km"]),
            float(row["reactance_ohm_per_km"]),
        )
        matrix_z1 = metrics[
            formation
        ].positive_sequence_impedance_ohm_per_km
        direct_error_percent = (
            abs(direct_z1 - matrix_z1)
            / max(abs(direct_z1), 1.0e-15)
            * 100.0
        )
        rows.append(
            {
                "validation": f"{formation}_matrix_vs_direct_z1",
                "value": direct_error_percent,
                "limit": 0.001,
                "unit": "%",
                "passed": direct_error_percent <= 0.001,
            }
        )

    for formation in FORMATIONS:
        section_matrix = metrics[formation].phase_matrix_ohm
        expected = matrices[formation] * (LENGTH_M / 1000.0)
        scaling_error = float(np.max(np.abs(section_matrix - expected)))
        rows.append(
            {
                "validation": f"{formation}_150m_scaling",
                "value": scaling_error,
                "limit": 1.0e-12,
                "unit": "ohm",
                "passed": scaling_error <= 1.0e-12,
            }
        )

    rows.append(
        {
            "validation": "manufacturer_pdf_available",
            "value": 1.0 if SOURCE_PDF.exists() else 0.0,
            "limit": 1.0,
            "unit": "boolean",
            "passed": SOURCE_PDF.exists(),
        }
    )
    for validation, path in (
        ("prysmian_baltics_pdf_available", PRYSMIAN_BALTICS_PDF),
        ("nexans_technical_guide_pdf_available", NEXANS_GUIDE_PDF),
    ):
        rows.append(
            {
                "validation": validation,
                "value": 1.0 if path.exists() else 0.0,
                "limit": 1.0,
                "unit": "boolean",
                "passed": path.exists(),
            }
        )

    for analytical_row in _analytical_reactance_rows(metrics):
        analytical_error = abs(
            float(
                analytical_row[
                    "fem_difference_percent_vs_analytical"
                ]
            )
        )
        rows.append(
            {
                "validation": (
                    f"{analytical_row['formation']}"
                    "_fem_vs_analytical_reactance"
                ),
                "value": analytical_error,
                "limit": 1.0,
                "unit": "%",
                "passed": analytical_error <= 1.0,
            }
        )
    return rows


def _write_report(
    matrices: dict[str, np.ndarray],
    metrics: dict[str, FormationMetrics],
    practical: pd.DataFrame,
    manufacturer: pd.DataFrame,
    analytical_reactance: pd.DataFrame,
    catalogue_reactance: pd.DataFrame,
    external_field: pd.DataFrame,
    screen_voltage_summary: pd.DataFrame,
    fem_atp_comparison: pd.DataFrame,
    validations: pd.DataFrame,
    case_results: pd.DataFrame,
    output_path: Path,
) -> None:
    flat = metrics["flat"]
    trefoil = metrics["trefoil"]
    comparison = compare_formation_metrics(flat, trefoil)
    length_scale = LENGTH_M / 1000.0
    flat_direct = case_results[
        (case_results["formation"] == "flat")
        & (case_results["case_name"] == "nominal")
    ].iloc[0]
    trefoil_direct = case_results[
        (case_results["formation"] == "trefoil")
        & (case_results["case_name"] == "nominal")
    ].iloc[0]

    practical_view = practical[
        [
            "metric",
            "unit",
            "flat_value",
            "trefoil_value",
            "difference_value",
            "difference_percent_vs_trefoil",
        ]
    ].copy()
    practical_view.columns = [
        "Grandeza",
        "Unidade",
        "Plana",
        "Trifolio",
        "Plana - trifolio",
        "Diferenca vs. trifolio (%)",
    ]
    manufacturer_view = manufacturer[
        [
            "parameter",
            "unit",
            "catalogue_value",
            "model_value",
            "catalogue_page",
            "model_note",
        ]
    ].copy()
    manufacturer_view.columns = [
        "Parametro",
        "Unidade",
        "Catalogo",
        "Modelo",
        "Pagina PDF",
        "Observacao",
    ]
    analytical_view = analytical_reactance[
        [
            "formation",
            "geometric_mean_distance_mm",
            "analytical_inductance_mh_per_km",
            "analytical_reactance_ohm_per_km",
            "fem_reactance_ohm_per_km",
            "fem_difference_percent_vs_analytical",
        ]
    ].copy()
    analytical_view.columns = [
        "Formacao",
        "Dm (mm)",
        "L analitica (mH/km)",
        "X analitica (ohm/km)",
        "X FEM (ohm/km)",
        "FEM vs. analitico (%)",
    ]
    catalogue_view = catalogue_reactance[
        [
            "catalogue",
            "formation",
            "frequency_hz",
            "catalogue_spacing_mm",
            "catalogue_reactance_ohm_per_km",
            "fem_reactance_at_catalogue_frequency_ohm_per_km",
            "fem_difference_percent_vs_catalogue",
        ]
    ].copy()
    catalogue_view.columns = [
        "Catalogo",
        "Formacao",
        "Frequencia (Hz)",
        "Espacamento catalogo (mm)",
        "X catalogo (ohm/km)",
        "X FEM na frequencia (ohm/km)",
        "FEM vs. catalogo (%)",
    ]
    validation_view = validations.copy()
    validation_view["passed"] = validation_view["passed"].map(
        lambda value: "sim" if bool(value) else "nao"
    )
    validation_view.columns = [
        "Validacao",
        "Valor",
        "Limite",
        "Unidade",
        "Passou",
    ]
    screen_voltage_view = screen_voltage_summary[
        [
            "source",
            "formation",
            "screen",
            "open_end_voltage_v",
        ]
    ].copy()
    screen_voltage_view.columns = [
        "Fonte",
        "Formacao",
        "Blindagem",
        "V na extremidade aberta (V)",
    ]
    fem_atp_view = fem_atp_comparison[
        [
            "formation",
            "screen",
            "fem_open_end_voltage_v",
            "atp_open_end_voltage_v",
            "difference_atp_minus_fem_v",
            "difference_percent_vs_fem",
        ]
    ].copy()
    fem_atp_view.columns = [
        "Formacao",
        "Blindagem",
        "FEM (V)",
        "ATP (V)",
        "ATP - FEM (V)",
        "Diferenca (%)",
    ]

    flat_r1_vs_rdc_percent = percent_difference(
        flat.positive_sequence_impedance_ohm_per_km.real,
        0.206,
    )
    trefoil_r1_vs_rdc_percent = percent_difference(
        trefoil.positive_sequence_impedance_ohm_per_km.real,
        0.206,
    )
    loss_difference = (
        flat.total_balanced_losses_w
        - trefoil.total_balanced_losses_w
    )
    flat_screen_ratio = float(
        flat_direct["maximum_screen_current_ratio"]
    )
    trefoil_screen_ratio = float(
        trefoil_direct["maximum_screen_current_ratio"]
    )
    flat_field_rows = external_field[
        external_field["formation"] == "flat"
    ]
    trefoil_field_rows = external_field[
        external_field["formation"] == "trefoil"
    ]
    flat_field_half_m = flat_field_rows.iloc[
        int(
            np.argmin(
                np.abs(
                    flat_field_rows[
                        "distance_from_bundle_center_m"
                    ].to_numpy()
                    - 0.5
                )
            )
        )
    ]
    trefoil_field_half_m = trefoil_field_rows.iloc[
        int(
            np.argmin(
                np.abs(
                    trefoil_field_rows[
                        "distance_from_bundle_center_m"
                    ].to_numpy()
                    - 0.5
                )
            )
        )
    ]
    flat_voltage_rise_v = -flat.average_line_drop_v
    trefoil_voltage_rise_v = -trefoil.average_line_drop_v
    additional_flat_rise_v = (
        flat_voltage_rise_v - trefoil_voltage_rise_v
    )
    additional_rise_percent = _safe_percent_difference(
        flat_voltage_rise_v,
        trefoil_voltage_rise_v,
    )
    additional_rise_vs_nominal_percent = (
        additional_flat_rise_v
        / NOMINAL_LINE_VOLTAGE_V
        * 100.0
    )
    maximum_fem_screen_voltage = float(
        screen_voltage_summary[
            screen_voltage_summary["source"] == "FEM"
        ]["open_end_voltage_v"].max()
    )
    maximum_atp_difference_percent = float(
        fem_atp_comparison["difference_percent_vs_fem"].abs().max()
    )

    report = f"""# Comparacao das matrizes de impedancia: plana e trifolio

## Resumo executivo

Foram reexecutados os modelos magnetodinamicos 2D no Gmsh/GetDP para tres
cabos Prysmian Voltalene 20/35 kV, 1x150 mm2 Al, codigo 46564537. O trecho
comparado possui 150 m, espacamento entre centros de 40 mm, frequencia de
60 Hz, temperatura eletrica de 90 C e blindagens aterradas em apenas uma
extremidade.
O dominio nominal e circular, com raio de 1,0 m e condicao `Az = 0`.

O ponto de operacao foi refeito para um banco ideal puramente capacitivo:
**300 A, fator de potencia 0 adiantado**, isto e, a corrente adianta a tensao
em 90 graus. Nessa condicao, a grandeza assinada
`V_envio - V_recebimento` e **{flat.average_line_drop_v:.6f} V na formacao
plana** e **{trefoil.average_line_drop_v:.6f} V no trifolio**. Os sinais
negativos indicam elevacao, e nao queda, da tensao no recebimento.

Expressa como elevacao positiva, o resultado e
**{flat_voltage_rise_v:.6f} V na formacao plana** e
**{trefoil_voltage_rise_v:.6f} V no trifolio**. A formacao plana acrescenta
somente **{additional_flat_rise_v:.6f} V**, ou
**{additional_rise_percent:.6f}%** da elevacao no trifolio e apenas
**{additional_rise_vs_nominal_percent:.9f}%** de 35 kV.

Na pratica, para este trecho de 150 m, a diferenca de tensao entre as
formacoes e desprezivel. A maior reatancia da formacao plana aumenta um pouco
a elevacao causada pela corrente capacitiva, mas o comprimento e curto e a
impedancia serie total continua muito pequena diante de 35 kV. O trifolio
reduz `X1` em **{abs(comparison["x1_difference_percent"]):.6f}%**, uma
diferenca relevante para parametrizacao, sem tornar sua adocao imperativa
pelo criterio de tensao neste comprimento.

## Dados do fabricante e correspondencia com o modelo

Fonte: [catalogo oficial Prysmian Voltalene 20/35 kV]({CATALOGUE_URL}).
Os dados dimensionais do item 1x150 mm2 foram retirados da pagina 7 do PDF;
a construcao da blindagem de cobre foi conferida na pagina 3.

{manufacturer_view.to_markdown(index=False)}

A resistencia de catalogo, 0,206 ohm/km, e uma resistencia CC maxima a
20 C. Ela foi usada como referencia de calibracao e corrigida termicamente
para 90 C no estudo atual. As resistencias `R1` calculadas em CA incluem
efeito pelicular, proximidade e perdas refletidas pelas blindagens: ficam
{flat_r1_vs_rdc_percent:.6f}% acima do valor CC na formacao plana e
{trefoil_r1_vs_rdc_percent:.6f}% acima no trifolio.

## Validacao independente da reatancia

O guia tecnico oficial da Nexans fornece, para cabos sem armadura metalica,
a expressao:

`L = 0,05 + 0,46 log10(Dm/r) mH/km`

e mostra `Dm = 1,26 D` para tres cabos em formacao plana e `Dm = D` para
trifolio. Aplicando essa formula ao mesmo raio condutor de 7 mm, espacamento
de 40 mm e frequencia de 60 Hz usados no FEM:

{analytical_view.round(9).to_markdown(index=False)}

As diferencas FEM versus formula analitica sao inferiores a 1%, o que
confirma que a diferenca entre as reatancias plana e trifolio e explicada
principalmente pela geometria. A formula foi retirada do
[guia tecnico de cabos de media tensao Nexans]({NEXANS_GUIDE_URL}), pagina
PDF 3, paginas impressas 4 e 5.

Foram encontrados ainda catalogos que publicam reatancia para cabos de
aluminio de 150 mm2:

{catalogue_view.round(9).to_markdown(index=False)}

O [catalogo Prysmian Group Baltics]({PRYSMIAN_BALTICS_URL}) informa, para o
AXQJ-TT Pure TSLI 12/20(24) kV 1x150/25 Al, `0,11 ohm/km` em trifolio e
`0,20 ohm/km` em formacao plana a 50 Hz; o espacamento plano declarado e
70 mm. O [catalogo online Nexans ARG16H1R12]({NEXANS_PRODUCT_URL}) informa
`0,11 ohm/km` em trifolio e `0,17 ohm/km` em formacao plana a 50 Hz, mas nao
declara nessa pagina o espacamento nem a ligacao das blindagens.

A coluna FEM da tabela foi escalada linearmente de 60 Hz para 50 Hz apenas
para permitir a leitura lado a lado. Ela **nao constitui comparacao direta**
porque o FEM usa 40 mm entre centros, enquanto o Prysmian usa 70 mm no caso
plano e os produtos de referencia possuem classe de tensao, diametro externo
e area de blindagem diferentes. Quando a formula analitica e aplicada a
geometria declarada pelo catalogo Prysmian, ela resulta em
{float(catalogue_reactance.iloc[0]["analytical_catalogue_geometry_ohm_per_km"]):.6f}
ohm/km no plano e
{float(catalogue_reactance.iloc[1]["analytical_catalogue_geometry_ohm_per_km"]):.6f}
ohm/km no trifolio, coerentes com a ordem de grandeza publicada.

![Validacao da reatancia](../figures/getdp_reactance_validation.png)

## Modelo numerico

- Formulacao: magnetodinamica 2D em frequencia, potencial vetor `A-z` com
  gradientes longitudinais de tensao.
- Frequencia e temperatura: {FREQUENCY_HZ:.0f} Hz e {TEMPERATURE_C:.0f} C.
- Operacao: 300 A, fator de potencia 0 adiantado; corrente a +90 graus.
- Malha nos condutores de aluminio e blindagens: 0,10 mm.
- Malha na isolacao e cobertura: 0,25 mm.
- Regiao de ar proxima aos cabos: 0,50 mm.
- Distancia entre centros: 40 mm; diametro externo: 39 mm.
- Raio do dominio de calculo: {OUTER_RADIUS_M:.1f} m.
- Blindagens: corrente longitudinal nula, representando aterramento em apenas
  uma extremidade e extremidade oposta aberta.
- Matriz: tres excitacoes independentes de 1 A, uma por fase; cada coluna de
  `Zabc` resulta dos tres gradientes de tensao calculados.

### Malhas

![Malha plana](../figures/getdp_mesh_flat.png)

![Malha em trifolio](../figures/getdp_mesh_trefoil.png)

### Campo magnetico

![Campo B na formacao plana](../figures/getdp_b_flat.png)

![Campo B no trifolio](../figures/getdp_b_trefoil.png)

### Campo externo e circuito trifasico adjacente

Em regime trifasico equilibrado, `IA + IB + IC = 0`. Assim, o termo dominante
do campo de um condutor isolado, que decai aproximadamente com `1/r`, e
cancelado no campo distante do conjunto. O residuo do agrupamento decai mais
rapidamente e a interferencia magnetica sobre outro circuito equilibrado
tende a ser pequena quando a distancia entre os conjuntos e grande em
relacao aos 40 mm entre fases.

No calculo idealizado por condutores retilineos infinitos, a aproximadamente
0,5 m do centro do conjunto, o campo equilibrado corresponde a
{float(flat_field_half_m["balanced_to_single_percent"]):.3f}% do campo de um
unico condutor na formacao plana e
{float(trefoil_field_half_m["balanced_to_single_percent"]):.3f}% no
trifolio.

![Campo externo equilibrado](../figures/getdp_balanced_external_field.png)

O campo nao e rigorosamente zero. Circuitos muito proximos, trechos paralelos
longos, assimetrias geometricas, harmonicos, correntes de blindagem,
desequilibrios e faltas podem produzir acoplamento mutuo relevante. Portanto,
a conclusao correta e de **forte cancelamento em operacao normal
equilibrada**, e nao de ausencia universal de interferencia.

### Densidade de corrente

![Densidade de corrente na formacao plana](../figures/getdp_j_flat.png)

![Densidade de corrente no trifolio](../figures/getdp_j_trefoil.png)

## Matriz completa Zabc

As linhas representam os gradientes de tensao de A, B e C; as colunas
representam a fase excitada. As unidades sao ohm/km.

### Formacao plana, por km

{_matrix_markdown(matrices["flat"], PHASES)}

### Formacao plana, trecho de 150 m

{_matrix_markdown(matrices["flat"], PHASES, scale=length_scale)}

### Trifolio, por km

{_matrix_markdown(matrices["trefoil"], PHASES)}

### Trifolio, trecho de 150 m

{_matrix_markdown(matrices["trefoil"], PHASES, scale=length_scale)}

![Mapa de resistencias](../figures/getdp_rabc_heatmaps.png)

![Mapa de reatancias](../figures/getdp_xabc_heatmaps.png)

![Mapa dos modulos](../figures/getdp_zabc_magnitude_heatmaps.png)

Na formacao plana, `ZAA` e `ZCC` sao praticamente iguais, como exige a
simetria geometrica. A fase central possui impedancia propria diferente.
No trifolio, as tres diagonais e os tres acoplamentos ficam praticamente
uniformes.

## Matriz completa Z012

Mesmo em uma geometria nao transposta, a transformacao matricial completa
`Z012 = inverse(T) Zabc T` deve ser preservada: os termos fora da diagonal
quantificam o acoplamento entre sequencias.

### Formacao plana, por km

{_matrix_markdown(flat.sequence_matrix_ohm_per_km, SEQUENCES)}

### Formacao plana, trecho de 150 m

{_matrix_markdown(flat.sequence_matrix_ohm_per_km, SEQUENCES, scale=length_scale)}

### Trifolio, por km

{_matrix_markdown(trefoil.sequence_matrix_ohm_per_km, SEQUENCES)}

### Trifolio, trecho de 150 m

{_matrix_markdown(trefoil.sequence_matrix_ohm_per_km, SEQUENCES, scale=length_scale)}

Os termos de sequencia positiva sao:

- plana: `Z1 = {_format_complex(flat.positive_sequence_impedance_ohm_per_km, 9)} ohm/km`;
- trifolio: `Z1 = {_format_complex(trefoil.positive_sequence_impedance_ohm_per_km, 9)} ohm/km`.

## Comparacao pratica para 150 m

{practical_view.round(9).to_markdown(index=False)}

![Comparacao pratica](../figures/getdp_formation_practical_comparison.png)

Na tabela, `Queda media` conserva a convencao assinada
`V_envio - V_recebimento`. Por isso, os valores negativos representam
elevacao da tensao no recebimento. Em modulo, as elevacoes sao
{flat_voltage_rise_v:.6f} V na formacao plana e
{trefoil_voltage_rise_v:.6f} V no trifolio. O calculo usa a matriz completa
no dominio de fases; nao e apenas a aproximacao escalar por `R1` e `X1`.

As perdas Joule totais, incluindo condutores e blindagens, sao
{flat.total_balanced_losses_w:.3f} W na formacao plana e
{trefoil.total_balanced_losses_w:.3f} W no trifolio. A diferenca e
{loss_difference:.3f} W, ou
{comparison["loss_difference_percent"]:.6f}% com o trifolio como referencia.
As maiores correntes de blindagem por ampere de fase sao
{flat_screen_ratio:.9f} A/A e {trefoil_screen_ratio:.9f} A/A,
respectivamente.

## Tensao blindagem-terra e comparacao ATP

Para representar a blindagem aterrada em apenas uma extremidade, a corrente
longitudinal da blindagem foi imposta como zero no FEM. O gradiente de tensao
obtido em cada blindagem foi integrado linearmente de `x = 0`, extremidade
aterrada, ate `x = {LENGTH_M:.0f} m`, extremidade aberta. O mesmo procedimento
foi aplicado a matriz 6x6 calculada pelo ATP `CABLE PARAMETERS`, mantendo as
correntes das blindagens iguais a zero.

{screen_voltage_view.round(6).to_markdown(index=False)}

![Tensao blindagem-terra](../figures/screen_voltage_to_ground_profile.png)

Na extremidade aberta, a maior tensao FEM entre blindagem e terra e
{maximum_fem_screen_voltage:.6f} V RMS. A comparacao direta ATP versus FEM para
os mesmos 150 m, 300 A, 60 Hz e 90 C e:

{fem_atp_view.round(6).to_markdown(index=False)}

A maior diferenca percentual ATP versus FEM nesse indicador e
{maximum_atp_difference_percent:.6f}%. As diferencas refletem as hipoteses
distintas de retorno e parametrizacao de cabo: o ATP inclui o solo homogeneo
do `CABLE PARAMETERS`, enquanto o FEM 2D usa a fronteira magnetica externa como
referencia do dominio.

## Validacao

{validation_view.to_markdown(index=False)}

Todos os criterios acima devem resultar em `sim`. A reproducao do caso
equilibrado direto pela matriz completa confirma a consistencia entre as
excitacoes de base e o calculo de sequencia positiva.

## Limites de interpretacao

Os elementos absolutos de `Zabc` e, principalmente, `Z0` dependem da
referencia magnetica na fronteira externa. Este modelo nao inclui solo nem
um caminho explicito de retorno pela terra. Por isso, a matriz e adequada
para a comparacao controlada entre as duas geometrias com o mesmo dominio e
para sequencia positiva, mas nao deve ser usada como parametro definitivo de
sequencia zero ou aterramento.

O estudo tambem nao e termico: as perdas permitem comparar as formacoes, mas
nao substituem um calculo de ampacidade, temperatura de operacao ou IEC 60287.

## Conclusao

A matriz completa confirma a simetria fisica esperada. Na formacao plana, as
fases externas A e C possuem impedancias proprias praticamente iguais e a
fase B difere por ocupar a posicao central. No trifolio, as diagonais e os
acoplamentos ficam praticamente uniformes.

Com a carga puramente capacitiva, a corrente adiantada interage com a
reatancia indutiva serie dos cabos e produz elevacao de tensao no
recebimento. Como a formacao plana possui `X1` maior, sua elevacao e um pouco
maior: {flat_voltage_rise_v:.6f} V contra {trefoil_voltage_rise_v:.6f} V.
Ainda assim, a diferenca absoluta entre as formacoes e de apenas
{additional_flat_rise_v:.6f} V em 150 m, equivalente a
{additional_rise_vs_nominal_percent:.9f}% da tensao de 35 kV.

Assim, **nao e imperativa a instalacao em trifolio para o comprimento de
150 m quando o criterio analisado e a variacao de tensao**. A formacao plana
pode ser tecnicamente aceitavel para alimentar o banco de capacitores, desde
que sejam atendidos os requisitos de ampacidade, temperatura, espacamento,
raio de curvatura, esforcos eletrodinamicos, instalacao mecanica e
recomendacoes do fabricante.

Isso nao significa que as formacoes sejam eletricamente identicas. O
trifolio reduz a reatancia de sequencia positiva, o modulo de `Z1` e a maior
corrente induzida nas blindagens. Essas vantagens podem justificar sua
adocao por criterios termicos, magneticos, construtivos, de perdas, de
forcas de curto-circuito ou de padronizacao da instalacao. Tais criterios
devem ser verificados em estudos especificos e nao sao substituidos por esta
comparacao magnetodinamica.

As reatancias FEM foram confirmadas pela expressao analitica publicada pela
Nexans para a mesma geometria, com diferencas inferiores a 1%. Os valores de
catalogos Prysmian e Nexans permanecem na mesma ordem de grandeza, mas nao
devem ser usados como substitutos diretos porque adotam 50 Hz, outros
espacamentos e outras construcoes de blindagem e isolacao.

Um segundo conjunto trifasico equilibrado ao lado deste tende a produzir
pouca interferencia magnetica em operacao normal quando a separacao entre os
conjuntos e suficientemente maior que o passo entre fases. Isso ocorre
porque `IA + IB + IC = 0` cancela o termo dominante do campo distante.
Entretanto, o campo residual nao e exatamente zero; a interferencia deve ser
reavaliada para circuitos muito proximos, paralelismo longo, desequilibrio,
harmonicos ou faltas.

Para a decisao pratica deste trecho, a recomendacao e tratar o trifolio como
uma opcao de otimizacao, e nao como uma exigencia decorrente da queda ou
elevacao de tensao. A escolha final deve considerar conjuntamente o arranjo
fisico disponivel, a verificacao termica e as condicoes reais de ligacao das
blindagens.

## Arquivos reproduziveis

- Matrizes `Zabc`: `outputs/data/getdp_formation_matrix_comparison.csv`.
- Matrizes `Z012`: `outputs/data/getdp_formation_sequence_comparison.csv`.
- Indicadores praticos: `outputs/data/getdp_formation_practical_comparison.csv`.
- Dados de fabricante: `outputs/data/getdp_manufacturer_comparison.csv`.
- Validacao analitica: `outputs/data/getdp_reactance_analytical_validation.csv`.
- Comparacao com catalogos: `outputs/data/getdp_reactance_catalogue_comparison.csv`.
- Campo externo equilibrado: `outputs/data/getdp_balanced_external_field_profile.csv`.
- Perfil FEM da tensao blindagem-terra: `outputs/data/getdp_screen_voltage_profile.csv`.
- Perfil ATP da tensao blindagem-terra: `outputs/data/atp_screen_voltage_profile.csv`.
- Comparacao ATP versus FEM: `outputs/data/fem_atp_single_point_comparison.csv`.
- Validacoes: `outputs/data/getdp_formation_comparison_validation.csv`.

Execute tudo novamente com:

`python scripts/run_getdp_formation_comparison.py`

Para apenas recompor tabelas, figuras e relatorio a partir das solucoes
existentes:

`python scripts/run_getdp_formation_comparison.py --reuse-existing`
"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(report, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Compare complete Gmsh/GetDP impedance matrices for flat and "
            "trefoil cable formations over 150 m."
        )
    )
    parser.add_argument(
        "--reuse-existing",
        action="store_true",
        help="Reuse existing meshes and GetDP scalar/field outputs.",
    )
    args = parser.parse_args()

    _run_source_studies(reuse_existing=args.reuse_existing)

    matrices = {
        formation: _load_nominal_matrix(formation)
        for formation in FORMATIONS
    }
    metrics = {
        formation: calculate_formation_metrics(
            matrices[formation],
            length_m=LENGTH_M,
            current_a=CURRENT_A,
            power_factor=POWER_FACTOR,
            power_factor_mode=POWER_FACTOR_MODE,
            nominal_line_voltage_v=NOMINAL_LINE_VOLTAGE_V,
        )
        for formation in FORMATIONS
    }
    case_results = pd.read_csv(DATA_DIR / "getdp_case_results.csv")
    nominal_cases = {
        formation: case_results[
            (case_results["formation"] == formation)
            & (case_results["case_name"] == "nominal")
        ].iloc[0]
        for formation in FORMATIONS
    }
    flat_screen_ratio = float(
        nominal_cases["flat"]["maximum_screen_current_ratio"]
    )
    trefoil_screen_ratio = float(
        nominal_cases["trefoil"]["maximum_screen_current_ratio"]
    )

    matrix_frame = pd.DataFrame(
        matrix_comparison_rows(
            matrices["flat"],
            matrices["trefoil"],
            length_m=LENGTH_M,
        )
    )
    sequence_frame = pd.DataFrame(_sequence_rows(metrics))
    practical_frame = pd.DataFrame(
        practical_comparison_rows(
            metrics["flat"],
            metrics["trefoil"],
            flat_screen_current_ratio=flat_screen_ratio,
            trefoil_screen_current_ratio=trefoil_screen_ratio,
        )
    )
    manufacturer_frame = pd.DataFrame(
        _manufacturer_rows(metrics["flat"], metrics["trefoil"])
    )
    analytical_reactance_frame = pd.DataFrame(
        _analytical_reactance_rows(metrics)
    )
    catalogue_reactance_frame = pd.DataFrame(
        _catalogue_reactance_rows(metrics)
    )
    external_field_frame = pd.DataFrame(_external_field_rows())
    fem_screen_profile_rows, fem_screen_summary_rows = (
        _fem_screen_voltage_rows()
    )
    fem_screen_profile_frame = pd.DataFrame(fem_screen_profile_rows)
    fem_screen_summary_frame = pd.DataFrame(fem_screen_summary_rows)
    atp_screen_profile_frame = pd.read_csv(
        DATA_DIR / "atp_screen_voltage_profile.csv"
    )
    atp_screen_summary_frame = pd.read_csv(
        DATA_DIR / "atp_single_point_open_end_summary.csv"
    )
    screen_voltage_profile_frame = pd.concat(
        [fem_screen_profile_frame, atp_screen_profile_frame],
        ignore_index=True,
    )
    screen_voltage_summary_frame = pd.concat(
        [fem_screen_summary_frame, atp_screen_summary_frame],
        ignore_index=True,
    )
    fem_atp_comparison_frame = pd.DataFrame(
        fem_atp_comparison_rows(
            fem_open_end_magnitudes=_open_end_magnitude_lookup(
                fem_screen_summary_frame
            ),
            atp_open_end_magnitudes=_open_end_magnitude_lookup(
                atp_screen_summary_frame
            ),
        )
    )
    validation_frame = pd.DataFrame(
        _validation_rows(matrices, metrics, case_results)
    )

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    matrix_frame.to_csv(
        DATA_DIR / "getdp_formation_matrix_comparison.csv",
        index=False,
    )
    sequence_frame.to_csv(
        DATA_DIR / "getdp_formation_sequence_comparison.csv",
        index=False,
    )
    practical_frame.to_csv(
        DATA_DIR / "getdp_formation_practical_comparison.csv",
        index=False,
    )
    manufacturer_frame.to_csv(
        DATA_DIR / "getdp_manufacturer_comparison.csv",
        index=False,
    )
    analytical_reactance_frame.to_csv(
        DATA_DIR / "getdp_reactance_analytical_validation.csv",
        index=False,
    )
    catalogue_reactance_frame.to_csv(
        DATA_DIR / "getdp_reactance_catalogue_comparison.csv",
        index=False,
    )
    external_field_frame.to_csv(
        DATA_DIR / "getdp_balanced_external_field_profile.csv",
        index=False,
    )
    fem_screen_profile_frame.to_csv(
        DATA_DIR / "getdp_screen_voltage_profile.csv",
        index=False,
    )
    fem_screen_summary_frame.to_csv(
        DATA_DIR / "getdp_single_point_open_end_summary.csv",
        index=False,
    )
    screen_voltage_summary_frame.to_csv(
        DATA_DIR / "single_point_open_end_summary.csv",
        index=False,
    )
    fem_atp_comparison_frame.to_csv(
        DATA_DIR / "fem_atp_single_point_comparison.csv",
        index=False,
    )
    validation_frame.to_csv(
        DATA_DIR / "getdp_formation_comparison_validation.csv",
        index=False,
    )

    _plot_magnitude_heatmaps(
        matrices,
        FIGURE_DIR / "getdp_zabc_magnitude_heatmaps.png",
    )
    _plot_practical_comparison(
        metrics["flat"],
        metrics["trefoil"],
        flat_screen_ratio=flat_screen_ratio,
        trefoil_screen_ratio=trefoil_screen_ratio,
        output_path=(
            FIGURE_DIR / "getdp_formation_practical_comparison.png"
        ),
    )
    _plot_reactance_validation(
        analytical_reactance_frame,
        catalogue_reactance_frame,
        FIGURE_DIR / "getdp_reactance_validation.png",
    )
    _plot_external_field(
        external_field_frame,
        FIGURE_DIR / "getdp_balanced_external_field.png",
    )
    _plot_screen_voltage_profile(
        screen_voltage_profile_frame,
        FIGURE_DIR / "screen_voltage_to_ground_profile.png",
    )
    _write_report(
        matrices,
        metrics,
        practical_frame,
        manufacturer_frame,
        analytical_reactance_frame,
        catalogue_reactance_frame,
        external_field_frame,
        screen_voltage_summary_frame,
        fem_atp_comparison_frame,
        validation_frame,
        case_results,
        REPORT_DIR / "flat_vs_trefoil_matrix_150m_report.md",
    )

    failed = validation_frame[~validation_frame["passed"]]
    if not failed.empty:
        names = ", ".join(str(value) for value in failed["validation"])
        raise RuntimeError(f"comparison validations failed: {names}")

    comparison = compare_formation_metrics(
        metrics["flat"],
        metrics["trefoil"],
    )
    print(
        "Flat Z1: "
        f"{_format_complex(metrics['flat'].positive_sequence_impedance_ohm_per_km, 9)} "
        "ohm/km"
    )
    print(
        "Trefoil Z1: "
        f"{_format_complex(metrics['trefoil'].positive_sequence_impedance_ohm_per_km, 9)} "
        "ohm/km"
    )
    print(
        "Signed voltage change Vsend - Vreceive, flat/trefoil: "
        f"{metrics['flat'].average_line_drop_v:.6f} / "
        f"{metrics['trefoil'].average_line_drop_v:.6f} V"
    )
    flat_rise_v = -metrics["flat"].average_line_drop_v
    trefoil_rise_v = -metrics["trefoil"].average_line_drop_v
    rise_difference_v = flat_rise_v - trefoil_rise_v
    print(
        "Receiving-end voltage rise, flat/trefoil: "
        f"{flat_rise_v:.6f} / {trefoil_rise_v:.6f} V"
    )
    print(
        "Additional flat-formation rise: "
        f"{rise_difference_v:.6f} V "
        f"({_safe_percent_difference(flat_rise_v, trefoil_rise_v):.6f}% "
        "of trefoil rise; "
        f"{rise_difference_v / NOMINAL_LINE_VOLTAGE_V * 100.0:.9f}% "
        "of 35 kV)"
    )
    print(
        "Report: "
        f"{REPORT_DIR / 'flat_vs_trefoil_matrix_150m_report.md'}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
