from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = PROJECT_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from cable_fem.atp import (
    AtpStudyResults,
    balanced_positive_phase_currents,
    build_cable_parameters_deck,
    calibrated_core_resistivity_ohm_m,
    conductor_resistivity_ohm_m,
    copper_resistivity_ohm_m,
    equivalent_screen_outer_radius_m,
    grounded_screen_currents,
    kron_reduce_grounded_screens,
    load_atp_settings,
    matrix_to_serializable,
    parse_total_impedance_matrix,
    phasor_to_dict,
    run_atp_deck,
    sequence_impedance_matrix,
    single_point_screen_voltage_gradients,
    write_json,
    write_matrix_csv,
    write_sequence_csv,
    zero_sequence_phase_currents,
)
from cable_fem.geometry import cable_centres
from cable_fem.models import load_system_spec
from cable_fem.single_point_bonding import (
    calculate_screen_voltage_profile,
    screen_voltage_profile_rows,
)


FORMATIONS = ("flat", "trefoil")
PHASES = ("A", "B", "C")
FREQUENCY_HZ = 60.0
TEMPERATURE_C = 90.0
LENGTH_M = 150.0
CURRENT_A = 300.0
POWER_FACTOR = 0.0
POWER_FACTOR_MODE = "leading"


def _write_geometry_plot(output_path: Path, config_path: Path) -> None:
    system = load_system_spec(config_path)
    centres = cable_centres(system)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(7.0, 3.2))
    for centre in centres:
        circle = plt.Circle(
            (centre.x_m * 1000.0, 0.0),
            system.cable.overall_radius_m * 1000.0,
            fill=False,
            linewidth=2.0,
            color="#1f77b4",
        )
        conductor = plt.Circle(
            (centre.x_m * 1000.0, 0.0),
            system.cable.conductor_radius_m * 1000.0,
            fill=True,
            alpha=0.25,
            color="#ff7f0e",
        )
        ax.add_patch(circle)
        ax.add_patch(conductor)
        ax.text(
            centre.x_m * 1000.0,
            0.0,
            centre.phase,
            ha="center",
            va="center",
            fontsize=12,
            weight="bold",
        )

    pitch_mm = system.cable_pitch_m * 1000.0
    ax.annotate(
        f"{pitch_mm:.1f} mm",
        xy=(centres[0].x_m * 1000.0, -28.0),
        xytext=(centres[1].x_m * 1000.0, -28.0),
        arrowprops={"arrowstyle": "<->", "linewidth": 1.2},
        ha="center",
        va="center",
    )
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("x (mm)")
    ax.set_ylabel("y (mm)")
    ax.set_title("Formacao plana - cabos praticamente encostados")
    ax.grid(True, alpha=0.25)
    ax.set_xlim((centres[0].x_m - 0.035) * 1000.0, (centres[-1].x_m + 0.035) * 1000.0)
    ax.set_ylim(-40.0, 40.0)
    fig.tight_layout()
    fig.savefig(output_path, dpi=220)
    plt.close(fig)


