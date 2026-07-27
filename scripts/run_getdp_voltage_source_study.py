from __future__ import annotations

import argparse
import cmath
from dataclasses import dataclass
from math import pi
from pathlib import Path
import subprocess
import sys
import time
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

from cable_fem.getdp_study import (  # noqa: E402
    PHASES,
    balanced_phase_voltages,
    read_getdp_case,
    solve_voltage_driven_floating_star,
)
from cable_fem.voltage_source_study import (  # noqa: E402
    VoltageDrivenCaseMetrics,
    analyze_voltage_driven_case,
)


LENGTH_M = 150.0
FREQUENCY_HZ = 60.0
TEMPERATURE_C = 20.0
FORMATION = "flat"
OUTER_RADIUS_M = 1.0
SOURCE_VOLTAGES_V = balanced_phase_voltages(1.0)

MODELS_DIR = ROOT / "models"
OUTPUTS_DIR = ROOT / "outputs"
DATA_DIR = OUTPUTS_DIR / "data"
FIGURE_DIR = OUTPUTS_DIR / "figures"
REPORT_DIR = OUTPUTS_DIR / "reports"
RESULT_DIR = OUTPUTS_DIR / "getdp" / "voltage_source_y" / "flat_150m"
GETDP_EXE = (
    ROOT
    / "tools"
    / "getdp"
    / "runtime"
    / "getdp-git-Windows64"
    / "getdp.exe"
)
GETDP_PRO = MODELS_DIR / "cable_magnetodynamic.pro"
MESH_PATH = OUTPUTS_DIR / "mesh" / "flat_formation.msh"
MATRIX_PATH = DATA_DIR / "getdp_phase_impedance_matrix_flat.csv"


@dataclass(frozen=True)
class MatrixComparison:
    phase_impedance_matrix_ohm_per_m: np.ndarray
    phase_currents_a: dict[str, complex]
    receiver_star_voltage_v: complex
    current_errors_percent: dict[str, float]


def _angle_deg(value: complex) -> float:
    return float(cmath.phase(value) * 180.0 / pi)


def _format_complex(value: complex, decimals: int = 9) -> str:
    sign = "+" if value.imag >= 0.0 else "-"
    return (
        f"{value.real:.{decimals}f} {sign} "
        f"j{abs(value.imag):.{decimals}f}"
    )


def _format_polar(value: complex, decimals: int = 6) -> str:
    return (
        f"{abs(value):.{decimals}f} angle "
        f"{_angle_deg(value):.{decimals}f} deg"
    )


def _relative_error_percent(
    actual: complex,
    expected: complex,
) -> float:
    denominator = max(abs(expected), 1.0e-15)
    return float(abs(actual - expected) / denominator * 100.0)


def _required_files() -> list[Path]:
    paths = []
    for phase in PHASES:
        paths.extend(
            [
                RESULT_DIR / f"voltage_{phase}.txt",
                RESULT_DIR / f"current_{phase}.txt",
                RESULT_DIR / f"current_screen_{phase}.txt",
            ]
        )
    paths.extend(
        [
            RESULT_DIR / "losses_conductors.txt",
            RESULT_DIR / "losses_screens.txt",
            RESULT_DIR / "getdp.log",
        ]
    )
    return paths


def read_logged_elapsed_seconds(log_path: Path) -> float:
    for line in Path(log_path).read_text(encoding="utf-8").splitlines():
        if line.startswith("ELAPSED_S:"):
            return float(line.split(":", maxsplit=1)[1].strip())
    raise ValueError(f"ELAPSED_S not found in {log_path}")


def _run_process(
    command: list[str],
    *,
    log_path: Path,
    timeout_s: int = 600,
) -> float:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    completed = subprocess.run(
        command,
        cwd=str(ROOT),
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
            f"GetDP failed with exit code {completed.returncode}; "
            f"see {log_path}"
        )
    return float(elapsed_s)


