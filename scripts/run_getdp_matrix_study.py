from __future__ import annotations

import argparse
import cmath
from dataclasses import dataclass
from math import pi
from pathlib import Path
import shutil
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
    GetdpCasePhasors,
    assemble_phase_impedance_matrix,
    phase_to_sequence_impedance_matrix,
    read_getdp_case,
    reconstruct_phase_voltages,
)
from cable_fem.impedance_matrix import (  # noqa: E402
    complex_relative_error_percent,
    matrix_prediction_error_percent,
    symmetry_validation_rows,
)


MODELS_DIR = ROOT / "models"
OUTPUTS_DIR = ROOT / "outputs"
MESH_DIR = OUTPUTS_DIR / "mesh"
GETDP_DIR = OUTPUTS_DIR / "getdp"
MATRIX_GETDP_DIR = GETDP_DIR / "matrix"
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
RADII_M = (0.75, 1.0, 1.5)
SEQUENCES = ("0", "1", "2")
TOLERANCE_PERCENT = 0.1
FREQUENCY_HZ = 60.0
TEMPERATURE_C = 90.0
METAL_MESH_M = 0.10e-3
CABLE_LAYER_MESH_M = 0.25e-3
NEAR_CABLE_MESH_M = 0.50e-3


@dataclass(frozen=True)
class MatrixCase:
    formation: str
    outer_radius_m: float
    excited_phase: str

    @property
    def radius_key(self) -> str:
        return f"radius_{self.outer_radius_m:.2f}".replace(".", "p")

    @property
    def result_dir(self) -> Path:
        return (
            MATRIX_GETDP_DIR
            / self.formation
            / self.radius_key
            / f"excitation_{self.excited_phase}"
        )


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


def _mesh_path(formation: str, outer_radius_m: float) -> Path:
    if abs(outer_radius_m - 1.0) <= 1.0e-12:
        return MESH_DIR / f"{formation}_formation.msh"
    suffix = "domain_small" if outer_radius_m < 1.0 else "domain_large"
    return (
        MESH_DIR
        / "getdp_sensitivity"
        / f"{formation}_{suffix}.msh"
    )


def _ensure_mesh(
    formation: str,
    outer_radius_m: float,
    *,
    reuse_existing: bool,
) -> Path:
    mesh_path = _mesh_path(formation, outer_radius_m)
    if reuse_existing and mesh_path.exists():
        return mesh_path
    mesh_path.parent.mkdir(parents=True, exist_ok=True)
    geo_path = MODELS_DIR / f"{formation}_formation.geo"
    command = [
        *_gmsh_command(),
        geo_path.name,
        "-2",
        "-setnumber",
        "hMetal",
        f"{METAL_MESH_M:.12g}",
        "-setnumber",
        "hCable",
        f"{CABLE_LAYER_MESH_M:.12g}",
        "-setnumber",
        "hAirNear",
        f"{NEAR_CABLE_MESH_M:.12g}",
        "-setnumber",
        "outerRadius",
        f"{outer_radius_m:.12g}",
        "-format",
        "msh4",
        "-o",
        str(mesh_path.resolve()),
    ]
    log_path = (
        MATRIX_GETDP_DIR
        / formation
        / f"radius_{outer_radius_m:.2f}".replace(".", "p")
        / "gmsh.log"
    )
    _run_process(command, cwd=MODELS_DIR, log_path=log_path)
    return mesh_path


def _required_scalar_files(result_dir: Path) -> list[Path]:
    files = []
    for phase in PHASES:
        files.extend(
            [
                result_dir / f"voltage_{phase}.txt",
                result_dir / f"voltage_screen_{phase}.txt",
                result_dir / f"current_{phase}.txt",
                result_dir / f"current_screen_{phase}.txt",
            ]
        )
    files.extend(
        [
            result_dir / "losses_conductors.txt",
            result_dir / "losses_screens.txt",
        ]
    )
    return files