def _write_screen_currents_csv(
    output_path: Path,
    positive_currents: np.ndarray,
    zero_currents: np.ndarray,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        handle.write("case,screen,current_real_a,current_imag_a,magnitude_a,angle_deg\n")
        for case_name, currents in (
            ("positive_sequence_1a", positive_currents),
            ("zero_sequence_1a", zero_currents),
        ):
            for index, value in enumerate(currents, start=1):
                phasor = phasor_to_dict(complex(value))
                handle.write(
                    f"{case_name},S{index},"
                    f"{phasor['real']:.9g},{phasor['imag']:.9g},"
                    f"{phasor['magnitude']:.9g},{phasor['angle_deg']:.9g}\n"
                )


def _write_profile_csv(
    output_path: Path,
    rows: list[dict[str, float | str]],
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    headers = [
        "source",
        "formation",
        "screen",
        "distance_m",
        "voltage_real_v",
        "voltage_imag_v",
        "voltage_magnitude_v",
        "voltage_angle_deg",
    ]
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        handle.write(",".join(headers) + "\n")
        for row in rows:
            handle.write(
                ",".join(str(row[header]) for header in headers) + "\n"
            )


def _write_open_end_summary_csv(
    output_path: Path,
    summaries: list[dict[str, float | str]],
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    headers = [
        "source",
        "formation",
        "screen",
        "open_end_voltage_v",
        "length_m",
        "current_a",
        "power_factor",
        "power_factor_mode",
        "temperature_deg_c",
    ]
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        handle.write(",".join(headers) + "\n")
        for row in summaries:
            handle.write(
                ",".join(str(row[header]) for header in headers) + "\n"
            )


def _write_report(
    output_path: Path,
    config_path: Path,
    results: AtpStudyResults,
    generated_files: dict[str, str],
) -> None:
    system = load_system_spec(config_path)
    settings = load_atp_settings(config_path)
    centres = cable_centres(system)
    screen_outer_radius_m = equivalent_screen_outer_radius_m(system)
    screen_thickness_mm = (
        screen_outer_radius_m - system.cable.insulation_outer_radius_m
    ) * 1000.0
    pitch_mm = system.cable_pitch_m * 1000.0
    z1 = results.z1_ohm_per_km
    z0 = results.z0_ohm_per_km

    matrix_lines = []
    for row in results.grounded_phase_matrix_ohm_per_km:
        entries = [
            f"{complex(value).real:.6f} + j{complex(value).imag:.6f}"
            for value in row
        ]
        matrix_lines.append("| " + " | ".join(entries) + " |")

    report = f"""# Estudo ATP - impedancia distribuida de tres cabos 20/35 kV

## Fonte do cabo

O cabo escolhido foi o Prysmian Voltalene 20/35 kV aluminio unipolar, part number 46564537. A tabela do catalogo informa, para 150 mm2: diametro nominal do condutor 14,0 mm, espessura nominal da isolacao 8,8 mm, diametro sobre isolacao 33,1 mm, diametro externo 39,0 mm, massa aproximada 1500 kg/km e Rcc a 20 graus Celsius de 0,206 ohm/km.

Fonte: https://latam.prysmian.com/sites/latam.prysmian.com/files/media/documents/MV_003_02_PT_Voltalene_XLPE_90.pdf

## Geometria usada

- Formacao plana horizontal ABC.
- Diametro externo do cabo: {system.cable.overall_diameter_m * 1000.0:.1f} mm.
- Folga entre coberturas: {system.cable_clearance_m * 1000.0:.1f} mm.
- Distancia centro-centro entre cabos adjacentes: {pitch_mm:.1f} mm.
- Profundidade assumida ate o centro do cabo: {settings.burial_depth_m:.3f} m.
- Resistividade do solo assumida: {settings.earth_resistivity_ohm_m:.1f} ohm.m.
- Blindagem metalica: 6 mm2 de fios de cobre, representada no ATP por anel condutor equivalente de {screen_thickness_mm:.4f} mm de espessura radial.

## Modelo ATP

Foi usada a rotina `CABLE PARAMETERS` do ATP/EMTP. Cada cabo foi modelado como cabo coaxial com dois condutores longitudinais: alma de aluminio e blindagem metalica de cobre. O caso de comparacao com o FEM usa a matriz completa 6x6 sem reducao das blindagens; a condicao de blindagem aterrada em apenas uma extremidade e obtida impondo corrente longitudinal nula na blindagem e integrando o gradiente de tensao calculado.

A resistividade efetiva do aluminio foi calibrada para reproduzir a resistencia de catalogo com o diametro compacto informado:

- rho Al efetivo a 90 C: {conductor_resistivity_ohm_m(system, TEMPERATURE_C):.6e} ohm.m.
- rho Cu usado na blindagem a 90 C: {copper_resistivity_ohm_m(settings, TEMPERATURE_C):.6e} ohm.m.

## Matriz de impedancia de fase

Valores em ohm/km, matriz `Zabc` reduzida com blindagens aterradas:

| A | B | C |
|---:|---:|---:|
{chr(10).join(matrix_lines)}

## Componentes de sequencia

- Z1 = {z1.real:.6f} + j{z1.imag:.6f} ohm/km.
- R1 = {z1.real:.6f} ohm/km.
- X1 = {z1.imag:.6f} ohm/km.
- Z0 = {z0.real:.6f} + j{z0.imag:.6f} ohm/km.
- R0 = {z0.real:.6f} ohm/km.
- X0 = {z0.imag:.6f} ohm/km.

Como a formacao plana nao e perfeitamente transposta, a matriz em componentes simetricas tem pequenos termos fora da diagonal. Os valores acima sao as entradas diagonais `Z11` e `Z00` da transformacao de sequencia.

## Correntes induzidas nas blindagens

Para corrente positiva balanceada de 1 A RMS por fase, as correntes calculadas nas blindagens aterradas sao:

- SA: {abs(results.screen_currents_for_positive_sequence_a[0]):.6f} A.
- SB: {abs(results.screen_currents_for_positive_sequence_a[1]):.6f} A.
- SC: {abs(results.screen_currents_for_positive_sequence_a[2]):.6f} A.

Para corrente zero-sequencia de 1 A RMS por fase, as correntes de blindagem ficam muito maiores:

- SA: {abs(results.screen_currents_for_zero_sequence_a[0]):.6f} A.
- SB: {abs(results.screen_currents_for_zero_sequence_a[1]):.6f} A.
- SC: {abs(results.screen_currents_for_zero_sequence_a[2]):.6f} A.

## Arquivos gerados

- Deck ATP aterrado: `{generated_files['grounded_deck']}`
- Listagem ATP aterrada: `{generated_files['grounded_listing']}`
- Deck ATP completo 6x6: `{generated_files['full_deck']}`
- Matriz de impedancia: `{generated_files['matrix_csv']}`
- Componentes de sequencia: `{generated_files['sequence_csv']}`
- Correntes nas blindagens: `{generated_files['screen_currents_csv']}`
- JSON consolidado: `{generated_files['json']}`
- Figura de geometria: `{generated_files['geometry_png']}`

## Limitacoes

- A profundidade de 1,0 m e a resistividade do solo de 100 ohm.m foram assumidas porque nao foram especificadas no pedido.
- A blindagem de fios foi convertida para um anel continuo com a mesma area axial de cobre; o ATP nao representa a helice discreta dos fios neste deck.
- O resultado de zero-sequencia depende fortemente do solo, profundidade e aterramento real das extremidades.
- O estudo e por unidade de comprimento, em regime senoidal de 60 Hz, e nao inclui terminais, emendas, transposicao, cross-bonding ou trechos com geometria diferente.
"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(report, encoding="utf-8")


def run_study(config_path: Path, output_root: Path) -> AtpStudyResults:
    system = load_system_spec(config_path)
    settings = load_atp_settings(config_path)

    atp_output_dir = output_root / "atp"
    data_output_dir = output_root / "data"
    figure_output_dir = output_root / "figures"
    report_output_dir = output_root / "reports"

    first_results: AtpStudyResults | None = None
    profile_rows: list[dict[str, float | str]] = []
    open_end_summaries: list[dict[str, float | str]] = []
    generated_by_formation: dict[str, dict[str, str]] = {}
    single_end_phase_matrices: dict[str, np.ndarray] = {}
    single_end_sequence_matrices: dict[str, np.ndarray] = {}

    for formation in FORMATIONS:
        grounded_deck = build_cable_parameters_deck(
            system,
            settings,
            grounded_screens=True,
            formation=formation,
            temperature_deg_c=TEMPERATURE_C,
        )
        full_deck = build_cable_parameters_deck(
            system,
            settings,
            grounded_screens=False,
            formation=formation,
            temperature_deg_c=TEMPERATURE_C,
        )

        case_prefix = f"{formation}_cables_20_35kv_150al_90c"
        grounded_artifacts = run_atp_deck(
            grounded_deck,
            case_name=f"{case_prefix}_grounded_screens",
            output_dir=atp_output_dir,
        )
        full_artifacts = run_atp_deck(
            full_deck,
            case_name=f"{case_prefix}_full_6x6",
            output_dir=atp_output_dir,
        )

        grounded_matrix = parse_total_impedance_matrix(
            grounded_artifacts.listing_path
        )
        full_matrix = parse_total_impedance_matrix(full_artifacts.listing_path)
        reduced_from_full = kron_reduce_grounded_screens(full_matrix)
        if not np.allclose(
            grounded_matrix,
            reduced_from_full,
            rtol=5.0e-4,
            atol=5.0e-9,
        ):
            raise RuntimeError(
                f"ATP grounded matrix does not match Kron reduction for {formation}"
            )

        single_end_matrix = full_matrix[:3, :3]
        single_end_phase_matrices[formation] = single_end_matrix
        single_end_sequence_matrices[formation] = sequence_impedance_matrix(
            single_end_matrix
        )
        sequence_matrix = sequence_impedance_matrix(grounded_matrix)
        positive_screen_currents = grounded_screen_currents(
            full_matrix,
            balanced_positive_phase_currents(1.0),
        )
        zero_screen_currents = grounded_screen_currents(
            full_matrix,
            zero_sequence_phase_currents(1.0),
        )
        screen_gradients = single_point_screen_voltage_gradients(
            full_matrix,
            balanced_positive_phase_currents(1.0),
        )
        profile = calculate_screen_voltage_profile(
            {
                phase: complex(screen_gradients[index])
                for index, phase in enumerate(PHASES)
            },
            length_m=LENGTH_M,
            current_a=CURRENT_A,
            power_factor=POWER_FACTOR,
            power_factor_mode=POWER_FACTOR_MODE,
        )
        profile_rows.extend(
            screen_voltage_profile_rows(
                profile,
                formation=formation,
                source="ATP",
            )
        )
        for phase, voltage in profile.open_end_magnitudes_v.items():
            open_end_summaries.append(
                {
                    "source": "ATP",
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

        results = AtpStudyResults(
            grounded_phase_matrix_ohm_per_m=grounded_matrix,
            full_conductor_matrix_ohm_per_m=full_matrix,
            sequence_matrix_ohm_per_m=sequence_matrix,
            screen_currents_for_positive_sequence_a=positive_screen_currents,
            screen_currents_for_zero_sequence_a=zero_screen_currents,
        )
        if first_results is None:
            first_results = results

        generated_by_formation[formation] = {
            "grounded_deck": str(grounded_artifacts.deck_path),
            "grounded_listing": str(grounded_artifacts.listing_path),
            "full_deck": str(full_artifacts.deck_path),
            "full_listing": str(full_artifacts.listing_path),
        }

    if first_results is None:
        raise RuntimeError("ATP study produced no results")

    results = first_results

    matrix_csv = data_output_dir / "phase_impedance_matrix_grounded_screens.csv"
    sequence_csv = data_output_dir / "sequence_impedance_matrix_grounded_screens.csv"
    single_end_matrix_csv = data_output_dir / "atp_phase_impedance_matrix_single_end.csv"
    single_end_sequence_csv = data_output_dir / "atp_sequence_impedance_matrix_single_end.csv"
    screen_profile_csv = data_output_dir / "atp_screen_voltage_profile.csv"
    open_end_summary_csv = data_output_dir / "atp_single_point_open_end_summary.csv"
    screen_currents_csv = data_output_dir / "screen_currents_grounded_screens.csv"
    json_path = data_output_dir / "study_results.json"
    geometry_png = figure_output_dir / "flat_formation_geometry.png"
    report_path = report_output_dir / "flat_cable_impedance_report.md"

    write_matrix_csv(matrix_csv, results.grounded_phase_matrix_ohm_per_m, ["A", "B", "C"])
    write_sequence_csv(sequence_csv, results.sequence_matrix_ohm_per_m)
    for formation in FORMATIONS:
        write_matrix_csv(
            data_output_dir / f"atp_phase_impedance_matrix_single_end_{formation}.csv",
            single_end_phase_matrices[formation],
            ["A", "B", "C"],
        )
        write_sequence_csv(
            data_output_dir / f"atp_sequence_impedance_matrix_single_end_{formation}.csv",
            single_end_sequence_matrices[formation],
        )
    write_matrix_csv(
        single_end_matrix_csv,
        single_end_phase_matrices["flat"],
        ["A", "B", "C"],
    )
    write_sequence_csv(single_end_sequence_csv, single_end_sequence_matrices["flat"])
    _write_profile_csv(screen_profile_csv, profile_rows)
    _write_open_end_summary_csv(open_end_summary_csv, open_end_summaries)
    _write_screen_currents_csv(
        screen_currents_csv,
        results.screen_currents_for_positive_sequence_a,
        results.screen_currents_for_zero_sequence_a,
    )
    _write_geometry_plot(geometry_png, config_path)

    payload = {
        "cable": {
            "product_name": system.cable.product_name,
            "part_number": system.cable.part_number,
            "conductor_area_mm2": system.cable.conductor_area_m2 * 1.0e6,
            "conductor_diameter_mm": system.cable.conductor_diameter_m * 1000.0,
            "insulation_outer_diameter_mm": system.cable.insulation_outer_diameter_m
            * 1000.0,
            "overall_diameter_mm": system.cable.overall_diameter_m * 1000.0,
            "screen_area_mm2": system.cable.screen_area_m2 * 1.0e6,
            "dc_resistance_20_ohm_per_km": system.cable.dc_resistance_20_ohm_per_m
            * 1000.0,
        },
        "assumptions": {
            "frequency_hz": system.frequency_hz,
            "temperature_deg_c": TEMPERATURE_C,
            "earth_resistivity_ohm_m": settings.earth_resistivity_ohm_m,
            "burial_depth_m": settings.burial_depth_m,
            "cable_clearance_mm": system.cable_clearance_m * 1000.0,
            "centre_spacing_mm": system.cable_pitch_m * 1000.0,
            "screen_grounding": settings.screen_grounding,
            "screen_outer_radius_mm": equivalent_screen_outer_radius_m(system)
            * 1000.0,
        },
        "z_phase_ohm_per_km": matrix_to_serializable(
            results.grounded_phase_matrix_ohm_per_km
        ),
        "z_sequence_ohm_per_km": matrix_to_serializable(
            results.sequence_matrix_ohm_per_km
        ),
        "single_end_open_end_screen_voltage_v": open_end_summaries,
        "generated_by_formation": generated_by_formation,
        "z1_ohm_per_km": phasor_to_dict(results.z1_ohm_per_km),
        "z0_ohm_per_km": phasor_to_dict(results.z0_ohm_per_km),
        "screen_currents_positive_sequence_1a": [
            phasor_to_dict(complex(value)) for value in positive_screen_currents
        ],
        "screen_currents_zero_sequence_1a": [
            phasor_to_dict(complex(value)) for value in zero_screen_currents
        ],
    }
    write_json(json_path, payload)

    generated_files = {
        "grounded_deck": generated_by_formation["flat"]["grounded_deck"],
        "grounded_listing": generated_by_formation["flat"]["grounded_listing"],
        "full_deck": generated_by_formation["flat"]["full_deck"],
        "matrix_csv": str(matrix_csv),
        "sequence_csv": str(sequence_csv),
        "single_end_matrix_csv": str(single_end_matrix_csv),
        "screen_profile_csv": str(screen_profile_csv),
        "open_end_summary_csv": str(open_end_summary_csv),
        "screen_currents_csv": str(screen_currents_csv),
        "json": str(json_path),
        "geometry_png": str(geometry_png),
    }
    _write_report(report_path, config_path, results, generated_files)

    print(f"Z1 = {results.z1_ohm_per_km.real:.6f} + j{results.z1_ohm_per_km.imag:.6f} ohm/km")
    print(f"Z0 = {results.z0_ohm_per_km.real:.6f} + j{results.z0_ohm_per_km.imag:.6f} ohm/km")
    print(f"Report: {report_path}")
    return results


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("config/cable_system.yaml"),
    )
    parser.add_argument(
        "--output-root",
        type=Path,
        default=Path("outputs"),
    )
    args = parser.parse_args()
    run_study(args.config, args.output_root)


if __name__ == "__main__":
    main()