def _run_getdp(*, reuse_existing: bool) -> float:
    if not GETDP_EXE.exists():
        raise FileNotFoundError(GETDP_EXE)
    if not MESH_PATH.exists():
        raise FileNotFoundError(MESH_PATH)
    RESULT_DIR.mkdir(parents=True, exist_ok=True)
    if reuse_existing and all(path.exists() for path in _required_files()):
        return read_logged_elapsed_seconds(RESULT_DIR / "getdp.log")

    output_path = RESULT_DIR.resolve().as_posix() + "/"
    command = [
        str(GETDP_EXE),
        str(GETDP_PRO),
        "-msh",
        str(MESH_PATH.resolve()),
        "-solve",
        "CableMagnetodynamic",
        "-pos",
        "CableScalars",
        "-setnumber",
        "YCircuitMode",
        "0",
        "-setnumber",
        "VoltageSourceMode",
        "1",
        "-setnumber",
        "CableLength",
        f"{LENGTH_M:.12g}",
        "-setnumber",
        "Freq",
        f"{FREQUENCY_HZ:.12g}",
        "-setnumber",
        "Temperature",
        f"{TEMPERATURE_C:.12g}",
        "-setnumber",
        "VAReal",
        f"{SOURCE_VOLTAGES_V['A'].real:.17g}",
        "-setnumber",
        "VAImag",
        f"{SOURCE_VOLTAGES_V['A'].imag:.17g}",
        "-setnumber",
        "VBReal",
        f"{SOURCE_VOLTAGES_V['B'].real:.17g}",
        "-setnumber",
        "VBImag",
        f"{SOURCE_VOLTAGES_V['B'].imag:.17g}",
        "-setnumber",
        "VCReal",
        f"{SOURCE_VOLTAGES_V['C'].real:.17g}",
        "-setnumber",
        "VCImag",
        f"{SOURCE_VOLTAGES_V['C'].imag:.17g}",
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
        log_path=RESULT_DIR / "getdp.log",
    )


def _load_phase_impedance_matrix() -> np.ndarray:
    frame = pd.read_csv(MATRIX_PATH)
    selected = frame[
        (frame["formation"] == FORMATION)
        & (frame["outer_radius_m"] == OUTER_RADIUS_M)
        & (frame["coordinate_type"] == "phase")
    ]
    if len(selected) != 9:
        raise ValueError(
            f"expected nine nominal phase-matrix rows in {MATRIX_PATH}"
        )

    matrix = np.zeros((3, 3), dtype=complex)
    for _, row in selected.iterrows():
        row_index = PHASES.index(str(row["row"]))
        column_index = PHASES.index(str(row["column"]))
        value_ohm_per_km = complex(
            float(row["resistance_ohm_per_km"]),
            float(row["reactance_ohm_per_km"]),
        )
        matrix[row_index, column_index] = value_ohm_per_km / 1000.0
    return matrix


def _build_matrix_comparison(
    phase_currents_a: dict[str, complex],
) -> MatrixComparison:
    matrix = _load_phase_impedance_matrix()
    reference = solve_voltage_driven_floating_star(
        matrix,
        SOURCE_VOLTAGES_V,
        length_m=LENGTH_M,
    )
    errors = {
        phase: _relative_error_percent(
            phase_currents_a[phase],
            reference.phase_currents_a[phase],
        )
        for phase in PHASES
    }
    return MatrixComparison(
        phase_impedance_matrix_ohm_per_m=matrix,
        phase_currents_a=reference.phase_currents_a,
        receiver_star_voltage_v=reference.receiver_star_voltage_v,
        current_errors_percent=errors,
    )