def _basis_current_parameters(excited_phase: str) -> dict[str, float]:
    if excited_phase not in PHASES:
        raise ValueError(f"unsupported phase: {excited_phase}")
    parameters = {
        "IAReal": 0.0,
        "IAImag": 0.0,
        "IBReal": 0.0,
        "IBImag": 0.0,
        "ICReal": 0.0,
        "ICImag": 0.0,
    }
    parameters[f"I{excited_phase}Real"] = 1.0
    return parameters


def _run_basis_case(
    case: MatrixCase,
    mesh_path: Path,
    *,
    reuse_existing: bool,
) -> float:
    case.result_dir.mkdir(parents=True, exist_ok=True)
    required = _required_scalar_files(case.result_dir)
    if reuse_existing and all(path.exists() for path in required):
        return 0.0
    if not GETDP_EXE.exists():
        raise FileNotFoundError(GETDP_EXE)

    output_path = case.result_dir.resolve().as_posix() + "/"
    command = [
        str(GETDP_EXE),
        str(GETDP_PRO),
        "-msh",
        str(mesh_path.resolve()),
        "-solve",
        "CableMagnetodynamic",
        "-pos",
        "CableScalars",
        "-setnumber",
        "Freq",
        f"{FREQUENCY_HZ:.12g}",
        "-setnumber",
        "Temperature",
        f"{TEMPERATURE_C:.12g}",
        "-setnumber",
        "ScreenOpenMode",
        "1",
    ]
    for name, value in _basis_current_parameters(
        case.excited_phase
    ).items():
        command.extend(["-setnumber", name, f"{value:.12g}"])
    command.extend(
        [
            "-setstring",
            "outputPath",
            output_path,
            "-name",
            output_path + "result",
            "-v",
            "3",
        ]
    )
    return _run_process(
        command,
        cwd=ROOT,
        log_path=case.result_dir / "getdp.log",
    )


def _direct_balanced_output_dir(formation: str) -> Path:
    return GETDP_DIR / f"{formation}_nominal"