def _phase_rows(
    metrics: VoltageDrivenCaseMetrics,
    phase_currents_a: dict[str, complex],
    screen_currents_a: dict[str, complex],
    comparison: MatrixComparison,
) -> list[dict[str, Any]]:
    length_km = LENGTH_M / 1000.0
    rows = []
    for phase in PHASES:
        source = SOURCE_VOLTAGES_V[phase]
        current = phase_currents_a[phase]
        screen_current = screen_currents_a[phase]
        cable_drop = metrics.cable_voltage_drops_v[phase]
        source_impedance = metrics.source_impedances_ohm[phase]
        cable_impedance = metrics.cable_impedances_ohm[phase]
        rows.append(
            {
                "phase": phase,
                "source_voltage_real_v": source.real,
                "source_voltage_imag_v": source.imag,
                "source_voltage_magnitude_v": abs(source),
                "source_voltage_angle_deg": _angle_deg(source),
                "current_real_a": current.real,
                "current_imag_a": current.imag,
                "current_magnitude_a": abs(current),
                "current_angle_deg": _angle_deg(current),
                "matrix_current_real_a": (
                    comparison.phase_currents_a[phase].real
                ),
                "matrix_current_imag_a": (
                    comparison.phase_currents_a[phase].imag
                ),
                "matrix_current_error_percent": (
                    comparison.current_errors_percent[phase]
                ),
                "screen_current_real_a": screen_current.real,
                "screen_current_imag_a": screen_current.imag,
                "screen_current_magnitude_a": abs(screen_current),
                "screen_current_angle_deg": _angle_deg(screen_current),
                "cable_drop_real_v": cable_drop.real,
                "cable_drop_imag_v": cable_drop.imag,
                "cable_drop_magnitude_v": abs(cable_drop),
                "cable_drop_angle_deg": _angle_deg(cable_drop),
                "receiver_star_estimate_real_v": (
                    metrics.receiver_star_estimates_v[phase].real
                ),
                "receiver_star_estimate_imag_v": (
                    metrics.receiver_star_estimates_v[phase].imag
                ),
                "source_ratio_resistance_ohm": source_impedance.real,
                "source_ratio_reactance_ohm": source_impedance.imag,
                "source_ratio_magnitude_ohm": abs(source_impedance),
                "source_ratio_angle_deg": _angle_deg(source_impedance),
                "source_ratio_resistance_ohm_per_km": (
                    source_impedance.real / length_km
                ),
                "source_ratio_reactance_ohm_per_km": (
                    source_impedance.imag / length_km
                ),
                "cable_ratio_resistance_ohm": cable_impedance.real,
                "cable_ratio_reactance_ohm": cable_impedance.imag,
                "cable_ratio_magnitude_ohm": abs(cable_impedance),
                "cable_ratio_angle_deg": _angle_deg(cable_impedance),
                "cable_ratio_resistance_ohm_per_km": (
                    cable_impedance.real / length_km
                ),
                "cable_ratio_reactance_ohm_per_km": (
                    cable_impedance.imag / length_km
                ),
                "source_active_power_w": (
                    source * current.conjugate()
                ).real,
                "source_reactive_power_var": (
                    source * current.conjugate()
                ).imag,
            }
        )
    return rows


def _sequence_rows(
    metrics: VoltageDrivenCaseMetrics,
) -> list[dict[str, Any]]:
    rows = []
    for sequence in ("0", "1", "2"):
        current = metrics.current_sequences_a[sequence]
        source_voltage = metrics.source_voltage_sequences_v[sequence]
        cable_voltage = metrics.cable_voltage_sequences_v[sequence]
        rows.append(
            {
                "sequence": sequence,
                "current_real_a": current.real,
                "current_imag_a": current.imag,
                "current_magnitude_a": abs(current),
                "current_angle_deg": _angle_deg(current),
                "source_voltage_real_v": source_voltage.real,
                "source_voltage_imag_v": source_voltage.imag,
                "source_voltage_magnitude_v": abs(source_voltage),
                "source_voltage_angle_deg": _angle_deg(source_voltage),
                "cable_voltage_real_v": cable_voltage.real,
                "cable_voltage_imag_v": cable_voltage.imag,
                "cable_voltage_magnitude_v": abs(cable_voltage),
                "cable_voltage_angle_deg": _angle_deg(cable_voltage),
            }
        )
    return rows


def _power_rows(
    case: Any,
    metrics: VoltageDrivenCaseMetrics,
) -> list[dict[str, Any]]:
    conductor_losses = case.conductor_losses_w_per_m * LENGTH_M
    screen_losses = case.screen_losses_w_per_m * LENGTH_M
    return [
        {
            "quantity": "source_complex_power",
            "active_power_w": metrics.source_power_va.real,
            "reactive_power_var": metrics.source_power_va.imag,
        },
        {
            "quantity": "cable_terminal_complex_power",
            "active_power_w": metrics.cable_power_va.real,
            "reactive_power_var": metrics.cable_power_va.imag,
        },
        {
            "quantity": "conductor_joule_losses",
            "active_power_w": conductor_losses,
            "reactive_power_var": 0.0,
        },
        {
            "quantity": "screen_joule_losses",
            "active_power_w": screen_losses,
            "reactive_power_var": 0.0,
        },
        {
            "quantity": "total_joule_losses",
            "active_power_w": metrics.joule_losses_w,
            "reactive_power_var": 0.0,
        },
    ]


def _validation_rows(
    metrics: VoltageDrivenCaseMetrics,
    comparison: MatrixComparison,
) -> list[dict[str, Any]]:
    i1_magnitude = max(
        abs(metrics.current_sequences_a["1"]),
        1.0e-15,
    )
    source_v1_magnitude = max(
        abs(metrics.source_voltage_sequences_v["1"]),
        1.0e-15,
    )
    active_power_error_percent = (
        abs(metrics.source_power_va.real - metrics.joule_losses_w)
        / max(abs(metrics.joule_losses_w), 1.0e-15)
        * 100.0
    )
    complex_power_error_percent = (
        abs(metrics.source_power_va - metrics.cable_power_va)
        / max(abs(metrics.source_power_va), 1.0e-15)
        * 100.0
    )
    rows = [
        {
            "metric": "kcl_residual_magnitude_a",
            "value": abs(metrics.kcl_residual_a),
            "limit": 1.0e-9,
            "passed": abs(metrics.kcl_residual_a) < 1.0e-9,
        },
        {
            "metric": "receiver_star_spread_v",
            "value": metrics.receiver_star_spread_v,
            "limit": 1.0e-9,
            "passed": metrics.receiver_star_spread_v < 1.0e-9,
        },
        {
            "metric": "receiver_star_matrix_error_v",
            "value": abs(
                metrics.receiver_star_voltage_v
                - comparison.receiver_star_voltage_v
            ),
            "limit": 1.0e-9,
            "passed": abs(
                metrics.receiver_star_voltage_v
                - comparison.receiver_star_voltage_v
            )
            < 1.0e-9,
        },
        {
            "metric": "source_zero_sequence_percent",
            "value": (
                abs(metrics.source_voltage_sequences_v["0"])
                / source_v1_magnitude
                * 100.0
            ),
            "limit": 1.0e-9,
            "passed": (
                abs(metrics.source_voltage_sequences_v["0"])
                / source_v1_magnitude
                * 100.0
            )
            < 1.0e-9,
        },
        {
            "metric": "source_negative_sequence_percent",
            "value": (
                abs(metrics.source_voltage_sequences_v["2"])
                / source_v1_magnitude
                * 100.0
            ),
            "limit": 1.0e-9,
            "passed": (
                abs(metrics.source_voltage_sequences_v["2"])
                / source_v1_magnitude
                * 100.0
            )
            < 1.0e-9,
        },
        {
            "metric": "current_zero_sequence_percent",
            "value": (
                abs(metrics.current_sequences_a["0"])
                / i1_magnitude
                * 100.0
            ),
            "limit": 1.0e-9,
            "passed": (
                abs(metrics.current_sequences_a["0"])
                / i1_magnitude
                * 100.0
            )
            < 1.0e-9,
        },
        {
            "metric": "source_active_power_error_percent",
            "value": active_power_error_percent,
            "limit": 1.0e-8,
            "passed": active_power_error_percent < 1.0e-8,
        },
        {
            "metric": "source_cable_power_error_percent",
            "value": complex_power_error_percent,
            "limit": 1.0e-8,
            "passed": complex_power_error_percent < 1.0e-8,
        },
    ]
    for phase in PHASES:
        error = comparison.current_errors_percent[phase]
        rows.append(
            {
                "metric": f"matrix_current_{phase}_error_percent",
                "value": error,
                "limit": 1.0e-6,
                "passed": error < 1.0e-6,
            }
        )
    return rows