def _ensure_direct_balanced_case(
    formation: str,
    mesh_path: Path,
    *,
    reuse_existing: bool,
) -> Path:
    existing = _direct_balanced_output_dir(formation)
    if all(path.exists() for path in _required_scalar_files(existing)):
        return existing

    result_dir = MATRIX_GETDP_DIR / formation / "balanced_direct"
    required = _required_scalar_files(result_dir)
    if reuse_existing and all(path.exists() for path in required):
        return result_dir
    result_dir.mkdir(parents=True, exist_ok=True)
    output_path = result_dir.resolve().as_posix() + "/"
    command = [
        str(GETDP_EXE),
        str(GETDP_PRO),
        "-msh",
        str(mesh_path.resolve()),
        "-solve",
        "CableMagnetodynamic",
        "-pos",
        "CableScalars",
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
    _run_process(
        command,
        cwd=ROOT,
        log_path=result_dir / "getdp.log",
    )
    return result_dir


def _format_complex(value: complex, decimals: int = 6) -> str:
    sign = "+" if value.imag >= 0.0 else "-"
    return (
        f"{value.real:.{decimals}f} {sign} "
        f"j{abs(value.imag):.{decimals}f}"
    )


def _matrix_rows(
    matrix_ohm_per_km: np.ndarray,
    *,
    formation: str,
    outer_radius_m: float,
    coordinate_type: str,
) -> list[dict[str, Any]]:
    labels = PHASES if coordinate_type == "phase" else SEQUENCES
    rows = []
    for row_index, row_label in enumerate(labels):
        for column_index, column_label in enumerate(labels):
            value = complex(matrix_ohm_per_km[row_index, column_index])
            rows.append(
                {
                    "formation": formation,
                    "outer_radius_m": outer_radius_m,
                    "coordinate_type": coordinate_type,
                    "row": row_label,
                    "column": column_label,
                    "element": f"Z{row_label}{column_label}",
                    "resistance_ohm_per_km": value.real,
                    "reactance_ohm_per_km": value.imag,
                    "magnitude_ohm_per_km": abs(value),
                    "angle_deg": cmath.phase(value) * 180.0 / pi,
                    "complex_ohm_per_km": _format_complex(value, 9),
                }
            )
    return rows


def _domain_sensitivity_rows(
    matrices: dict[tuple[str, float], np.ndarray],
    sequence_matrices: dict[tuple[str, float], np.ndarray],
) -> list[dict[str, Any]]:
    rows = []
    for formation in ("flat", "trefoil"):
        references = {
            "phase": matrices[(formation, 1.5)],
            "sequence": sequence_matrices[(formation, 1.5)],
        }
        for coordinate_type, collection in (
            ("phase", matrices),
            ("sequence", sequence_matrices),
        ):
            labels = PHASES if coordinate_type == "phase" else SEQUENCES
            reference = references[coordinate_type]
            for outer_radius_m in RADII_M:
                matrix = collection[(formation, outer_radius_m)]
                for row_index, row_label in enumerate(labels):
                    for column_index, column_label in enumerate(labels):
                        value = complex(matrix[row_index, column_index])
                        reference_value = complex(
                            reference[row_index, column_index]
                        )
                        rows.append(
                            {
                                "formation": formation,
                                "coordinate_type": coordinate_type,
                                "element": f"Z{row_label}{column_label}",
                                "outer_radius_m": outer_radius_m,
                                "reference_outer_radius_m": 1.5,
                                "resistance_ohm_per_km": value.real,
                                "reactance_ohm_per_km": value.imag,
                                "magnitude_ohm_per_km": abs(value),
                                "delta_complex_percent": (
                                    complex_relative_error_percent(
                                        value,
                                        reference_value,
                                    )
                                ),
                            }
                        )
    return rows


def _matrix_markdown(
    matrix: np.ndarray,
    labels: tuple[str, ...],
) -> str:
    frame = pd.DataFrame(
        [
            [_format_complex(complex(value)) for value in row]
            for row in matrix
        ],
        index=[f"V{label}" for label in labels],
        columns=[f"I{label}" for label in labels],
    )
    frame.index.name = "linha/coluna"
    return frame.reset_index().to_markdown(index=False)


def _plot_matrix_heatmaps(
    matrices: dict[str, np.ndarray],
    *,
    component: str,
    output_path: Path,
) -> None:
    values = [
        matrix.real if component == "R" else matrix.imag
        for matrix in matrices.values()
    ]
    minimum = min(float(np.min(value)) for value in values)
    maximum = max(float(np.max(value)) for value in values)
    if abs(maximum - minimum) <= 1.0e-15:
        maximum = minimum + 1.0

    figure, axes = plt.subplots(1, 2, figsize=(10.5, 4.5))
    for axes_item, formation in zip(
        axes,
        ("flat", "trefoil"),
        strict=True,
    ):
        matrix = matrices[formation]
        data = matrix.real if component == "R" else matrix.imag
        image = axes_item.imshow(
            data,
            cmap="viridis",
            vmin=minimum,
            vmax=maximum,
        )
        axes_item.set_xticks(range(3), PHASES)
        axes_item.set_yticks(range(3), PHASES)
        axes_item.set_xlabel("Fase da corrente excitada")
        axes_item.set_ylabel("Fase da tensao calculada")
        title = "Plana" if formation == "flat" else "Trifolio"
        axes_item.set_title(title)
        for row in range(3):
            for column in range(3):
                normalized = (
                    (data[row, column] - minimum)
                    / (maximum - minimum)
                )
                color = "white" if normalized < 0.45 else "black"
                axes_item.text(
                    column,
                    row,
                    f"{data[row, column]:.5f}",
                    ha="center",
                    va="center",
                    color=color,
                    fontsize=9,
                )
    label = "Rabc" if component == "R" else "Xabc"
    figure.suptitle(f"{label} a 60 Hz e 90 C (ohm/km)")
    figure.colorbar(image, ax=axes.ravel().tolist(), shrink=0.86)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close(figure)


def _write_report(
    nominal_matrices: dict[str, np.ndarray],
    nominal_sequence_matrices: dict[str, np.ndarray],
    validations: pd.DataFrame,
    domain_sensitivity: pd.DataFrame,
    operational_rows: pd.DataFrame,
    screen_rows: pd.DataFrame,
    output_path: Path,
) -> None:
    validation_view = validations[
        [
            "formation",
            "metric",
            "error_percent",
            "tolerance_percent",
            "passed",
        ]
    ].copy()
    validation_view.columns = [
        "Formacao",
        "Metrica",
        "Erro (%)",
        "Tolerancia (%)",
        "Passou",
    ]
    validation_view["Passou"] = validation_view["Passou"].map(
        lambda value: "sim" if bool(value) else "nao"
    )

    domain_summary_rows = []
    for formation in ("flat", "trefoil"):
        selected = domain_sensitivity[
            (domain_sensitivity["formation"] == formation)
            & (domain_sensitivity["outer_radius_m"] == 1.0)
        ]
        phase_max = float(
            selected[
                selected["coordinate_type"] == "phase"
            ]["delta_complex_percent"].max()
        )
        z0_delta = float(
            selected[
                (selected["coordinate_type"] == "sequence")
                & (selected["element"] == "Z00")
            ]["delta_complex_percent"].iloc[0]
        )
        z1_delta = float(
            selected[
                (selected["coordinate_type"] == "sequence")
                & (selected["element"] == "Z11")
            ]["delta_complex_percent"].iloc[0]
        )
        domain_summary_rows.append(
            {
                "Formacao": formation,
                "Maior delta Zabc (%)": phase_max,
                "Delta Z0 (%)": z0_delta,
                "Delta Z1 (%)": z1_delta,
            }
        )
    domain_summary = pd.DataFrame(domain_summary_rows)
    significant_boundary_dependence = bool(
        domain_summary["Maior delta Zabc (%)"].max()
        > TOLERANCE_PERCENT
    )

    operational_view = operational_rows[
        [
            "formation",
            "phase",
            "resistance_ohm_per_km",
            "reactance_ohm_per_km",
            "magnitude_ohm_per_km",
        ]
    ].copy()
    operational_view.columns = [
        "Formacao",
        "Fase",
        "Rop (ohm/km)",
        "Xop (ohm/km)",
        "Modulo Zop (ohm/km)",
    ]

    screen_summary = (
        screen_rows.groupby(["formation", "excited_phase"], as_index=False)[
            "current_magnitude_a_per_1a"
        ]
        .max()
        .rename(
            columns={
                "formation": "Formacao",
                "excited_phase": "Excitacao",
                "current_magnitude_a_per_1a": (
                    "Maior modulo Iblind (A/A)"
                ),
            }
        )
    )

    boundary_text = (
        "Os elementos absolutos de Zabc apresentaram dependencia superior "
        "a 0,1% com o raio do dominio. A matriz deve ser interpretada como "
        "referenciada a fronteira Az=0; sem solo ou outro retorno explicito, "
        "ela nao e um conjunto definitivo de parametros de modo comum."
        if significant_boundary_dependence
        else
        "A sensibilidade numerica de Zabc ficou abaixo de 0,1% neste "
        "intervalo de raios. Ainda assim, a referencia e a fronteira Az=0 "
        "e nao um modelo explicito de retorno pela terra."
    )
    flat_matrix = nominal_matrices["flat"]
    flat_sequence = nominal_sequence_matrices["flat"]
    trefoil_sequence = nominal_sequence_matrices["trefoil"]
    flat_outer_error = complex_relative_error_percent(
        complex(flat_matrix[0, 0]),
        complex(flat_matrix[2, 2]),
    )

    report = f"""# Matriz de impedancias de fase com blindagens aterradas

## Objetivo

Este estudo evolui o modelo magnetodinamico 2D Gmsh/GetDP para separar
impedancias proprias e mutuas. Foram usados cabos Prysmian Voltalene 20/35 kV,
1x150 mm2 Al, codigo 46564537, a 60 Hz e 90 C. As blindagens equivalentes de
6 mm2 de cobre permanecem com corrente longitudinal nula, representando
aterramento em apenas uma extremidade.

Fonte: [catalogo oficial Prysmian]({CATALOGUE_URL}).

## Metodologia

Foram executadas tres excitacoes RMS independentes:

- A: `(IA, IB, IC) = (1, 0, 0) A`;
- B: `(IA, IB, IC) = (0, 1, 0) A`;
- C: `(IA, IB, IC) = (0, 0, 1) A`.

Os vetores de gradiente de tensao formam as colunas de `Zabc`. A transformacao
de componentes simetricas usa:

`Z012 = inverse(T) Zabc T`

com a ordem de sequencias `(0, 1, 2)`.

## Formacao plana - Zabc (ohm/km)

{_matrix_markdown(nominal_matrices["flat"], PHASES)}

## Formacao plana - Z012 (ohm/km)

{_matrix_markdown(nominal_sequence_matrices["flat"], SEQUENCES)}

## Formacao em trifolio - Zabc (ohm/km)

{_matrix_markdown(nominal_matrices["trefoil"], PHASES)}

## Formacao em trifolio - Z012 (ohm/km)

{_matrix_markdown(nominal_sequence_matrices["trefoil"], SEQUENCES)}

## Simetria e reconstrucao

{validation_view.round(9).to_markdown(index=False)}

Na formacao plana, a simetria geometrica deve produzir `ZAA = ZCC` e
acoplamentos adjacentes equivalentes. Isso nao exige que as impedancias
operacionais `Vfase/Ifase` sejam iguais sob sequencia ABC, pois estas incluem
os termos mutuos com angulos de corrente diferentes.

## Impedancias operacionais da excitacao equilibrada

{operational_view.round(9).to_markdown(index=False)}

## Sensibilidade ao dominio e retorno de corrente

{domain_summary.round(9).to_markdown(index=False)}

{boundary_text}

O componente de sequencia positiva e a reconstrucao do caso equilibrado sao
as verificacoes mais robustas para este modelo sem solo. Nao se deve usar Z0
ou os elementos absolutos de modo comum em estudos de aterramento sem incluir
um caminho fisico de retorno.

## Correntes nas blindagens

{screen_summary.round(9).to_markdown(index=False)}

Os valores completos, incluindo fase, blindagem, raio de dominio e excitacao,
estao em `outputs/data/getdp_basis_screen_currents.csv`.

## Malha e condicoes de contorno

- Condutores de aluminio: alvo de 0,10 mm.
- Blindagens equivalentes: alvo de 0,10 mm.
- Isolacao e cobertura: alvo de 0,25 mm.
- Regiao de ar proxima aos cabos: alvo inicial de 0,50 mm.
- Raios externos avaliados: 0,75 m, 1,0 m e 1,5 m.
- Fronteira externa: `Az = 0`.
- Blindagens: corrente longitudinal imposta igual a zero.

## Conclusao

Na formacao plana, o resultado confirma a simetria esperada:

- `ZAA = {_format_complex(complex(flat_matrix[0, 0]))} ohm/km`;
- `ZCC = {_format_complex(complex(flat_matrix[2, 2]))} ohm/km`;
- erro relativo entre `ZAA` e `ZCC`: `{flat_outer_error:.9f}%`;
- `ZBB = {_format_complex(complex(flat_matrix[1, 1]))} ohm/km`, distinto
  dos termos proprios externos.

Assim, as fases externas possuem impedancias proprias praticamente iguais.
Os valores diferentes de `VA/IA` e `VC/IC` no caso ABC sao impedancias
operacionais e resultam da combinacao dos termos proprios e mutuos.

O valor matricial de sequencia positiva e
`{_format_complex(complex(flat_sequence[1, 1]))} ohm/km` para a formacao
plana e `{_format_complex(complex(trefoil_sequence[1, 1]))} ohm/km` para o
trifolio. Ambos reproduzem a solucao equilibrada direta dentro da precisao
numerica.

A matriz completa sem solo deve permanecer identificada como referenciada a
fronteira. Para estudos de sequencia zero, aterramento ou correntes de retorno,
o proximo refinamento fisico necessario e incluir explicitamente o solo e o
caminho de retorno.

## Reproducao

Execute:

`python scripts/run_getdp_matrix_study.py`

Para reutilizar solucoes existentes:

`python scripts/run_getdp_matrix_study.py --reuse-existing`
"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(report, encoding="utf-8")


def _build_operational_rows(
    direct_cases: dict[str, GetdpCasePhasors],
) -> list[dict[str, Any]]:
    rows = []
    for formation, case in direct_cases.items():
        for phase, value_per_m in (
            case.phase_operational_impedances_ohm_per_m.items()
        ):
            value = value_per_m * 1000.0
            rows.append(
                {
                    "formation": formation,
                    "phase": phase,
                    "resistance_ohm_per_km": value.real,
                    "reactance_ohm_per_km": value.imag,
                    "magnitude_ohm_per_km": abs(value),
                }
            )
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Extract full phase impedance matrices from independent "
            "Gmsh/GetDP basis excitations."
        )
    )
    parser.add_argument(
        "--reuse-existing",
        action="store_true",
        help="Reuse meshes and completed GetDP scalar outputs.",
    )
    args = parser.parse_args()

    matrices: dict[tuple[str, float], np.ndarray] = {}
    sequence_matrices: dict[tuple[str, float], np.ndarray] = {}
    matrix_rows: list[dict[str, Any]] = []
    sequence_rows: list[dict[str, Any]] = []
    screen_rows: list[dict[str, Any]] = []
    solve_rows: list[dict[str, Any]] = []

    for formation in ("flat", "trefoil"):
        for outer_radius_m in RADII_M:
            mesh_path = _ensure_mesh(
                formation,
                outer_radius_m,
                reuse_existing=args.reuse_existing,
            )
            basis_cases: dict[str, GetdpCasePhasors] = {}
            for excited_phase in PHASES:
                case = MatrixCase(
                    formation=formation,
                    outer_radius_m=outer_radius_m,
                    excited_phase=excited_phase,
                )
                print(
                    f"Running {formation}, R={outer_radius_m:.2f} m, "
                    f"excitation {excited_phase}"
                )
                solve_time_s = _run_basis_case(
                    case,
                    mesh_path,
                    reuse_existing=args.reuse_existing,
                )
                phasors = read_getdp_case(case.result_dir)
                basis_cases[excited_phase] = phasors
                solve_rows.append(
                    {
                        "formation": formation,
                        "outer_radius_m": outer_radius_m,
                        "excited_phase": excited_phase,
                        "solve_time_s": solve_time_s,
                    }
                )
                for screen_phase, current in (
                    phasors.screen_currents_a.items()
                ):
                    screen_rows.append(
                        {
                            "formation": formation,
                            "outer_radius_m": outer_radius_m,
                            "excited_phase": excited_phase,
                            "screen_phase": screen_phase,
                            "current_real_a_per_1a": current.real,
                            "current_imag_a_per_1a": current.imag,
                            "current_magnitude_a_per_1a": abs(current),
                            "current_angle_deg": (
                                cmath.phase(current) * 180.0 / pi
                            ),
                        }
                    )

            matrix = (
                assemble_phase_impedance_matrix(basis_cases) * 1000.0
            )
            sequence_matrix = phase_to_sequence_impedance_matrix(matrix)
            matrices[(formation, outer_radius_m)] = matrix
            sequence_matrices[(formation, outer_radius_m)] = sequence_matrix
            matrix_rows.extend(
                _matrix_rows(
                    matrix,
                    formation=formation,
                    outer_radius_m=outer_radius_m,
                    coordinate_type="phase",
                )
            )
            sequence_rows.extend(
                _matrix_rows(
                    sequence_matrix,
                    formation=formation,
                    outer_radius_m=outer_radius_m,
                    coordinate_type="sequence",
                )
            )

    direct_cases = {}
    for formation in ("flat", "trefoil"):
        nominal_mesh = _mesh_path(formation, 1.0)
        direct_dir = _ensure_direct_balanced_case(
            formation,
            nominal_mesh,
            reuse_existing=args.reuse_existing,
        )
        direct_cases[formation] = read_getdp_case(direct_dir)

    nominal_matrices = {
        formation: matrices[(formation, 1.0)]
        for formation in ("flat", "trefoil")
    }
    nominal_sequence_matrices = {
        formation: sequence_matrices[(formation, 1.0)]
        for formation in ("flat", "trefoil")
    }

    validation_rows: list[dict[str, Any]] = []
    for formation in ("flat", "trefoil"):
        matrix = nominal_matrices[formation]
        rows = symmetry_validation_rows(
            matrix,
            formation=formation,
            tolerance_percent=TOLERANCE_PERCENT,
        )
        validation_rows.extend(rows)

        direct = direct_cases[formation]
        z1_matrix = nominal_sequence_matrices[formation][1, 1]
        z1_direct = (
            direct.positive_sequence_impedance_ohm_per_m * 1000.0
        )
        z1_error = complex_relative_error_percent(z1_matrix, z1_direct)
        validation_rows.append(
            {
                "formation": formation,
                "metric": "Z1_matrix_vs_direct",
                "error_percent": z1_error,
                "tolerance_percent": TOLERANCE_PERCENT,
                "passed": z1_error <= TOLERANCE_PERCENT,
            }
        )

        reconstructed = reconstruct_phase_voltages(
            matrix / 1000.0,
            direct.phase_currents_a,
        )
        voltage_error = matrix_prediction_error_percent(
            reconstructed,
            direct.phase_voltage_gradients_v_per_m,
        )
        validation_rows.append(
            {
                "formation": formation,
                "metric": "balanced_voltage_reconstruction",
                "error_percent": voltage_error,
                "tolerance_percent": TOLERANCE_PERCENT,
                "passed": voltage_error <= TOLERANCE_PERCENT,
            }
        )

    phase_frame = pd.DataFrame(matrix_rows)
    sequence_frame = pd.DataFrame(sequence_rows)
    validation_frame = pd.DataFrame(validation_rows)
    screen_frame = pd.DataFrame(screen_rows)
    solve_frame = pd.DataFrame(solve_rows)
    domain_frame = pd.DataFrame(
        _domain_sensitivity_rows(matrices, sequence_matrices)
    )
    operational_frame = pd.DataFrame(
        _build_operational_rows(direct_cases)
    )

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    for formation in ("flat", "trefoil"):
        phase_frame[
            (phase_frame["formation"] == formation)
            & (phase_frame["outer_radius_m"] == 1.0)
        ].to_csv(
            DATA_DIR / f"getdp_phase_impedance_matrix_{formation}.csv",
            index=False,
        )
        sequence_frame[
            (sequence_frame["formation"] == formation)
            & (sequence_frame["outer_radius_m"] == 1.0)
        ].to_csv(
            DATA_DIR / f"getdp_sequence_impedance_matrix_{formation}.csv",
            index=False,
        )
    validation_frame.to_csv(
        DATA_DIR / "getdp_matrix_symmetry_validation.csv",
        index=False,
    )
    domain_frame.to_csv(
        DATA_DIR / "getdp_matrix_domain_sensitivity.csv",
        index=False,
    )
    screen_frame.to_csv(
        DATA_DIR / "getdp_basis_screen_currents.csv",
        index=False,
    )
    solve_frame.to_csv(
        DATA_DIR / "getdp_matrix_solve_times.csv",
        index=False,
    )

    _plot_matrix_heatmaps(
        nominal_matrices,
        component="R",
        output_path=FIGURE_DIR / "getdp_rabc_heatmaps.png",
    )
    _plot_matrix_heatmaps(
        nominal_matrices,
        component="X",
        output_path=FIGURE_DIR / "getdp_xabc_heatmaps.png",
    )
    _write_report(
        nominal_matrices,
        nominal_sequence_matrices,
        validation_frame,
        domain_frame,
        operational_frame,
        screen_frame[screen_frame["outer_radius_m"] == 1.0],
        REPORT_DIR / "phase_impedance_matrix_report.md",
    )

    passed = bool(validation_frame["passed"].all())
    maximum_error = float(validation_frame["error_percent"].max())
    print(f"Maximum validation error: {maximum_error:.9f} %")
    print(
        "Report: "
        f"{REPORT_DIR / 'phase_impedance_matrix_report.md'}"
    )
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