def _plot_currents(
    phase_currents_a: dict[str, complex],
    matrix_currents_a: dict[str, complex],
    output_path: Path,
) -> None:
    colors = {
        "A": "#c62828",
        "B": "#1565c0",
        "C": "#2e7d32",
    }
    figure, axis = plt.subplots(figsize=(7.2, 7.2))
    maximum = max(abs(value) for value in phase_currents_a.values())
    limit = maximum * 1.2
    for phase in PHASES:
        current = phase_currents_a[phase]
        reference = matrix_currents_a[phase]
        axis.arrow(
            0.0,
            0.0,
            current.real,
            current.imag,
            color=colors[phase],
            width=0.12,
            head_width=1.0,
            length_includes_head=True,
            label=f"GetDP {phase}",
        )
        axis.plot(
            [0.0, reference.real],
            [0.0, reference.imag],
            linestyle="--",
            linewidth=1.3,
            color=colors[phase],
            alpha=0.65,
            label=f"Matriz {phase}",
        )
        axis.text(
            current.real * 1.05,
            current.imag * 1.05,
            phase,
            color=colors[phase],
            fontsize=12,
            fontweight="bold",
        )
    axis.axhline(0.0, color="#555555", linewidth=0.8)
    axis.axvline(0.0, color="#555555", linewidth=0.8)
    axis.set_xlim(-limit, limit)
    axis.set_ylim(-limit, limit)
    axis.set_aspect("equal", adjustable="box")
    axis.grid(True, linestyle=":", alpha=0.45)
    axis.set_xlabel("Parte real da corrente (A)")
    axis.set_ylabel("Parte imaginaria da corrente (A)")
    axis.set_title(
        "Correntes com fontes equilibradas de 1 V\n"
        "Formacao plana, trecho de 150 m"
    )
    axis.legend(loc="upper left", fontsize=8)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close(figure)


def _write_report(
    case: Any,
    metrics: VoltageDrivenCaseMetrics,
    phase_frame: pd.DataFrame,
    sequence_frame: pd.DataFrame,
    power_frame: pd.DataFrame,
    validation_frame: pd.DataFrame,
    *,
    solve_time_s: float,
) -> None:
    phase_view = phase_frame[
        [
            "phase",
            "source_voltage_magnitude_v",
            "source_voltage_angle_deg",
            "current_magnitude_a",
            "current_angle_deg",
            "matrix_current_error_percent",
            "screen_current_magnitude_a",
        ]
    ].copy()
    phase_view.columns = [
        "Fase",
        "Modulo Vfonte (V)",
        "Angulo Vfonte (graus)",
        "Modulo I (A)",
        "Angulo I (graus)",
        "Erro vs matriz (%)",
        "Modulo Iblind (A)",
    ]

    ratio_view = phase_frame[
        [
            "phase",
            "source_ratio_resistance_ohm",
            "source_ratio_reactance_ohm",
            "source_ratio_resistance_ohm_per_km",
            "source_ratio_reactance_ohm_per_km",
            "cable_ratio_resistance_ohm",
            "cable_ratio_reactance_ohm",
            "cable_ratio_resistance_ohm_per_km",
            "cable_ratio_reactance_ohm_per_km",
        ]
    ].copy()
    ratio_view.columns = [
        "Fase",
        "R Vfonte/I (ohm)",
        "X Vfonte/I (ohm)",
        "R Vfonte/I (ohm/km)",
        "X Vfonte/I (ohm/km)",
        "R Vcabo/I (ohm)",
        "X Vcabo/I (ohm)",
        "R Vcabo/I (ohm/km)",
        "X Vcabo/I (ohm/km)",
    ]

    sequence_view = sequence_frame[
        [
            "sequence",
            "current_magnitude_a",
            "current_angle_deg",
            "source_voltage_magnitude_v",
            "source_voltage_angle_deg",
            "cable_voltage_magnitude_v",
            "cable_voltage_angle_deg",
        ]
    ].copy()
    sequence_view.columns = [
        "Sequencia",
        "Modulo I (A)",
        "Angulo I (graus)",
        "Modulo Vfonte (V)",
        "Angulo Vfonte (graus)",
        "Modulo Vcabo (V)",
        "Angulo Vcabo (graus)",
    ]

    power_view = power_frame.copy()
    power_view.columns = [
        "Grandeza",
        "Potencia ativa (W)",
        "Potencia reativa (var)",
    ]
    validation_view = validation_frame.copy()
    validation_view.columns = [
        "Metrica",
        "Valor",
        "Limite",
        "Aprovado",
    ]

    z1 = metrics.positive_sequence_impedance_ohm
    z1_per_km = z1 / (LENGTH_M / 1000.0)
    current_negative_percent = (
        abs(metrics.current_sequences_a["2"])
        / max(abs(metrics.current_sequences_a["1"]), 1.0e-15)
        * 100.0
    )
    report = f"""# Estudo magnetodinamico com fontes de tensao em Y

## Configuracao

- Formacao plana A-B-C, espacamento entre eixos de 40 mm.
- Cabo Prysmian Voltalene 20/35 kV, aluminio, 150 mm2.
- Comprimento: {LENGTH_M:.0f} m.
- Frequencia: {FREQUENCY_HZ:.0f} Hz.
- Temperatura: {TEMPERATURE_C:.0f} degC.
- Fontes RMS: `1 angle 0 deg`, `1 angle -120 deg` e
  `1 angle +120 deg V`.
- Extremidade receptora em Y flutuante.
- Blindagens aterradas em ambas as extremidades.
- Dominio nominal de raio 1,0 m e malha nominal existente.
- Tempo de solucao GetDP: {solve_time_s:.6f} s.

O modelo 2D trabalha com gradientes por unidade de comprimento. Assim, as
fontes foram impostas no circuito como `Vk/{LENGTH_M:.0f}` V/m. Nenhuma
corrente de fase foi imposta.

## Correntes calculadas

{phase_view.round(12).to_markdown(index=False)}

O residuo de KCL foi
`{abs(metrics.kcl_residual_a):.3e} A`.

## Ponto estrela receptor

O potencial calculado do ponto estrela receptor, referido ao neutro das
fontes, foi:

`VN = {_format_complex(metrics.receiver_star_voltage_v, 12)} V`

ou `{_format_polar(metrics.receiver_star_voltage_v, 9)}`.

A maior dispersao entre os tres valores reconstruidos de
`Vk - Gk L` foi `{metrics.receiver_star_spread_v:.3e} V`.

## Razoes tensao/corrente

{ratio_view.round(12).to_markdown(index=False)}

`Vfonte,k/Ik` e exatamente a razao solicitada, mas inclui o deslocamento do
ponto estrela receptor. A razao fisicamente associada a queda longitudinal
do ramo de cabo e `(Vfonte,k - VN)/Ik = Gk L/Ik`. Como a linha plana nao e
transposta, nenhuma dessas colecoes deve ser chamada de tres impedancias de
sequencia positiva.

## Componentes simetricas

{sequence_view.round(12).to_markdown(index=False)}

A fonte e puramente de sequencia positiva, mas a matriz nao transposta gera
corrente de sequencia negativa. Neste caso:

`I2/I1 = {current_negative_percent:.9f}%`.

A razao de sequencia positiva no ponto de operacao e:

`V1/I1 = {_format_complex(z1, 12)} ohm`

para 150 m, equivalente a:

`Z1,op = {_format_complex(z1_per_km, 12)} ohm/km`.

Esse valor de ponto de operacao inclui a influencia da corrente de sequencia
negativa induzida e nao substitui o elemento diagonal `Z11` da matriz de
sequencias.

## Potencia e perdas

{power_view.round(12).to_markdown(index=False)}

A potencia ativa das fontes foi comparada com:

`(Pcondutores + Pblindagens) * {LENGTH_M:.0f} m`.

## Validacao

{validation_view.to_markdown(index=False)}

Todas as validacoes aprovadas:
`{bool(validation_frame["passed"].all())}`.

## Arquivos

- Dados por fase:
  `outputs/data/getdp_voltage_source_phase_results.csv`.
- Componentes de sequencia:
  `outputs/data/getdp_voltage_source_sequence_results.csv`.
- Balanco de potencia:
  `outputs/data/getdp_voltage_source_power_balance.csv`.
- Validacao:
  `outputs/data/getdp_voltage_source_validation.csv`.
- Fasores de corrente:
  `outputs/figures/getdp_voltage_source_currents.png`.
- Resultado bruto GetDP:
  `outputs/getdp/voltage_source_y/flat_150m/`.

## Reproducao

`python scripts/run_getdp_voltage_source_study.py`

Para reutilizar uma solucao GetDP existente:

`python scripts/run_getdp_voltage_source_study.py --reuse-existing`
"""
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    (
        REPORT_DIR / "voltage_source_y_report.md"
    ).write_text(report, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Run the voltage-driven floating-Y Gmsh/GetDP cable study."
        )
    )
    parser.add_argument(
        "--reuse-existing",
        action="store_true",
        help="Reuse existing GetDP scalar files when available.",
    )
    args = parser.parse_args()

    solve_time_s = _run_getdp(reuse_existing=args.reuse_existing)
    case = read_getdp_case(RESULT_DIR)
    metrics = analyze_voltage_driven_case(
        case,
        SOURCE_VOLTAGES_V,
        length_m=LENGTH_M,
    )
    comparison = _build_matrix_comparison(
        case.phase_currents_a,
    )

    phase_frame = pd.DataFrame(
        _phase_rows(
            metrics,
            case.phase_currents_a,
            case.screen_currents_a,
            comparison,
        )
    )
    sequence_frame = pd.DataFrame(_sequence_rows(metrics))
    power_frame = pd.DataFrame(_power_rows(case, metrics))
    validation_frame = pd.DataFrame(
        _validation_rows(metrics, comparison)
    )

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    phase_frame.to_csv(
        DATA_DIR / "getdp_voltage_source_phase_results.csv",
        index=False,
    )
    sequence_frame.to_csv(
        DATA_DIR / "getdp_voltage_source_sequence_results.csv",
        index=False,
    )
    power_frame.to_csv(
        DATA_DIR / "getdp_voltage_source_power_balance.csv",
        index=False,
    )
    validation_frame.to_csv(
        DATA_DIR / "getdp_voltage_source_validation.csv",
        index=False,
    )
    _plot_currents(
        case.phase_currents_a,
        comparison.phase_currents_a,
        FIGURE_DIR / "getdp_voltage_source_currents.png",
    )
    _write_report(
        case,
        metrics,
        phase_frame,
        sequence_frame,
        power_frame,
        validation_frame,
        solve_time_s=solve_time_s,
    )

    if not bool(validation_frame["passed"].all()):
        failed = validation_frame[~validation_frame["passed"]]
        raise RuntimeError(
            "voltage-source validation failed:\n"
            + failed.to_string(index=False)
        )

    print("Voltage-driven floating-Y study completed.")
    for phase in PHASES:
        current = case.phase_currents_a[phase]
        print(
            f"  I{phase} = {_format_complex(current, 9)} A "
            f"({_format_polar(current, 6)})"
        )
    print(
        "  VN = "
        f"{_format_complex(metrics.receiver_star_voltage_v, 12)} V"
    )
    print(
        "  Z1 operating point = "
        f"{_format_complex(metrics.positive_sequence_impedance_ohm, 12)} "
        "ohm"
    )
    print(
        "  Report: "
        f"{REPORT_DIR / 'voltage_source_y_report.md'}"
    )


if __name__ == "__main__":
    main()
